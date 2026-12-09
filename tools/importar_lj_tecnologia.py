"""Carga a Tecnología los productos del Excel de análisis LJ (hojas 'Ganadores LJ' y 'Descartados').
Precio público = P.V.P. sugerido. El mayorista queda solo en `origen` (no se pinta en la web).
Fotos provisionales: hay que recortar la foto limpia de cada página del catálogo."""
import json, re, sys, unicodedata
from openpyxl import load_workbook
XLSX = sys.argv[1]
AGOT = {770,772,774,776,792,793,808,810,816,818,822,835,839,995,1061}
MARCAS = ["Wahl","Remington","Revlon","Winning Star","Baihuo","Nano-Tec","T&G","SGS","Sokany","igs","Maxell","Mozer","Ramitech","Xiaomi","Mohl","MDHL","Beston","Jertech","Geniu","NeePho"]
def slug(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:70]
def subcat(n, cat):
    n = n.lower()
    if re.search(r"audífono|audifono", n): return "audifonos"
    if re.search(r"parlante|radio|altavoz", n): return "parlantes"
    if re.search(r"reloj|anillo|banda inteligente", n): return "smartwatch"
    if re.search(r"micrófono|microfono|karaoke|megáfono", n): return "microfonos"
    if re.search(r"cámara|camara|gafas|timbre|alarma|gps", n): return "camaras"
    if re.search(r"proyector|consola|videojuego|televisor|telón", n): return "pantallas-y-juegos"
    if re.search(r"máquina|maquina|afeitadora|trimmer|patillera|secador|rizadora|cepillo|plancha|depiladora|quitamotas|wahl|recortadora|pinza", n): return "cuidado-personal"
    if re.search(r"freidora|licuadora|sandwich|tostadora|hervidor|sacacorchos|termo|humidificador|sopladora|sombrilla|arte", n): return "hogar-y-cocina"
    if re.search(r"lámpara|lampara|luz|aro|linterna|ventilador|panel", n): return "luces-y-ventiladores"
    if re.search(r"trípode|tripode|soporte|estabilizador", n): return "soportes-y-tripodes"
    if re.search(r"compresor|iniciador|carro", n): return "carro"
    return "accesorios-celular"
def codigo(titulo, ref):
    for t in re.findall(r"[A-Za-z]{0,4}[-]?[A-Za-z]*\d[A-Za-z0-9\-\.]*", titulo):
        if len(t) >= 3: return t
    return (ref or "")[:16]
wb = load_workbook(XLSX, data_only=True)
filas = []
for nom, off in (("Ganadores LJ", 1), ("Descartados", 0)):
    ws = wb[nom]
    for r in list(ws.iter_rows(min_row=2, values_only=True)):
        r = r[off:]
        filas.append(dict(pag=r[1], ref=r[2], n=r[3], my=r[5], pvp0=r[6], pvs=r[7], desc=(nom == "Descartados")))
P = json.load(open("src/datos/productos.json", encoding="utf-8"))
existentes = {p["slug"] for p in P}
mayor = max(int(p["codigo"].split("-")[1]) for p in P if p.get("codigo", "").startswith("TEC-"))
nuevos = 0
for f in filas:
    s = slug(f["n"])
    if s in existentes: s += f'-{f["pag"]}'
    if s in existentes: continue
    existentes.add(s)
    mayor += 1
    marca = next((m for m in MARCAS if m.lower() in f["n"].lower()), None)
    P.append({"slug": s, "titulo": f["n"], "codigo_proveedor": codigo(f["n"], f["ref"]), "precio": f["pvs"], "precio_antes": None,
        "descuento": None, "categoria": "tecnologia", "categorias": [], "subcategorias": [subcat(f["n"], None)], "marca": marca,
        "color": None, "colores": [], "modelo": None, "material": None, "tallas": [], "stock": f["pag"] not in AGOT,
        "destacado": False, "promo_flash": False, "promo_flash_vence": None, "promo_flash_donde": None,
        "imagenes": ["/img/placeholder.svg"], "caracteristicas": [],
        "descripcion": f'{f["n"]}. Consulta colores, modelos y disponibilidad por WhatsApp.',
        "origen": {"fuente": "catalogo-lj-mayorista-2026-12-07", "pagina_pdf": f["pag"], "precio_mayorista": f["my"], "pvp_sugerido": f["pvs"],
                   "precio": "P.V.P. sugerido (ajustado con competencia en 16 casos)", "imagen": "PENDIENTE: recortar foto limpia de la página del catálogo",
                   "descripcion": "provisional: solo nombre; faltan características", "descartado_por_domicilio": f["desc"]},
        "codigo": f"TEC-{mayor:04d}"})
    nuevos += 1
json.dump(P, open("src/datos/productos.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
C = json.load(open("src/datos/categorias.json", encoding="utf-8"))
t = next(c for c in C if c["slug"] == "tecnologia")
ex = {s["slug"] for s in t["subcategorias"]}
for sl, nm in (("microfonos","Micrófonos"),("camaras","Cámaras y seguridad"),("pantallas-y-juegos","Pantallas y juegos"),("cuidado-personal","Cuidado personal"),
               ("hogar-y-cocina","Hogar y cocina"),("luces-y-ventiladores","Luces y ventiladores"),("soportes-y-tripodes","Soportes y trípodes"),("carro","Carro")):
    if sl not in ex: t["subcategorias"].append({"slug": sl, "nombre": nm, "grupo": "Tipo"})
json.dump(C, open("src/datos/categorias.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("nuevos", nuevos)
