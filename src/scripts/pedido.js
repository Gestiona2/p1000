/**
 * El pedido: referencias, pares con su talla y color, entrega y mensaje
 * de WhatsApp.
 *
 * Cada par es independiente: si alguien pide dos pares del mismo producto
 * con tallas distintas, quedan dos líneas de par dentro de la referencia.
 * No hay sumas ni precios: P1000 confirma valor y disponibilidad en el chat.
 */

import { precioCOP } from "../lib/formato.js";

const precioValido = (valor) => {
  const numero = Number(valor);
  return Number.isFinite(numero) && numero > 0 ? Math.round(numero) : null;
};

export const ENTREGAS = {
  coordinar: "Coordinar por WhatsApp",
  domicilio: "Envío a domicilio",
  recoger: "Recoger / entrega personal",
};

const nuevoId = () =>
  `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 7)}`;

const limpiar = (texto) => String(texto || "").trim();

/**
 * ¿Hay que elegir talla o color para este producto? Solo si tiene tallas
 * cargadas, más de un color, o es calzado (siempre lleva talla).
 * Perfumes, relojes, etc. sin variantes se agregan directo.
 */
export function necesitaOpciones(producto) {
  const tallas = Array.isArray(producto?.tallas) ? producto.tallas.filter(Boolean) : [];
  const colores = Array.isArray(producto?.colores) ? producto.colores.filter(Boolean) : [];
  return (producto?.categoria || "calzado") === "calzado" || tallas.length > 0 || colores.length > 1;
}

/** Texto de un par/unidad con solo los datos que existen. */
export function detallePar(linea, par) {
  const esPar = linea.categoria === "calzado";
  const partes = [];
  if (par.talla) partes.push(`${esPar ? "talla" : "opción"} ${par.talla}`);
  if (par.color && (esPar || (linea.colores || []).length > 1)) partes.push(`color ${par.color}`);
  return partes.join(" · ");
}

const copiarPar = (par) => ({
  id: par.id || nuevoId(),
  talla: limpiar(par.talla),
  color: limpiar(par.color),
});

const copiarLinea = (linea) => ({
  slug: linea.slug,
  categoria: linea.categoria || "calzado",
  ref: linea.ref || "",
  precio: precioValido(linea.precio),
  titulo: linea.titulo,
  imagen: linea.imagen || "",
  colorReferencia: linea.colorReferencia || "",
  colores: Array.isArray(linea.colores) ? [...linea.colores] : [],
  tallas: Array.isArray(linea.tallas) ? [...linea.tallas] : [],
  pares: linea.pares.map(copiarPar),
});

export function crearPedido({ alCambiar = () => {} } = {}) {
  let lineas = [];

  const avisar = () => alCambiar(api);

  const api = {
    lineas: () => lineas.map(copiarLinea),

    unidades: () => lineas.reduce((suma, l) => suma + l.pares.length, 0),

    /** Suma lo que tiene precio y cuenta lo que hay que cotizar. */
    totales: () =>
      lineas.reduce(
        (t, l) => {
          if (l.precio) t.estimado += l.precio * l.pares.length;
          else t.porCotizar += l.pares.length;
          return t;
        },
        { estimado: 0, porCotizar: 0 }
      ),

    agregar(producto, par = {}) {
      const talla = limpiar(par.talla);
      const color = limpiar(par.color) || limpiar(producto.color);
      let linea = lineas.find((l) => l.slug === producto.slug);
      if (!linea) {
        linea = {
          slug: producto.slug,
          categoria: producto.categoria || "calzado",
          ref: limpiar(producto.ref),
          precio: precioValido(producto.precio),
          titulo: producto.titulo,
          imagen: producto.imagen || "",
          colorReferencia: producto.color || "",
          colores: Array.isArray(producto.colores) && producto.colores.length
            ? [...producto.colores]
            : [producto.color].filter(Boolean),
          tallas: Array.isArray(producto.tallas) ? [...producto.tallas] : [],
          pares: [],
        };
        lineas.push(linea);
      }
      linea.pares.push({
        id: nuevoId(),
        talla,
        color,
      });
      avisar();
      return api;
    },

    quitarPar(slug, id) {
      const linea = lineas.find((l) => l.slug === slug);
      if (!linea) return api;
      linea.pares = linea.pares.filter((par) => par.id !== id);
      if (linea.pares.length === 0) lineas = lineas.filter((l) => l.slug !== slug);
      avisar();
      return api;
    },

    quitar(slug) {
      lineas = lineas.filter((l) => l.slug !== slug);
      avisar();
      return api;
    },

    vaciar() {
      lineas = [];
      avisar();
      return api;
    },

    faltantes() {
      const pendientes = [];
      for (const linea of lineas) {
        linea.pares.forEach((par, indice) => {
          const pideTalla = linea.categoria === "calzado" || (linea.tallas || []).length > 0;
          const pideColor = linea.categoria === "calzado" || (linea.colores || []).length > 1;
          if ((pideTalla && !par.talla) || (pideColor && !par.color)) {
            pendientes.push({
              slug: linea.slug,
  categoria: linea.categoria || "calzado",
  ref: linea.ref || "",
  precio: precioValido(linea.precio),
              titulo: linea.titulo,
              numero: indice + 1,
              faltaTalla: pideTalla && !par.talla,
              faltaColor: pideColor && !par.color,
            });
          }
        });
      }
      return pendientes;
    },

    exportar: () => lineas.map(copiarLinea),

    importar(guardadas) {
      if (!Array.isArray(guardadas)) return api;
      lineas = guardadas
        .filter((l) => l && l.slug && l.titulo)
        .map((l) => {
          const pares = Array.isArray(l.pares)
            ? l.pares.filter((par) => par && typeof par === "object").map(copiarPar)
            : [];
          const colorReferencia = l.colorReferencia || l.color || "";
          const colores = Array.isArray(l.colores) && l.colores.length
            ? [...l.colores]
            : [...new Set([colorReferencia, ...pares.map((par) => par.color)].filter(Boolean))];
          const tallas = Array.isArray(l.tallas)
            ? [...l.tallas]
            : [...new Set(pares.map((par) => par.talla).filter(Boolean))];
          return pares.length
            ? {
                slug: l.slug,
                categoria: l.categoria || "calzado",
                ref: limpiar(l.ref),
                precio: precioValido(l.precio),
                titulo: l.titulo,
                imagen: l.imagen || "",
                colorReferencia,
                colores,
                tallas,
                pares,
              }
            : null;
        })
        .filter(Boolean);
      avisar();
      return api;
    },
  };

  return api;
}

export function armarMensaje(pedido, datos) {
  const lineas = pedido.lineas();
  if (lineas.length === 0) throw new Error("El pedido está vacío");

  const pendientes = pedido.faltantes();
  if (pendientes.length > 0) {
    throw new Error(
      `Falta talla o color en ${pendientes[0].titulo}, par ${pendientes[0].numero}`
    );
  }

  const partes = ["*Nuevo pedido — P1000*", ""];

  for (const linea of lineas) {
    partes.push(`• ${linea.titulo}${linea.ref ? ` (Ref: ${linea.ref})` : ""}`);
    partes.push(
      linea.precio
        ? `   Precio web: ${precioCOP(linea.precio)} c/u`
        : "   Precio: por cotizar"
    );
    const detalles = linea.pares.map((par) => detallePar(linea, par));
    if (detalles.every((d) => !d)) {
      partes.push(`   Cantidad: ${linea.pares.length}`);
    } else {
      detalles.forEach((detalle, indice) => {
        partes.push(
          `   ${linea.categoria === "calzado" ? "Par" : "Unidad"} ${indice + 1}${detalle ? `: ${detalle}` : ""}`
        );
      });
    }
  }

  const { estimado, porCotizar } = pedido.totales();
  partes.push("");
  if (estimado > 0) {
    partes.push(`*Total estimado:* ${precioCOP(estimado)}${porCotizar ? ` + ${porCotizar} por cotizar` : ""}`);
  } else {
    partes.push("*Total:* por cotizar");
  }
  partes.push("");
  partes.push("*Datos de contacto*");
  partes.push(`Nombre: ${datos.nombre}`);
  partes.push(`Teléfono: ${datos.telefono}`);
  if (datos.ciudad) partes.push(`Ciudad: ${datos.ciudad}`);
  if (datos.entrega) {
    partes.push(`Entrega: ${ENTREGAS[datos.entrega] || datos.entrega}`);
  }
  if (datos.direccion) partes.push(`Dirección de envío: ${datos.direccion}`);
  if (datos.nota) partes.push(`Nota: ${datos.nota}`);
  partes.push("");
  partes.push(
    "Quedo pendiente de la confirmación de precio, disponibilidad y entrega. ¡Gracias!"
  );

  return partes.join("\n");
}
