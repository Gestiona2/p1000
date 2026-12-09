"""Recorta la zona del producto de cada página del catálogo LJ, borrando las cajas de precio.
Uso: recortar_fotos_lj.py <carpeta paginas> <carpeta ocr lj> <salida> pagina...
Si tras recortar tesseract aún ve un precio, esa página se omite (queda la imagen provisional)."""
import glob, json, os, re, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter
PAG, OCR, OUT = sys.argv[1:4]
PRECIO = re.compile(r"\$|\d{1,3}[.,]\d{3}|MAYOR|P\.?V\.?P|PRECIO|UNIDAD|POR$", re.I)
ok, fallo = [], []
for p in map(int, sys.argv[4:]):
    f = glob.glob(f"{PAG}/{p:04d}*.jpg")
    if not f: fallo.append((p, "sin imagen")); continue
    im = Image.open(f[0]).convert("RGB"); W, H = im.size
    pal = []
    for n in (f"p-{p:04d}.json", f"r-{p:04d}.json"):
        q = f"{OCR}/{n}"
        if os.path.exists(q): pal += json.load(open(q))
    cajas = [(w["x"] - 90, w["y"] - 90, w["x"] + w["w"] + 90, w["y"] + w["h"] + 90) for w in pal if PRECIO.search(w["t"]) and w["y"] < H * 0.92]
    if not cajas: fallo.append((p, "OCR no halló el precio")); continue
    # caja de color que rodea cada precio (el precio blanco sobre rojo/azul se ve como mancha): se amplía
    cands = []
    LOOSE = os.environ.get('LOOSE')
    for x0 in ((.0, .08, .16, .24, .30, .36, .44, .52, .60) if LOOSE else (.30, .36, .44, .52, .60)):
        for x1 in ((1.0, .92, .85, .78, .72, .66, .60, .52, .44) if LOOSE else (1.0, .85, .72, .60)):
            for y0, y1 in (((.03, .88), (.03, .62), (.30, .88), (.12, .78), (.03, .45), (.45, .88), (.2, .6)) if LOOSE else ((.03, .88), (.03, .62), (.30, .88), (.12, .78))):
                r = (int(W * x0), int(H * y0), int(W * x1), int(H * y1))
                if r[2] - r[0] < W * (.16 if LOOSE else .22) or r[3] - r[1] < H * (.25 if LOOSE else .35): continue
                if any(not (r[2] < b[0] or r[0] > b[2] or r[3] < b[1] or r[1] > b[3]) for b in cajas): continue
                cortadas = sum(1 for w in pal if len(w["t"]) >= 2 and w["c"] > 50 and not (w["x"] + w["w"] < r[0] or w["x"] > r[2] or w["y"] + w["h"] < r[1] or w["y"] > r[3])
                               and (w["x"] < r[0] or w["x"] + w["w"] > r[2] or w["y"] < r[1] or w["y"] + w["h"] > r[3]))
                cands.append(((r[2] - r[0]) * (r[3] - r[1]) - 60000 * cortadas, r))
    if not cands: fallo.append((p, "sin zona limpia")); continue
    r = max(cands)[1]
    bg = im.getpixel((int(W * .97), int(H * .5)))
    c = im.crop(r)
    s = max(c.size); lienzo = Image.new("RGB", (s, s), bg)
    lienzo.paste(c, ((s - c.width) // 2, (s - c.height) // 2))
    lienzo = lienzo.resize((720, 720), Image.LANCZOS)
    tmp = f"{OUT}/_t.png"; lienzo.save(tmp)
    t = subprocess.run(["tesseract", tmp, "-", "--psm", "11"], capture_output=True, text=True).stdout
    from PIL import ImageOps; ImageOps.invert(lienzo).save(tmp); t += subprocess.run(["tesseract", tmp, "-", "--psm", "11"], capture_output=True, text=True).stdout
    if re.search(r"\$|\d[.,]?000|\d{2,3}[.,]\d{3}|MAYORIST|P\.?V\.?P|PRECIO", t, re.I): fallo.append((p, "precio visible")); continue
    lienzo.save(f"{OUT}/{p}.webp", quality=82); ok.append(p)
os.remove(f"{OUT}/_t.png") if os.path.exists(f"{OUT}/_t.png") else None
print(json.dumps({"ok": ok, "fallo": fallo}))
