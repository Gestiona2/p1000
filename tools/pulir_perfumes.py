"""Pule los perfumes de Perfumissimo: marcas únicas, títulos bien escritos, género/origen
coherentes y descripciones sin relleno. Idempotente.
Uso: python3 -I tools/pulir_perfumes.py <carpeta perfumes_catalogo> [--escribir]"""
import csv, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import importar_perfumes_referencia as ref  # noqa: E402

MARCAS = {  # alias (minúsculas) -> nombre correcto
    "dolce gabbana": "Dolce & Gabbana", "dolce & gabbana": "Dolce & Gabbana", "mont blanc": "Montblanc",
    "montblanc": "Montblanc", "lancome": "Lancôme", "lancôme": "Lancôme", "ilmin": "Ilmin Parfums",
    "ilmin parfum": "Ilmin Parfums", "ilmin parfums": "Ilmin Parfums", "louis vouiton": "Louis Vuitton",
    "dumomt paris": "Dumont Paris", "dumont": "Dumont Paris", "bacarat": "Baccarat", "hermés": "Hermès",
    "hermes": "Hermès", "le labo": "Le Labo", "marly": "Parfums de Marly", "victoria secret": "Victoria's Secret",
    "dkny": "DKNY", "giles cantuel": "Gilles Cantuel", "giardibi di toscana": "Giardini di Toscana",
    "clinique happy": "Clinique", "ysl": "Yves Saint Laurent", "armani": "Giorgio Armani",
    "bond n°9 unisex karol g": "Bond No. 9", "bond n°9": "Bond No. 9", "dolce y gabbana": "Dolce & Gabbana",
    "hilfiger": "Tommy Hilfiger", "jesus del pozo": "Jesús del Pozo", "narciso rodríguez": "Narciso Rodriguez",
    "victoria`s secret": "Victoria's Secret", "giardibi di toscana": "Giardini di Toscana",
}
ARABES_EXTRA = {"Dumont Paris", "Ilmin Parfums", "Ahli", "Emper"}
# Correcciones puntuales (slug -> (marca, titulo))
PUNTUAL = {
    "y-yves-saint-laurent": ("Yves Saint Laurent", "Yves Saint Laurent Y"),
    "afnan-9-am-unisex": ("Afnan", "Afnan 9AM"),
    "tommy-hilfiger-tommy": ("Tommy Hilfiger", "Tommy Hilfiger Tommy"),
    "hilfiger-tommy-girl": ("Tommy Hilfiger", "Tommy Hilfiger Tommy Girl"),
    "acqua-di-gio-parfum": ("Giorgio Armani", "Giorgio Armani Acqua di Giò Parfum"),
    "scandal-gold": ("Jean Paul Gaultier", "Jean Paul Gaultier Scandal Gold"),
    "lolita-lempicka": ("Lolita Lempicka", "Lolita Lempicka"),
    "dama-mod-vainilla": ("Ariana Grande", "Ariana Grande Mod Vanilla"),
    "fred-hayman-touch-beverly-hills": ("Fred Hayman", "Fred Hayman Beverly Hills Touch"),
    "clinique-happy": ("Clinique", "Clinique Happy"),
    "bond-n9-unisex-karol-g-bleecker-street": ("Bond No. 9", "Bond No. 9 Bleecker Street"),
}
ERRATAS_TITULO = [
    (r"\blouis vouiton\b", "Louis Vuitton"), (r"\bdumomt\b", "Dumont"), (r"\bdolce gabbana\b", "Dolce & Gabbana"),
    (r"\bmont blanc\b", "Montblanc"), (r"\bbacarat\b", "Baccarat"), (r"\bhermés\b", "Hermès"),
    (r"\blancome\b", "Lancôme"), (r"\bvictoria`?'?s? secret\b", "Victoria's Secret"), (r"\bgiles cantuel\b", "Gilles Cantuel"),
    (r"\bralph laurent\b", "Ralph Lauren"), (r"\bpremiun\b", "Premium"), (r"\bhappines\b", "Happiness"),
    (r"\bmadnes\b", "Madness"), (r"\boverdosse\b", "Overdose"), (r"\btabacco vainille\b", "Tobacco Vanille"),
    (r"\beclarie\b", "Eclaire"), (r"\bbade['`]?e al oud\b", "Badee Al Oud"), (r"\bmill[oó]n\b", "Million"),
    (r"\bombrè\b", "Ombré"), (r"\bimpèratrice\b", "Impératrice"), (r"\bl'excés\b", "L'Excès"),
    (r"\bdolce y gabbana\b", "Dolce & Gabbana"), (r"\bnarciso rodríguez\b", "Narciso Rodriguez"),
    (r"\bjesus del pozo\b", "Jesús del Pozo"), (r"\bgiardibi\b", "Giardini"),
    (r"^giorgio armani armani ", "Giorgio Armani "), (r"^parfums de marly marly ", "Parfums de Marly "),
    (r"^(ilmin parfums) ilmin( parfum)? ", r"\1 "), (r"^(dumont paris) dumont ", r"\1 "),
    (r"l'eau d'issey", "L'Eau d'Issey"), (r"nuit d'issey", "Nuit d'Issey"), (r"terre d'hermès", "Terre d'Hermès"),
    (r"\bdama mod", "Mod"),
]
SIGLAS = {"ck": "CK", "dkny": "DKNY", "xs": "XS", "xy": "XY", "edp": "EDP", "edt": "EDT", "vip": "VIP", "ysl": "YSL",
          "cr7": "CR7", "ii": "II", "iii": "III", "iv": "IV", "9am": "9AM", "9pm": "9PM", "212": "212", "nyc": "NYC",
          "ad": "AD", "hq": "HQ", "gq": "GQ", "bdk": "BDK", "mfk": "MFK", "jpg": "JPG", "la": "La", "le": "Le",
          "ch": "CH", "xx": "XX", "mtv": "MTV", "ny": "NY"}
MINUS = {"de", "di", "du", "del", "of", "and", "y", "para", "por", "con"}
DAMA = re.compile(r"\b(femme|women|woman|for her|lady|mujer|dama|girl|her)\b", re.I)
HOMBRE = re.compile(r"\b(homme|men|man|for him|him|hombre|caballero|uomo)\b", re.I)


def bien_escrito(t):
    t = t.replace("`", "'").replace("´", "'")
    for pat, rep in ERRATAS_TITULO:
        t = re.sub(pat, rep, t, flags=re.I)
    out = []
    for i, w in enumerate(t.split()):
        base = w.lower().strip("()")
        letras = re.sub(r"[^A-Za-zÁÉÍÓÚÑáéíóúñ]", "", w)
        if letras and w.replace("'", "").replace("-", "").isalpha() and base not in SIGLAS and base not in MINUS \
                and (w.isupper() or w.islower()) and not (w.isupper() and len(w) <= 3 and w in SIGLAS.values()):
            w = w[0].upper() + w[1:].lower() if not w.startswith("(") else w
        if base in SIGLAS and base not in ("la", "le"):
            w = w.lower().replace(base, SIGLAS[base])
        elif i and base in MINUS:
            w = w.lower()
        elif re.fullmatch(r"\d+(am|pm)", base):
            w = base.upper()
        out.append(w)
    t = " ".join(out)
    t = re.sub(r"'S\b", "'s", t)
    t = re.sub(r"\bpara (Dama|Caballero)\b", lambda m: "para " + m.group(1).lower(), t)
    t = t[:1].upper() + t[1:]
    t = re.sub(r"(?<=\w)-\s", " - ", t)
    return re.sub(r"\s{2,}", " ", t).strip(" -")


FAMILIAS = {"dulce", "cítrico", "citrico", "fresco", "floral", "frutal", "amaderado", "aromático", "aromatico",
            "especiado", "oriental", "fresco/limpio", "limpio", "gourmand"}


def unir(l):
    return l[0] if len(l) == 1 else ", ".join(l[:-1]) + " y " + l[-1]


def descripcion(p, r, genero):
    marca = p["marca"] or ""
    para = {"dama": "para dama", "caballero": "para caballero", "unisex": "unisex"}[genero]
    cab = f"{p['titulo']}: fragancia {para}" + (f" de {marca}" if marca and marca.lower() not in p["titulo"].lower() else "") + "."
    partes = [cab]
    perfil = [n.lower() for c, _, n in ref.AROMAS if r.get(c) == "Sí"]
    if perfil:
        partes.append(f"Perfil {unir(perfil[:4])}.")
    notas = [x.strip() for x in re.sub(r"\s*\(.*?\)", "", r.get("notas_perfil") or "").split(",")]
    notas = [x for x in notas if x and x.lower() not in FAMILIAS]
    if notas:
        partes.append("Notas de " + unir([x.lower() for x in notas[:5]]) + ".")
    frase = {"para_fiesta_noche": "salir de noche", "para_seduccion": "seducir",
             "para_trabajo_negocios": "la oficina", "para_diario": "el día a día"}
    ocas = [v for c, v in frase.items() if r.get(c) == "Sí"]
    if ocas:
        partes.append(f"Ideal para {unir(ocas[:3])}.")
    partes.append("Pídelo por WhatsApp.")
    return " ".join(partes)


def main():
    carpeta = Path(sys.argv[1]).resolve(); escribir = "--escribir" in sys.argv
    filas = {r["producto_id"]: r for r in csv.DictReader(open(carpeta / "data/todos_los_perfumes.csv", encoding="utf-8-sig"))}
    P = json.loads(ref.PRODUCTOS.read_text(encoding="utf-8"))
    cambios, raros = 0, []
    for p in P:
        if (p.get("origen") or {}).get("fuente") != "perfumissimo-colombia":
            continue
        r = filas[p["origen"]["producto_id"]]
        marca = " ".join((p["marca"] or "").split())
        marca = MARCAS.get(marca.lower(), marca)
        titulo = " ".join(p["titulo"].replace("`", "'").split())
        sufijo = ""
        m = re.search(r"\s*\((caja|estuche)\)", titulo, re.I)
        if m:
            sufijo = f" ({m.group(1).capitalize()})"; titulo = (titulo[:m.start()] + titulo[m.end():]).strip()
        genero_titulo = None
        m = re.search(r"\s+(unisex|dama|caballero)$", titulo, re.I)
        if m and not re.search(r"\bpara (dama|caballero)$", titulo, re.I):
            genero_titulo = m.group(1).lower(); titulo = titulo[:m.start()].strip()
        titulo = re.sub(r"\bunisex\b", "", titulo, flags=re.I).strip() if re.search(r"\bunisex\b", titulo, re.I) else titulo
        if re.search(r"unisex", p["titulo"], re.I): genero_titulo = "unisex"
        mb = marca.lower()
        if mb:
            m = re.match(r"^(.*?)\s*-\s*(.+)$", titulo)
            if m:
                cabeza, cola = m.group(1).strip(), m.group(2).strip()
                cola_n = MARCAS.get(cola.lower(), cola)
                if mb in cola_n.lower() or cola_n.lower() == mb:
                    resto = re.sub(re.escape(marca), "", cola_n, flags=re.I).strip()
                    cabeza = re.sub(r"\s+Parfums$", "", cabeza)
                    titulo = cabeza if mb in cabeza.lower() else " ".join(x for x in (marca, resto, cabeza) if x)
                else:
                    titulo = f"{cabeza} {cola}"
            if titulo.lower().endswith(" " + mb) and not re.search(r"\b(de|d')\s*$", titulo[: -len(marca)].lower()):
                titulo = f"{marca} {titulo[: -len(marca)].strip()}"
        titulo = bien_escrito(titulo)
        if p["slug"] in PUNTUAL:
            marca, titulo = PUNTUAL[p["slug"]]
        if marca and marca.lower() in ("dama", "caballero", "unisex"):
            marca = ""; raros.append(p["slug"])
        if marca and marca.lower() not in titulo.lower() and p["slug"] not in PUNTUAL:
            titulo = f"{marca} {titulo}"
        titulo = titulo + sufijo
        # género: en los árabes sale del nombre; en el resto, del catálogo
        grupo = r["categoria_catalogo"]
        genero = {"arabes": "unisex", "caballero": "caballero", "dama": "dama"}[grupo]
        if grupo == "arabes":
            if DAMA.search(titulo) and not HOMBRE.search(titulo): genero = "dama"
            elif HOMBRE.search(titulo) and not DAMA.search(titulo): genero = "caballero"
        if genero_titulo: genero = genero_titulo
        subs = [s for s in p["subcategorias"] if s not in ("dama", "caballero", "unisex", "sets")]
        if re.search(r"estuche|\bset\b|combo|\bkit\b", titulo, re.I): subs.append("sets")
        subs.insert(0, genero)
        # origen por marca
        subs = [s for s in subs if s not in ("internacionales", "arabes")]
        subs.insert(1, "arabes" if marca in set(ref.ARABES) | ARABES_EXTRA else "internacionales")
        nuevo = {**p, "titulo": titulo, "marca": marca or None, "subcategorias": subs}
        nuevo["descripcion"] = descripcion(nuevo, r, genero)
        if nuevo != p:
            cambios += 1
            p.update(nuevo)
    print("productos cambiados:", cambios, "· marca ambigua:", raros)
    if escribir:
        ref.PRODUCTOS.write_text(json.dumps(P, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    else:
        for p in P:
            if (p.get("origen") or {}).get("fuente") == "perfumissimo-colombia":
                print(f"{p['titulo']} | {p['marca']} | {p['subcategorias'][0]},{p['subcategorias'][1]}")


if __name__ == "__main__":
    main()
