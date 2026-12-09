"""Importa el catálogo de PERFUMISSIMO COLOMBIA (proveedor) como los perfumes del sitio y
OCULTA los de Distrito Perfume sin borrarlos (por si se vuelven a usar).

Precio de venta = costo mayorista + MARGEN (25.000, regla del dueño 2026-12-09), redondeado
a un valor terminado en 900. El costo queda solo en `origen.costo_proveedor` (no se muestra).

Uso:  python3 -I tools/importar_perfumes_perfumissimo.py <carpeta perfumes_catalogo>
Ocultos: los de Distrito van a `ocultos/perfumeria-distritoperfume.json` y sus fotos a
`ocultos/img-distritoperfume/` (fuera de src/pages y de public: no se publican).
Para volver a usarlos: devolver el JSON a productos.json y las fotos a public/img/productos/perfumeria/.
"""
import csv, json, re, shutil, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import importar_perfumes_referencia as ref  # noqa: E402
from codigos import asignar_codigos  # noqa: E402

RAIZ = ref.RAIZ
FUENTE = "perfumissimo-colombia"
OCULTOS = RAIZ / "ocultos"
GRUPO = {"arabes": "ARA", "caballero": "CAB", "dama": "DAM"}


def titulo(r):
    nombre = r["nombre"].replace("\n", " ").strip()
    nombre = re.sub(r"\s{2,}", " ", nombre)
    marca = (r.get("marca_detectada") or "").strip()
    if marca.isupper() and len(marca) > 3:
        marca = marca.title()
    if " - " in nombre:
        modelo, casa = nombre.rsplit(" - ", 1)
        casa = casa.strip()
        base = f"{casa} {modelo.strip()}" if casa.lower() not in modelo.lower() else modelo.strip()
    else:
        base = nombre
    return ref.limpiar_nombre(base), marca


def main():
    carpeta = Path(sys.argv[1]).resolve()
    filas = list(csv.DictReader(open(carpeta / "data/todos_los_perfumes.csv", encoding="utf-8-sig")))
    productos = json.loads(ref.PRODUCTOS.read_text(encoding="utf-8"))

    # 1) Ocultar (no borrar) los de Distrito Perfume.
    distrito = [p for p in productos if (p.get("origen") or {}).get("fuente") == ref.FUENTE]
    if distrito:
        OCULTOS.mkdir(exist_ok=True)
        (OCULTOS / "img-distritoperfume").mkdir(exist_ok=True)
        archivo = OCULTOS / "perfumeria-distritoperfume.json"
        previos = json.loads(archivo.read_text(encoding="utf-8")) if archivo.exists() else []
        archivo.write_text(json.dumps(previos + distrito, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for p in distrito:
            f = RAIZ / "public" / p["imagenes"][0].lstrip("/")
            if f.is_file():
                shutil.move(str(f), OCULTOS / "img-distritoperfume" / f.name)
    productos = [p for p in productos if (p.get("origen") or {}).get("fuente") not in (ref.FUENTE, FUENTE)]
    anteriores = {p["slug"]: p["codigo"] for p in productos if p.get("codigo")}
    # Los códigos de los ocultos no se reutilizan (el código es único y permanente).
    oc = OCULTOS / "perfumeria-distritoperfume.json"
    if oc.exists():
        for p in json.loads(oc.read_text(encoding="utf-8")):
            if p.get("codigo"):
                anteriores["__oculto__" + p["slug"]] = p["codigo"]
    usados = {p["slug"] for p in productos}

    ref.CARPETA_IMG.mkdir(parents=True, exist_ok=True)
    vistos, nuevos, excluidos = set(), [], []
    for r in filas:
        if ref.EXCLUIR.search(r["nombre"]):
            excluidos.append(r["nombre"].strip() + " (réplica/otro)"); continue
        nombre, marca = titulo(r)
        grupo = r["categoria_catalogo"]
        genero = {"arabes": "unisex", "caballero": "caballero", "dama": "dama"}[grupo]
        clave = ref.slugify(nombre)
        if clave in vistos and clave + "|" + genero not in vistos:
            nombre += f" para {genero}"   # mismo nombre en otro grupo (dama/caballero): es otro producto
            clave = ref.slugify(nombre)
        if clave in vistos:
            excluidos.append(r["nombre"].strip() + " (repetido)"); continue
        img = carpeta / r.get("imagen_local", "")
        if r.get("imagen_estado") != "downloaded" or not img.is_file():
            excluidos.append(r["nombre"].strip() + " (sin foto)"); continue
        vistos.add(clave); vistos.add(clave + "|" + genero)
        slug, n = clave, 2
        while slug in usados:
            slug, n = f"{clave}-{n}", n + 1
        usados.add(slug)

        linea = "arabes" if grupo == "arabes" else "internacionales"
        ml = re.search(r"(\d{2,3})\s*ml", r["nombre"] + " " + (r.get("descripcion") or ""), re.I)
        contenido = ml.group(1) if ml else None
        subs = [s for s in (genero, linea, ref.tipo(nombre)) if s]
        subs += [s for c, s, _ in ref.AROMAS if r.get(c) == "Sí"]
        subs += [s for c, s, _ in ref.OCASIONES if r.get(c) == "Sí"]
        ref.convertir(img, ref.CARPETA_IMG / f"{slug}.webp")
        try:
            costo = int(float(r["precio_cop"] or 0))
        except ValueError:
            costo = 0
        num = re.match(r"(\d+)_", Path(r["imagen_local"]).name)
        nuevos.append({
            "slug": slug, "titulo": nombre,
            "codigo_proveedor": f"PF-{GRUPO[grupo]}-{num.group(1)}" if num else None,
            "precio": ref.precio_provisional({"precio_cop": costo}) if costo > 0 else None,
            "precio_antes": None, "descuento": None,
            "categoria": "perfumeria", "categorias": [], "subcategorias": subs,
            "marca": marca or None, "color": None, "modelo": None, "material": None,
            "contenido_ml": contenido, "tallas": [], "stock": True, "destacado": False,
            "promo_flash": False, "promo_flash_vence": None, "promo_flash_donde": None,
            "imagenes": [f"/img/productos/perfumeria/{slug}.webp"],
            "descripcion": ref.describir({**r, "genero_inferido": genero}, nombre, genero, contenido),
            "origen": {
                "fuente": FUENTE, "producto_id": r["producto_id"],
                "costo_proveedor": costo or None,
                "precio": "costo del proveedor + 25.000, redondeado a …900",
                "imagen": "foto del proveedor (Perfumissimo)",
                "descripcion": "redactada desde la clasificación",
            },
        })
    asignar_codigos(productos + nuevos, anteriores)
    ref.PRODUCTOS.write_text(json.dumps(productos + nuevos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Ocultos (Distrito): {len(distrito)} · Importados: {len(nuevos)} · Excluidos: {len(excluidos)} · Sin precio: {sum(p['precio'] is None for p in nuevos)}")
    for e in excluidos:
        print("  -", e)


if __name__ == "__main__":
    main()
