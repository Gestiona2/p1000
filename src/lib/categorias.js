/**
 * Un producto puede estar en varios catálogos.
 * - `categoria`: el catálogo principal; define la dirección de la ficha
 *   (/calzado/mi-producto) y si se pide por par o por unidad.
 * - `categorias`: otros catálogos donde también aparece (opcional).
 * - `subcategorias`: lista de subcategorías (p. ej. ["adulto", "ninos"]).
 */
export function catalogosDe(producto) {
  return [...new Set([producto.categoria, ...(producto.categorias || [])].filter(Boolean))];
}

export function enCatalogo(producto, slug) {
  return catalogosDe(producto).includes(slug);
}

export function subcategoriasDe(producto) {
  const lista = producto.subcategorias ?? producto.subcategoria ?? [];
  return Array.isArray(lista) ? lista : [lista];
}
