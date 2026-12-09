"""Importa perfumes desde un catálogo de REFERENCIA (no es el proveedor de P1000).

De la referencia se toma: nombre, foto (provisional), contenido en ml, género y
el perfil olfativo ya clasificado. el precio se toma como base PROVISIONAL (+25.000, ver MARGEN) ni el
texto de la descripción (se redacta uno propio a partir de los datos).

Uso:
    python3 -I tools/importar_perfumes_referencia.py <carpeta_referencia>

<carpeta_referencia> contiene data/distritoperfume_todos.json e imagenes/.
Reemplaza los productos de perfumería anteriores importados de la misma fuente
y conserva todo lo demás (calzado, etc.).
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from codigos import asignar_codigos  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
PRODUCTOS = RAIZ / "src/datos/productos.json"
CARPETA_IMG = RAIZ / "public/img/productos/perfumeria"
FUENTE = "referencia-distritoperfume"
# Precio PROVISIONAL acordado con el dueño (2026-12-08): precio de la referencia + 25.000,
# redondeado hacia arriba a un valor terminado en 900. Se ajusta luego con el costo real.
MARGEN = 25000


def precio_provisional(ref):
    try:
        base = float(ref.get("precio_cop_num") or ref.get("precio_cop") or 0)
    except (TypeError, ValueError):
        return None
    if base <= 0:
        return None
    valor = int(base) + MARGEN
    return (valor + 99) // 1000 * 1000 + 900 if valor % 1000 > 900 else valor // 1000 * 1000 + 900

ARABES = [
    "Lattafa", "Armaf", "Afnan", "Al Haramain", "Rasasi", "Maison Alhambra", "Ard Al Zaafaran",
    "Zimaya", "French Avenue", "Fragrance World", "Rayhaan", "Al Wataniah", "Nusuk", "Paris Corner",
    "Swiss Arabian", "Ajmal", "Asdaaf", "Khadlaj", "Orientica", "Bharara", "Floraïku", "Nabeel",
    "Al Rehab", "Maison Asrar", "Riiffs", "Ahmed Al Maghribi", "Dumont", "Emir",
]
# Líneas árabes conocidas que a veces llegan sin el nombre de la casa.
LINEAS_ARABES = {
    "yara": "Lattafa", "asad": "Lattafa", "khamrah": "Lattafa", "badee al oud": "Lattafa",
    "fakhar": "Lattafa", "qaed al fursan": "Lattafa", "shaheen": "Lattafa", "hayaati": "Lattafa",
    "ana abiyedh": "Lattafa", "club de nuit": "Armaf", "odyssey": "Armaf", "9pm": "Afnan",
    "supremacy": "Afnan", "turathi": "Afnan", "hawas": "Rasasi", "amber oud": "Al Haramain",
    "vulcan": "French Avenue", "eclaire": "Lattafa", "mayar": "Lattafa",
}
INTERNACIONALES = [
    "Carolina Herrera", "Giorgio Armani", "Armani", "Dior", "Chanel", "Hermès", "Versace", "Paco Rabanne",
    "Jean Paul Gaultier", "Yves Saint Laurent", "Tom Ford", "Creed", "Lancôme", "Lancome", "Givenchy",
    "Prada", "Valentino", "Dolce & Gabbana", "Azzaro", "Montblanc", "Hugo Boss", "Calvin Klein",
    "Bvlgari", "Kenzo", "Lacoste", "Ariana Grande", "Victoria's Secret", "Moschino", "Burberry", "Gucci",
    "Mugler", "Jo Malone", "Kilian", "Xerjoff", "Parfums de Marly", "Initio", "Nishane", "Mancera",
    "Montale", "Tommy Hilfiger", "Ralph Lauren", "Mercedes Benz", "Ferrari", "Victorinox", "Tous",
    "Chloé", "Chloe", "Loewe", "Perry Ellis", "Paris Hilton", "Jean Pascal", "Clive Christian",
    "Sabrina Carpenter", "Antonio Banderas", "Nina Ricci", "Issey Miyake", "Davidoff", "Bentley",
    "Escada", "Benetton", "Cacharel", "Coach", "Michael Kors", "Marc Jacobs", "Halloway", "Hollister",
]
EXCLUIR = re.compile(
    r"\b1\.1\b|tipo original|bolsa de la|perfumeros recargables|reventa|emprendedor|flash sale",
    re.I,
)
LIMPIAR = [
    re.compile(r"\s*\((?:tipo original|caja econ[oó]mica)\)", re.I),
    re.compile(r"\s+en caja eco(?:n[oó]mica)?\b", re.I),
    re.compile(r"\s+tipo original\b", re.I),
]

AROMAS = [  # (campo de la referencia, slug, nombre)
    ("dulce", "dulce", "Dulce"), ("citrico", "citrico", "Cítrico"), ("fresco", "fresco", "Fresco"),
    ("floral", "floral", "Floral"), ("frutal", "frutal", "Frutal"), ("amaderado", "amaderado", "Amaderado"),
    ("especiado", "especiado", "Especiado"), ("oriental", "oriental", "Oriental intenso"),
]
OCASIONES = [
    ("para_fiesta_noche", "noche", "Noche y fiesta"), ("para_seduccion", "cita", "Para seducir"),
    ("para_trabajo_negocios", "trabajo", "Trabajo"), ("para_diario", "diario", "Día a día"),
    ("huele_a_millonario", "lujoso", "Huele a lujo"),
]

SUBCATEGORIAS = (
    [{"slug": s, "nombre": n, "grupo": "Para"} for s, n in (("dama", "Dama"), ("caballero", "Caballero"), ("unisex", "Unisex"))]
    + [{"slug": "arabes", "nombre": "Árabes", "grupo": "Origen"},
       {"slug": "internacionales", "nombre": "Internacionales", "grupo": "Origen"}]
    + [{"slug": "perfume", "nombre": "Perfume", "grupo": "Tipo"},
       {"slug": "splash", "nombre": "Splash y body mist", "grupo": "Tipo"},
       {"slug": "sets", "nombre": "Sets y estuches", "grupo": "Tipo"}]
    + [{"slug": s, "nombre": n, "grupo": "Aroma"} for _, s, n in AROMAS]
    + [{"slug": s, "nombre": n, "grupo": "Ocasión"} for _, s, n in OCASIONES]
)


def slugify(texto):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:80]


def limpiar_nombre(nombre):
    for patron in LIMPIAR:
        nombre = patron.sub("", nombre)
    nombre = re.sub(r"\s{2,}", " ", nombre).strip(" -")
    if nombre.isupper():
        nombre = nombre.title()
    return nombre


def buscar(lista, texto):
    for marca in sorted(lista, key=len, reverse=True):
        if re.search(r"(?<![\w])" + re.escape(marca) + r"(?![\w])", texto, re.I):
            return marca
    return None


def casa(ref):
    nombre, desc = ref["nombre"], ref.get("descripcion", "")
    marca = buscar(ARABES, nombre)
    if not marca:
        for linea, casa_ in LINEAS_ARABES.items():
            if re.search(r"(?<![\w])" + re.escape(linea) + r"(?![\w])", nombre, re.I):
                marca = casa_
                break
    if marca:
        return marca, "arabes"
    internacional = buscar(INTERNACIONALES, nombre)
    if internacional:
        return internacional.replace("Giorgio Armani", "Armani"), "internacionales"
    marca = buscar([m for m in ARABES if m != "Emir"], desc)
    if marca:
        return marca, "arabes"
    return None, "internacionales"


def tipo(nombre):
    if re.search(r"estuche|set\b|combo|kit|x\s?\d", nombre, re.I):
        return "sets"
    if re.search(r"splash|body mist|mist\b", nombre, re.I):
        return "splash"
    return "perfume"


def unir(lista):
    lista = [x for x in lista if x]
    if len(lista) <= 1:
        return "".join(lista)
    return ", ".join(lista[:-1]) + " y " + lista[-1]


def describir(ref, nombre, genero, contenido):
    para = {"dama": "para dama", "caballero": "para caballero", "unisex": "unisex"}.get(genero, "")
    partes = [f"{nombre}: fragancia {para}".strip() + "."]
    perfil = [n.lower() for c, _, n in AROMAS if ref.get(c) == "Sí"]
    if perfil:
        partes.append(f"Perfil {unir(perfil[:4])}.")
    notas = re.sub(r"\s*\(.*?\)", "", ref.get("notas_perfil") or "").strip().rstrip(".")
    if notas:
        partes.append(f"Notas: {notas}.")
    ocas = [n.lower() for c, _, n in OCASIONES if ref.get(c) == "Sí" and c != "huele_a_millonario"]
    if ocas:
        partes.append(f"Ideal para {unir(ocas)}.")
    proyeccion = re.sub(r"\s*\(.*?\)", "", ref.get("proyeccion") or "").strip()
    if proyeccion:
        partes.append(f"Proyección {proyeccion.lower()}.")
    if contenido:
        partes.append(f"Presentación de {contenido} ml.")
    partes.append("Consulta precio y disponibilidad por WhatsApp.")
    return " ".join(partes)


def convertir(origen, destino):
    with Image.open(origen) as im:
        im = im.convert("RGB")
        im.thumbnail((720, 720))
        lienzo = Image.new("RGB", (720, 720), (255, 255, 255))
        lienzo.paste(im, ((720 - im.width) // 2, (720 - im.height) // 2))
        lienzo.save(destino, "WEBP", quality=74, method=6)


def main():
    carpeta = Path(sys.argv[1]).resolve()
    referencias = json.loads((carpeta / "data/distritoperfume_todos.json").read_text(encoding="utf-8"))
    CARPETA_IMG.mkdir(parents=True, exist_ok=True)

    productos = json.loads(PRODUCTOS.read_text(encoding="utf-8"))
    # Los códigos P1000 de una importación anterior se conservan por slug.
    anteriores = {p["slug"]: p["codigo"] for p in productos if p.get("codigo")}
    productos = [p for p in productos if (p.get("origen") or {}).get("fuente") != FUENTE]
    usados = {p["slug"] for p in productos}
    vistos, nuevos, excluidos = set(), [], []

    for ref in referencias:
        if EXCLUIR.search(ref["nombre"]):
            excluidos.append(ref["nombre"])
            continue
        nombre = limpiar_nombre(ref["nombre"])
        clave = slugify(nombre)
        if clave in vistos:
            excluidos.append(ref["nombre"] + " (repetido)")
            continue
        imagen = carpeta / ref.get("imagen_local", "")
        if ref.get("imagen_estado") != "downloaded" or not imagen.is_file():
            excluidos.append(ref["nombre"] + " (sin foto)")
            continue
        vistos.add(clave)
        slug = clave
        n = 2
        while slug in usados:
            slug = f"{clave}-{n}"
            n += 1
        usados.add(slug)

        genero = {"Dama": "dama", "Caballero": "caballero", "Unisex": "unisex"}.get(ref.get("genero_inferido"))
        marca, linea = casa(ref)
        ml = re.search(r"(\d{2,3})\s*ml", ref.get("descripcion", "") + " " + ref["nombre"], re.I)
        contenido = ml.group(1) if ml else None
        subs = [s for s in (genero, linea, tipo(nombre)) if s]
        subs += [s for c, s, _ in AROMAS if ref.get(c) == "Sí"]
        subs += [s for c, s, _ in OCASIONES if ref.get(c) == "Sí"]

        archivo = CARPETA_IMG / f"{slug}.webp"
        if not archivo.exists():
            convertir(imagen, archivo)

        nuevos.append({
            "slug": slug,
            "titulo": nombre,
            "codigo_proveedor": None,
            "precio": precio_provisional(ref),
            "precio_antes": None,
            "descuento": None,
            "categoria": "perfumeria",
            "categorias": [],
            "subcategorias": subs,
            "marca": marca,
            "color": None,
            "modelo": None,
            "material": None,
            "contenido_ml": contenido,
            "tallas": [],
            "stock": True,
            "destacado": False,
            "promo_flash": False,
            "promo_flash_vence": None,
            "promo_flash_donde": None,
            "imagenes": [f"/img/productos/perfumeria/{slug}.webp"],
            "descripcion": describir(ref, nombre, genero, contenido),
            "origen": {
                "fuente": FUENTE,
                "url_referencia": ref.get("url_producto"),
                "titulo": "referencia",
                "precio": "provisional: referencia + 25.000",
                "imagen": "provisional (foto de la referencia)",
                "descripcion": "redactada desde la clasificación",
            },
        })

    asignar_codigos(productos + nuevos, anteriores)
    PRODUCTOS.write_text(json.dumps(productos + nuevos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Importados: {len(nuevos)} · Excluidos: {len(excluidos)}")
    for e in excluidos:
        print("  -", e)
    print("Árabes:", sum("arabes" in p["subcategorias"] for p in nuevos),
          "· Internacionales:", sum("internacionales" in p["subcategorias"] for p in nuevos))


if __name__ == "__main__":
    main()
