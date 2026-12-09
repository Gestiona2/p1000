"""Fotos y características desde las páginas del catálogo LJ.
- Foto principal: la zona más grande sin precios; se PINTAN las letras sueltas del catálogo que queden dentro o cortadas en el borde.
- Fotos extra: paneles/fotos que quedan sueltos fuera de la principal y tienen el borde limpio (no cortan el producto).
- Características: líneas de texto de la columna de viñetas (OCR), limpias; las dudosas se descartan.
Uso: fotos_v3.py <paginas> <ocr_lj> <salida> pagina...   (escribe NN-0.webp, NN-1.webp... y caract.json)"""
import glob, json, os, re, sys
import numpy as np
from PIL import Image
PAG, OCR, OUT = sys.argv[1:4]
PRECIO = re.compile(r"\$|\d{1,3}[.,]\d{3}|MAYOR|P\.?V\.?P|PRECIO|UNIDAD|ENV[IÍ]OS|LOCAL|WHATSAPP|CENTRO|MAYORISTA", re.I)
GX, GY = 100, 56
def cargar(p):
    pal = []
    for n in (f"p-{p:04d}.json", f"r-{p:04d}.json"):
        q = f"{OCR}/{n}"
        if os.path.exists(q): pal += json.load(open(q))
    return [w for w in pal if w["c"] >= 50 and w["t"].strip()]
def fondo(a, x0, y0, x1, y1):
    h, w = a.shape[:2]
    x0, y0, x1, y1 = max(0, x0 - 12), max(0, y0 - 12), min(w, x1 + 12), min(h, y1 + 12)
    anillo = np.concatenate([a[y0:y1, x0:x0 + 3].reshape(-1, 3), a[y0:y1, x1 - 3:x1].reshape(-1, 3), a[y0:y0 + 3, x0:x1].reshape(-1, 3), a[y1 - 3:y1, x0:x1].reshape(-1, 3)])
    return np.median(anillo, axis=0).astype(np.uint8)
def rect_libre(blq, min_cells, asp_peso=.35):
    h = np.zeros(GX, int); mejor = None
    for y in range(GY):
        h = np.where(~blq[y], h + 1, 0); st = []
        for x in range(GX + 1):
            cur = h[x] if x < GX else 0; ini = x
            while st and st[-1][1] >= cur:
                i, alt = st.pop(); w = x - i
                a, b = w * 2000 / GX, alt * 1125 / GY
                sc = w * alt * (min(a, b) / max(a, b)) ** asp_peso
                if alt >= 6 and w >= 6 and w * alt >= min_cells and (mejor is None or sc > mejor[0]): mejor = (sc, i, y - alt + 1, x, y + 1)
                ini = i
            st.append((ini, cur))
    return mejor
def borde_limpio(a, r):
    x0, y0, x1, y1 = r; sub = a[y0:y1, x0:x1].astype(int)
    if sub.shape[0] < 20 or sub.shape[1] < 20: return False
    b = np.concatenate([sub[:3].reshape(-1, 3), sub[-3:].reshape(-1, 3), sub[:, :3].reshape(-1, 3), sub[:, -3:].reshape(-1, 3)])
    med = np.median(b, axis=0)
    return (np.abs(b - med).sum(axis=1) > 60).mean() < .04
def cuadrar(c):
    s = max(c.size); l = Image.new("RGB", (s, s), (255, 255, 255)); l.paste(c, ((s - c.width) // 2, (s - c.height) // 2)); return l.resize((720, 720), Image.LANCZOS)
def lineas(pal, x_max, y_min, y_max):
    ws = [w for w in pal if w["x"] + w["w"] <= x_max + 20 and y_min <= w["y"] <= y_max and not PRECIO.search(w["t"]) and 12 <= w["h"] <= 34]
    ws.sort(key=lambda w: (w["y"], w["x"])); L = []
    for w in ws:
        if L and abs(L[-1][0] - w["y"]) < 10: L[-1][1].append(w)
        else: L.append([w["y"], [w]])
    out = []
    for _, ws_ in L:
        ws_.sort(key=lambda w: w["x"]); vistos = []
        for w in ws_:
            if any(abs(w["x"] - v["x"]) < 8 and w["t"] == v["t"] for v in vistos): continue
            vistos.append(w)
        t = " ".join(w["t"] for w in vistos).strip(" |-_.,:;*·•")
        conf = sum(w["c"] for w in vistos) / len(vistos)
        if len(t) >= 6 and conf >= 70 and sum(ch.isalpha() or ch.isdigit() or ch in " .,:;-*/xX()%+" for ch in t) / len(t) > .9: out.append(t)
    return out
res, caract = {}, {}
for p in map(int, sys.argv[4:]):
    f = glob.glob(f"{PAG}/{p:04d}*.jpg")
    if not f: continue
    im = Image.open(f[0]).convert("RGB"); W, H = im.size; a = np.asarray(im).copy(); pal = cargar(p)
    cajas = [(w["x"] - 90, w["y"] - 90, w["x"] + w["w"] + 90, w["y"] + w["h"] + 90) for w in pal if PRECIO.search(w["t"]) and w["y"] < H * .92]
    if not cajas: continue
    # principal: la región libre de precios y pie, la más grande y cuadrada
    blq = np.zeros((GY, GX), bool); blq[int(GY * .87):, :] = True
    for x0, y0, x1, y1 in cajas: blq[max(0, int(y0 / H * GY)):int(y1 / H * GY) + 1, max(0, int(x0 / W * GX)):int(x1 / W * GX) + 1] = True
    # texto de catálogo (grande) también bloquea la búsqueda del PRINCIPAL solo en la columna izquierda
    izq = min([w["x"] for w in pal if 36 <= w["h"] <= 120 and w["x"] > W * .02] + [W * .30])
    r = rect_libre(blq, 300)
    if not r: continue
    _, gx0, gy0, gx1, gy1 = r; X0, Y0, X1, Y1 = int(gx0 / GX * W), int(gy0 / GY * H), int(gx1 / GX * W), int(gy1 / GY * H)
    # pintar letras sueltas dentro / cortadas
    for w in pal:
        x0, y0, x1, y1 = w["x"], w["y"], w["x"] + w["w"], w["y"] + w["h"]
        dentro = x0 >= X0 and x1 <= X1 and y0 >= Y0 and y1 <= Y1
        cruza = not (x1 < X0 or x0 > X1 or y1 < Y0 or y0 > Y1) and not dentro
        if cruza or (dentro and w["h"] >= 24 and len(w["t"]) >= 2):
            xa, ya, xb, yb = max(0, x0 - 5), max(0, y0 - 5), min(W, x1 + 5), min(H, y1 + 5)
            a[ya:yb, xa:xb] = fondo(a, xa, ya, xb, yb)
    imp = Image.fromarray(a); sal = [imp.crop((X0, Y0, X1, Y1))]
    # extras: bloquear la principal y todo el texto, buscar paneles de borde limpio
    blq2 = blq.copy(); blq2[gy0:gy1, gx0:gx1] = True
    for w in pal:
        if w["h"] >= 15: blq2[max(0, int(w["y"] / H * GY)):int((w["y"] + w["h"]) / H * GY) + 1, max(0, int(w["x"] / W * GX)):int((w["x"] + w["w"]) / W * GX) + 1] = True
    for _ in range(3):
        r2 = rect_libre(blq2, 140)
        if not r2: break
        _, a0, b0, a1, b1 = r2; blq2[b0:b1, a0:a1] = True
        box = (int(a0 / GX * W), int(b0 / GY * H), int(a1 / GX * W), int(b1 / GY * H))
        if borde_limpio(a, box) and len(sal) < 4: sal.append(imp.crop(box))
    for i, c in enumerate(sal): cuadrar(c).save(f"{OUT}/{p}-{i}.webp", quality=84)
    res[p] = len(sal)
    caract[p] = lineas(pal, X0, int(H * .2), int(H * .86))[:10]
json.dump({"n": res, "caract": caract}, open(f"{OUT}/_res.json", "w"), ensure_ascii=False)
print(len(res))
