"""Aplica a productos.json las fotos y características de fotos_cajas.py. Uso: aplicar_fotos_cajas.py <carpeta_salida> [paginas_a_omitir_csv]"""
import json, shutil, sys
S = sys.argv[1]; omit = {int(v) for v in (sys.argv[2].split(",") if len(sys.argv) > 2 else []) if v}
R = json.load(open(f"{S}/_specs.json")); P = json.load(open("src/datos/productos.json")); n = 0
for x in P:
    p = str(x["origen"].get("pagina_pdf"))
    if x["categoria"] != "tecnologia" or p not in R or int(p) in omit: continue
    r = R[p]; base = f"public/img/productos/tecnologia/{x['slug']}"; imgs = []
    for i in range(r["extras"] + 1):
        dst = base + ("" if i == 0 else f"-{i + 1}") + ".webp"; shutil.copy(f"{S}/{p}-{i}.webp", dst); imgs.append(dst[len("public"):])
    x["imagenes"] = imgs
    if r["pares"]: x["caracteristicas"] = r["pares"]
    if r["texto"]:
        t = ". ".join(s[0].upper() + s[1:] for s in r["texto"][:4]); x["descripcion"] = t + "."
    x["origen"]["imagen"] = f"recortes a mano del catálogo ({len(imgs)} foto/s)"; n += 1
json.dump(P, open("src/datos/productos.json", "w"), ensure_ascii=False, indent=1); print(n)
