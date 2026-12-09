"""Código interno de P1000 para cada producto (ARB-0001, CAL-0001...).

Reglas:
- Se asigna una sola vez y no cambia nunca, aunque cambie el nombre, el precio
  o el catálogo del producto. Así el dueño lo puede anotar y buscar siempre.
- No se reutiliza: el siguiente número es el mayor existente del prefijo + 1.
- El prefijo sale del catálogo principal del producto al momento de crearlo.
"""
import re

PREFIJOS = {
    "perfumeria": "ARB",
    "calzado": "CAL",
    "jugueteria": "JUG",
    "relojeria": "REL",
    "tecnologia": "TEC",
}
PATRON = re.compile(r"^([A-Z]{3})-(\d{4,})$")


def prefijo(categoria):
    return PREFIJOS.get(categoria) or (re.sub(r"[^A-Za-z]", "", categoria or "") + "XXX")[:3].upper()


def asignar_codigos(productos, anteriores=None):
    """Pone `codigo` a quien no lo tenga. `anteriores` = {slug: codigo} para conservar
    códigos de productos que se reimportan. Devuelve cuántos se crearon."""
    anteriores = anteriores or {}
    for p in productos:
        if not p.get("codigo") and anteriores.get(p["slug"]):
            p["codigo"] = anteriores[p["slug"]]
    mayor = {}
    for codigo in [p.get("codigo") for p in productos] + list(anteriores.values()):
        m = PATRON.match(codigo or "")
        if m:
            mayor[m.group(1)] = max(mayor.get(m.group(1), 0), int(m.group(2)))
    creados = 0
    for p in productos:
        if p.get("codigo"):
            continue
        pre = prefijo(p.get("categoria"))
        mayor[pre] = mayor.get(pre, 0) + 1
        p["codigo"] = f"{pre}-{mayor[pre]:04d}"
        creados += 1
    return creados


def repetidos(productos):
    vistos, dobles = set(), []
    for p in productos:
        c = p.get("codigo")
        if c in vistos:
            dobles.append(c)
        vistos.add(c)
    return dobles
