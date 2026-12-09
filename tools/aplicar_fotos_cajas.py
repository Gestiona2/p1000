"""Aplica a productos.json las fotos y características de fotos_cajas.py (con limpieza del OCR).
Uso: aplicar_fotos_cajas.py <carpeta_salida> [paginas_a_omitir_csv]"""
import json, re, shutil, sys
S = sys.argv[1]; omit = {int(v) for v in (sys.argv[2].split(",") if len(sys.argv) > 2 else []) if v}
R = json.load(open(f"{S}/_specs.json")); P = json.load(open("src/datos/productos.json")); n = 0
RUIDO = re.compile(r"(?<!\S)(?:[A-ZÁÉÍÓÚ]|[a-zA-Z]{1,2}\)|\d{1,2}\))(?=\s)")   # E, O, Q, Lo), 38)
def limpia(t):
    t = RUIDO.sub("", t); t = re.sub(r"^(?:[a-z]{1,3}\s+)(?=[A-ZÁÉÍÓÚ])", "", t.strip())
    t = re.sub(r"\s+", " ", t).strip(" .,;:-")
    return t
def mayus(t): return len(re.sub(r"[^A-Za-zÁÉÍÓÚÑ]", "", t)) >= 4 and t == t.upper()
def pares_y_texto(r):
    pares, texto = [], []
    for k, v in r["pares"]:
        k, v = limpia(k), limpia(v)
        m = re.search(r"\s[A-Za-zÁÉÍÓÚ]{1,3}\)\s+", v)
        if m: v = limpia(v[:m.start()])
        if len(k) >= 3 and len(v) >= 3 and not mayus(k): pares.append([k, v])
    for t in r["texto"]:
        t = limpia(t)
        if len(t) < 8 or mayus(t): continue
        texto.append(t)
    return pares[:10], texto[:8]
vistos = set()
for x in P:
    p = str(x["origen"].get("pagina_pdf"))
    if x["categoria"] != "tecnologia" or p not in R or int(p) in omit: continue
    r = R[p]; base = f"public/img/productos/tecnologia/{x['slug']}"; imgs = []
    for i in range(r["extras"] + 1):
        dst = base + ("" if i == 0 else f"-{i + 1}") + ".webp"; shutil.copy(f"{S}/{p}-{i}.webp", dst); imgs.append(dst[len("public"):])
    x["imagenes"] = imgs
    pares, texto = pares_y_texto(r)
    if pares: x["caracteristicas"] = pares
    if texto: x["descripcion"] = ". ".join(s[0].upper() + s[1:] for s in texto[:4]) + "."
    x["origen"]["imagen"] = f"recortes a mano del catálogo ({len(imgs)} foto/s)"; n += 1
json.dump(P, open("src/datos/productos.json", "w"), ensure_ascii=False, indent=1); print(n)
