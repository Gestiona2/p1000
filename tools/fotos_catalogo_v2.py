"""Busca en cada página del catálogo LJ los rectángulos grandes SIN texto (fotos del producto y paneles),
evitando precios, títulos, viñetas y el pie. Devuelve hasta 3 recortes por página.
Uso: fotos_catalogo_v2.py <paginas> <ocr_lj> <salida> pagina..."""
import glob, json, os, re, sys
import numpy as np
from PIL import Image
PAG, OCR, OUT = sys.argv[1:4]
GX, GY = 100, 56
PRECIO = re.compile(r"\$|\d{1,3}[.,]\d{3}|MAYOR|P\.?V\.?P|PRECIO|UNIDAD", re.I)
def maximal(libre, min_cells):
    """Mayor rectángulo de celdas libres (método del histograma). Devuelve (area, x0,y0,x1,y1) o None."""
    h = np.zeros(GX, int); mejor = None
    for y in range(GY):
        h = np.where(libre[y], h + 1, 0)
        st = []
        for x in range(GX + 1):
            cur = h[x] if x < GX else 0
            ini = x
            while st and st[-1][1] >= cur:
                i, alt = st.pop(); w = x - i
                ar = (min(w, 56*2) * alt)
                asp = min(w * 2000 / GX, alt * 1125 / GY) / max(w * 2000 / GX, alt * 1125 / GY)
                sc = w * alt * (asp ** .35)
                if alt >= 6 and w >= 6 and w * alt >= min_cells and (mejor is None or sc > mejor[0]):
                    mejor = (sc, i, y - alt + 1, x, y + 1)
                ini = i
            st.append((ini, cur))
    return mejor
def procesar(p):
    f = glob.glob(f"{PAG}/{p:04d}*.jpg")
    if not f: return []
    im = Image.open(f[0]).convert("RGB"); W, H = im.size
    pal = []
    for n in (f"p-{p:04d}.json", f"r-{p:04d}.json"):
        q = f"{OCR}/{n}"
        if os.path.exists(q): pal += json.load(open(q))
    blq = np.zeros((GY, GX), bool)
    blq[int(GY * .86):, :] = True                      # pie con teléfono y redes
    for w in pal:
        if w["c"] < 55 or len(w["t"]) < 2: continue
        precio = bool(PRECIO.search(w["t"]))
        if not precio and w["h"] < 15: continue
        m = 70 if precio else 6
        x0, y0 = max(0, int((w["x"] - m) / W * GX)), max(0, int((w["y"] - m) / H * GY))
        x1, y1 = min(GX, int((w["x"] + w["w"] + m) / W * GX) + 1), min(GY, int((w["y"] + w["h"] + m) / H * GY) + 1)
        blq[y0:y1, x0:x1] = True
    sal = []
    for k in range(3):
        r = maximal(~blq, 220 if k == 0 else 120)
        if not r: break
        _, x0, y0, x1, y1 = r
        blq[y0:y1, x0:x1] = True
        sal.append(im.crop((int(x0 / GX * W), int(y0 / GY * H), int(x1 / GX * W), int(y1 / GY * H))))
    return sal
res = {}
for p in map(int, sys.argv[4:]):
    for i, c in enumerate(procesar(p)):
        s = max(c.size); l = Image.new("RGB", (s, s), (255, 255, 255)); l.paste(c, ((s - c.width) // 2, (s - c.height) // 2))
        l.resize((720, 720), Image.LANCZOS).save(f"{OUT}/{p}-{i}.webp", quality=84)
        res.setdefault(p, []).append(i)
json.dump(res, open(f"{OUT}/_res.json", "w"))
print(len(res))
