"""Recorta fotos y lee características del catálogo LJ a partir de recuadros definidos a ojo.
Uso: fotos_cajas.py <cajas.txt> <paginas> <ocr_lj> <salida>
cajas.txt: pagina|foto|specs|extras   (fracciones x0,y0,x1,y1 de la página; specs/extras con ';' o '-')
Salida: {pagina}-0.webp (foto), {pagina}-1..N.webp (extras), _specs.json {pagina: {"pares":[[et,val]], "texto":[..]}}"""
import csv, glob, io, json, os, re, subprocess, sys, tempfile
import numpy as np
from PIL import Image
CAJ, PAG, OCR, OUT = sys.argv[1:5]
PRECIO = re.compile(r"\$|\d{1,3}[.,]\d{3}|MAYOR|P\.?V\.?P|PRECIO|UNIDAD", re.I)
def fr(s): return tuple(float(v) for v in s.split(","))
def fondo(a, x0, y0, x1, y1):
    h, w = a.shape[:2]; x0, y0, x1, y1 = max(0, x0 - 8), max(0, y0 - 8), min(w, x1 + 8), min(h, y1 + 8)
    r = np.concatenate([a[y0:y1, x0:x0 + 2].reshape(-1, 3), a[y0:y1, x1 - 2:x1].reshape(-1, 3), a[y0:y0 + 2, x0:x1].reshape(-1, 3), a[y1 - 2:y1, x0:x1].reshape(-1, 3)])
    return np.median(r, axis=0).astype(np.uint8)
def cuadrar(c):
    s = max(c.size); l = Image.new("RGB", (s, s), (255, 255, 255)); l.paste(c, ((s - c.width) // 2, (s - c.height) // 2)); return l.resize((720, 720), Image.LANCZOS)
def recorte(a, pal, box):
    X0, Y0, X1, Y1 = box; b = a.copy()
    for w in pal:
        x0, y0, x1, y1 = w["x"], w["y"], w["x"] + w["w"], w["y"] + w["h"]
        fuera = x1 < X0 or x0 > X1 or y1 < Y0 or y0 > Y1
        dentro = x0 >= X0 and x1 <= X1 and y0 >= Y0 and y1 <= Y1
        if fuera: continue
        if (not dentro and w["c"] > 20) or (dentro and PRECIO.search(w["t"])):
            xa, ya, xb, yb = max(0, x0 - 6), max(0, y0 - 6), min(b.shape[1], x1 + 6), min(b.shape[0], y1 + 6)
            b[ya:yb, xa:xb] = fondo(b, xa, ya, xb, yb)
    return Image.fromarray(b[Y0:Y1, X0:X1])
LAB = re.compile(r"^([A-ZÁÉÍÓÚÑ][\wÁÉÍÓÚÑáéíóúñ/\.\-\s]{1,28}?):\s*(.*)$")
def leer(im, box):
    W, H = im.size; x0, y0, x1, y1 = box
    c = im.crop((x0, y0, x1, y1)); c = c.resize((c.width * 2, c.height * 2), Image.LANCZOS)
    with tempfile.TemporaryDirectory() as d:
        c.save(d + "/s.png")
        t = subprocess.run(["tesseract", d + "/s.png", "-", "-l", "spa", "--psm", "6", "tsv"], capture_output=True, text=True).stdout
    L = {}
    for r in csv.DictReader(io.StringIO(t), delimiter="\t", quoting=csv.QUOTE_NONE):
        if r["level"] != "5" or not r["text"].strip() or float(r["conf"]) < 0: continue
        k = (r["block_num"], r["par_num"], r["line_num"]); L.setdefault(k, []).append(r)
    out = []
    for ws in L.values():
        conf = sum(float(w["conf"]) for w in ws) / len(ws)
        txt = " ".join(w["text"] for w in ws).strip(" |-_·•*©®")
        txt = re.sub(r"^[^\wÁÉÍÓÚÑáéíóúñ\d]+\s*", "", txt)
        out.append((min(int(w["top"]) for w in ws), max(int(w["top"]) + int(w["height"]) for w in ws), txt, conf))
    out.sort()
    return out
def items(lineas):
    its = []; prev = None; pend = None
    for top, bot, txt, conf in lineas:
        if conf < 62 or len(txt) < 3: continue
        h = bot - top
        if pend is not None:
            its.append([pend + " " + txt, conf]); pend = None; prev = (top, bot); continue
        if txt.endswith(":") and len(txt) < 32:
            pend = txt; prev = (top, bot); continue
        nuevo = prev is None or top - prev[1] > 0.45 * h or bool(LAB.match(txt))
        if nuevo or not its: its.append([txt, conf])
        else: its[-1][0] += " " + txt; its[-1][1] = (its[-1][1] + conf) / 2
        prev = (top, bot)
    return its
def sane(t):
    n = len(t)
    return n >= 4 and sum(ch.isalpha() or ch.isdigit() or ch in " .,:;-/()%+*xX×°\"'’áéíóúñÁÉÍÓÚÑ" for ch in t) / n > .93 and not re.search(r"\b[bcdfghjklmnpqrstvwxz]{5,}\b", t, re.I)
res = {}
for ln in open(CAJ):
    ln = ln.strip()
    if not ln: continue
    p_ = ln.split("|"); p = int(p_[0])
    f = glob.glob(f"{PAG}/{p:04d}*.jpg")
    if not f: continue
    im = Image.open(f[0]).convert("RGB"); W, H = im.size; a = np.asarray(im)
    pal = []
    for n in (f"p-{p:04d}.json", f"r-{p:04d}.json"):
        if os.path.exists(f"{OCR}/{n}"): pal += json.load(open(f"{OCR}/{n}"))
    px = lambda s: (int(fr(s)[0] * W), int(fr(s)[1] * H), int(fr(s)[2] * W), int(fr(s)[3] * H))
    cuadrar(recorte(a, pal, px(p_[1]))).save(f"{OUT}/{p}-0.webp", quality=84)
    ex = [e for e in (p_[3].split(";") if len(p_) > 3 and p_[3] != "-" else []) if e]
    for i, e in enumerate(ex): cuadrar(recorte(a, pal, px(e))).save(f"{OUT}/{p}-{i + 1}.webp", quality=84)
    pares, texto = [], []
    for e in (p_[2].split(";") if len(p_) > 2 and p_[2] != "-" else []):
        for t, c in items(leer(im, px(e))):
            t = re.sub(r"\s+", " ", t).strip()
            if not sane(t): continue
            m = LAB.match(t)
            if m and m.group(2).strip(): pares.append([m.group(1).strip(), m.group(2).strip().rstrip(".")])
            elif m: continue
            else: texto.append(t.rstrip("."))
    res[p] = {"extras": len(ex), "pares": pares[:12], "texto": texto[:10]}
json.dump(res, open(f"{OUT}/_specs.json", "w"), ensure_ascii=False, indent=1)
print(len(res))
