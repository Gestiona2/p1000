"""Carga el segundo lote de LJ (power banks, radios, computador, luces/soportes) con foto recortada.
Uso: importar_lj_extra.py filas.json carpeta_fotos pagina_agotada,..."""
import json, re, shutil, sys, unicodedata
filas = json.load(open(sys.argv[1], encoding="utf-8")); FOT = sys.argv[2]
ok = set(json.load(open(sys.argv[4] if len(sys.argv) > 4 else f"{FOT}/../fotos2.json"))["ok"]) - {int(x) for x in sys.argv[3].split(",")}
T = {20:"Control inalámbrico para PS4",26:"Protector de voltaje con 8 salidas",27:"Protector de voltaje con 4 salidas",81:"Soporte multifuncional giratorio",
 723:"Radio portátil con MP3",737:"Radio portátil con USB",892:"Parlante para computador",893:"Parlante para computador",894:"Parlante para computador",895:"Parlante para computador",
 896:"Barra de sonido Bluetooth",897:"Parlante gamer",925:"Soporte de TV con brazo",926:"Soporte de TV con brazo",927:"Soporte de TV con brazo",930:"Soporte de TV con brazo",932:"Soporte fijo de TV",
 946:"Soporte para portátil",962:"Soporte de pecho para celular y cámara",981:"Soporte para micrófono",983:"Soporte magnético para teléfono",1009:"Gafas de sol con cámara",
 1069:"Micrófono de diadema para cabina",1080:"Pantalla CarPlay para moto",1091:"Telón con trípode para proyector",1092:"Telón eléctrico para proyector",1118:"Adaptador CarPlay",1119:"Adaptador CarPlay",
 999:"Cámara de seguridad WiFi",1005:"Cámara de seguridad solar 4G con luz",1006:"Cámara de seguridad solar 4G",1007:"Cámara de seguridad 4G",1115:"Micrófono de solapa",713:"Radio parlante",
 723:"Radio portátil con MP3",58:"Power bank",486:"Power bank Niatec 30.000 mAh",907:"Memoria micro SD Maxell 256 GB",908:"Memoria micro SD Maxell 64 GB",909:"Memoria micro SD Maxell 32 GB",
 910:"Disco sólido Maxell 512 GB",911:"Memoria USB Maxell 512 GB",912:"Memoria USB Maxell 128 GB",913:"Memoria USB Maxell 16 GB",916:"Memoria USB Maxell 64 GB",917:"Memoria USB metálica Maxell 32 GB",918:"Memoria USB metálica Maxell 64 GB",919:"Memoria USB OTG Maxell 64 GB"}
def slug(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:70]
def sub(r, titulo):
    n = titulo.lower()
    if "audífono" in n: return "audifonos"
    if re.search(r"radio|parlante|cabina|barra", n): return "parlantes"
    if re.search(r"cargador|power bank|protector|transmisor", n): return "cargadores"
    if re.search(r"carplay|carro|inversor", n): return "carro"
    if re.search(r"micrófono", n): return "microfonos"
    if re.search(r"cámara|gafas", n): return "camaras"
    if re.search(r"linterna|luz led", n): return "luces-y-ventiladores"
    if re.search(r"soporte|trípode|telón", n): return "soportes-y-tripodes"
    return "computador"
P = json.load(open("src/datos/productos.json", encoding="utf-8")); ex = {p["slug"] for p in P}
mayor = max(int(p["codigo"].split("-")[1]) for p in P if p["codigo"].startswith("TEC-")); nuevos = 0; salto = []
for r in filas:
    p = r["p"]
    if p not in ok: salto.append(p); continue
    if any(q.get('origen', {}).get('pagina_pdf') == p for q in P): continue
    t = T.get(p) or " ".join(x for x in (r["tipo"], r["marca"], r["ref"]) if x)
    if p not in T and r["ref"] and r["ref"] not in t: t += " " + r["ref"]
    if p in T and r["ref"] and r["ref"] not in t and p not in (907,908,909,910,911,912,913,916,917,918,919): t += " " + r["ref"]
    s = slug(t)
    if s in ex: s += f"-{p}"
    ex.add(s); mayor += 1; nuevos += 1
    shutil.copy(f"{FOT}/{p}.webp", f"public/img/productos/tecnologia/{s}.webp")
    marca = r["marca"] or None
    P.append({"slug": s, "titulo": t, "codigo_proveedor": r["ref"] or r["ref0"][:16], "precio": r["pv"], "precio_antes": None, "descuento": None,
        "categoria": "tecnologia", "categorias": [], "subcategorias": [sub(r, t)], "marca": marca, "color": None, "colores": [], "modelo": None, "material": None,
        "tallas": [], "stock": True, "destacado": False, "promo_flash": False, "promo_flash_vence": None, "promo_flash_donde": None,
        "imagenes": [f"/img/productos/tecnologia/{s}.webp"], "caracteristicas": [],
        "descripcion": f"{t}. Consulta colores, modelos y disponibilidad por WhatsApp.",
        "origen": {"fuente": "catalogo-lj-mayorista-2026-12-07", "pagina_pdf": p, "precio_mayorista": r["my"], "pvp_sugerido": r["pv"],
                   "precio": "P.V.P. sugerido por el proveedor", "imagen": "recortada del catálogo (automática)", "descripcion": "provisional: solo nombre", "lote": 2},
        "codigo": f"TEC-{mayor:04d}"})
json.dump(P, open("src/datos/productos.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
C = json.load(open("src/datos/categorias.json", encoding="utf-8")); t = next(c for c in C if c["slug"] == "tecnologia")
if not any(s["slug"] == "computador" for s in t["subcategorias"]): t["subcategorias"].append({"slug": "computador", "nombre": "Computador y gamer", "grupo": "Tipo"})
json.dump(C, open("src/datos/categorias.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("nuevos", nuevos, "sin foto", salto)
