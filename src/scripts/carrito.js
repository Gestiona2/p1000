/**
 * Panel del pedido. La lógica vive en pedido.js; aquí está la interfaz.
 *
 * Cada par se agrega con su talla y su color. Si se piden varios pares de la
 * misma referencia, se agregan uno por uno y el mensaje los enumera.
 */
import { crearPedido, armarMensaje, necesitaOpciones, detallePar } from "./pedido.js";
import { enlaceWhatsApp, precioCOP } from "../lib/formato.js";

const CLAVE = "p1000-pedido-v2";

const guardar = (lineas) => {
  try {
    localStorage.setItem(CLAVE, JSON.stringify(lineas));
  } catch {
    /* ventana privada: el pedido sigue vivo durante la visita */
  }
};

const recuperar = () => {
  try {
    return JSON.parse(localStorage.getItem(CLAVE) || "[]");
  } catch {
    return [];
  }
};

const escapar = (texto) =>
  String(texto).replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])
  );

export function montarCarrito() {
  const panel = document.getElementById("carrito");
  const cuerpo = document.getElementById("carritoCuerpo");
  if (!panel || !cuerpo) return;

  const base = (document.documentElement.dataset.base || "/").replace(/\/?$/, "/");
  const whatsapp = panel.dataset.whatsapp || "";
  const beneficios = panel.dataset.beneficios || "";
  const fondo = document.getElementById("carritoFondo");
  const globo = document.querySelector(".carrito-globo");

  const modal = document.getElementById("parModal");
  const modalFondo = document.getElementById("parFondo");
  const formPar = document.getElementById("parForm");
  const tituloPar = document.getElementById("parTitulo");
  const refPar = document.getElementById("parRef");
  const tallaPar = document.getElementById("parTalla");
  const colorPar = document.getElementById("parColor");

  let productoModal = null;

  let modalPideTalla = true;
  // En celular el pedido se ve en dos pestañas: productos y datos.
  let pestana = "productos";
  let focoModal = null;
  let overflowPrevio = "";

  const pedido = crearPedido({
    alCambiar: (p) => {
      guardar(p.exportar());
      pintarContadores(p);
      if (!panel.hidden) pintarPanel(p);
    },
  });

  function pintarContadores(p) {
    const unidades = p.unidades();
    if (globo) {
      globo.textContent = unidades;
      globo.hidden = unidades === 0;
    }
  }

  function leerFormulario() {
    const formulario = cuerpo.querySelector("#formPedido");
    if (!formulario) return {};
    return Object.fromEntries(new FormData(formulario));
  }

  function pintarPanel(p) {
    const lineas = p.lineas();
    const previos = leerFormulario();

    if (lineas.length === 0) {
      pestana = "productos";
      cuerpo.innerHTML = `
        <div class="carrito-vacio">
          <svg width="54" height="54" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true">
            <path d="M3 4h2l2.4 11.2a2 2 0 0 0 2 1.6h7.7a2 2 0 0 0 2-1.6L21 7H6"/>
            <circle cx="10" cy="20" r="1.4"/><circle cx="18" cy="20" r="1.4"/>
          </svg>
          <p>Tu pedido está vacío.</p>
          <a class="btn btn-azul" href="${base}calzado">Ver el catálogo</a>
        </div>`;
      return;
    }

    const unidades = p.unidades();
    const resumen = `${unidades} ${unidades === 1 ? "artículo" : "artículos"}`;
    const totales = p.totales();
    cuerpo.innerHTML = `
      <div class="carrito-pestanas" role="tablist" aria-label="Pasos del pedido">
        <button type="button" role="tab" data-pestana="productos" aria-selected="${pestana === "productos"}">
          <b>1</b> Productos <span class="carrito-pestana-num">${unidades}</span>
        </button>
        <button type="button" role="tab" data-pestana="datos" aria-selected="${pestana === "datos"}">
          <b>2</b> Tus datos
        </button>
      </div>
      <div class="carrito-columnas" data-activa="${pestana}">
      <section class="carrito-col carrito-col-productos" aria-label="Productos del pedido">
      <h3 class="carrito-col-titulo">Productos <span>${resumen}</span></h3>
      <div class="carrito-lista">
        ${lineas
          .map(
            (linea) => `
          <article class="carrito-linea" data-linea="${linea.slug}">
            <img src="${base}${linea.imagen.replace(/^\/+/, "")}" alt="" width="64" height="64" loading="lazy">
            <div class="carrito-linea-datos">
              <a href="${base}${linea.categoria}/${linea.slug}">${escapar(linea.titulo)}</a>
              ${linea.colorReferencia ? `<span class="carrito-linea-color">${escapar(linea.colorReferencia)}</span>` : ""}
              <ul class="carrito-pares">
                ${linea.pares
                  .map(
                    (par, indice) => `
                  <li>
                    <span>
                      <b>${linea.categoria === "calzado" ? "Par" : "Unidad"} ${indice + 1}</b>
                      ${linea.categoria === "calzado"
                        ? `· Talla ${escapar(par.talla || "por confirmar")} · ${escapar(par.color || "color por confirmar")}`
                        : detallePar(linea, par) ? `· ${escapar(detallePar(linea, par))}` : ""}
                    </span>
                    <button type="button" data-quitar-par="${linea.slug}" data-id="${par.id}"
                            aria-label="Quitar ${linea.categoria === "calzado" ? "el par" : "la unidad"} ${indice + 1} de ${escapar(linea.titulo)}">×</button>
                  </li>`
                  )
                  .join("")}
              </ul>
              <button type="button" class="carrito-otro-par" data-otro-par="${linea.slug}">
                + Agregar ${linea.categoria === "calzado" ? "otro par" : "otra unidad"}
              </button>
              ${linea.precio
                ? `<span class="carrito-linea-unitario">${precioCOP(linea.precio)} c/u${linea.pares.length > 1 ? ` · ${precioCOP(linea.precio * linea.pares.length)}` : ""}</span>`
                : `<span class="carrito-linea-unitario carrito-cotizar">Precio por cotizar</span>`}
            </div>
            <button type="button" class="carrito-quitar" data-quitar="${linea.slug}"
                    aria-label="Quitar toda la referencia ${escapar(linea.titulo)}">×</button>
          </article>`
          )
          .join("")}
      </div>
      <button type="button" class="btn btn-azul carrito-seguir" data-pestana="datos">
        Continuar con mis datos →
      </button>
      </section>

      <form class="carrito-col carrito-datos" id="formPedido" novalidate>
        <button type="button" class="carrito-volver" data-pestana="productos">← Ver mis productos (${resumen})</button>
        <h3>Datos de contacto</h3>
        <label>Nombre y apellido
          <input name="nombre" required autocomplete="name" placeholder="Ana Gómez" value="${escapar(previos.nombre || "")}">
        </label>
        <label>Teléfono / WhatsApp
          <input name="telefono" required inputmode="tel" autocomplete="tel" placeholder="300 123 4567" value="${escapar(previos.telefono || "")}">
        </label>
        <label>Ciudad
          <input name="ciudad" required autocomplete="address-level2" placeholder="Bogotá" value="${escapar(previos.ciudad || "")}">
        </label>
        <label>Dirección de envío
          <input name="direccion" required autocomplete="street-address" placeholder="Cra 10 #20-30, barrio, apto" value="${escapar(previos.direccion || "")}">
        </label>
        <label>Nota <span class="opcional">(opcional)</span>
          <textarea name="nota" rows="2" placeholder="Horario, referencia del lugar, etc.">${escapar(previos.nota || "")}</textarea>
        </label>

        <div class="carrito-total">
          <div class="carrito-total-linea">
            <span>Pedido</span>
            <strong>${resumen}</strong>
          </div>
          <div class="carrito-total-linea carrito-total-valor">
            <span>Total estimado</span>
            <strong>${totales.estimado ? precioCOP(totales.estimado) : "Por cotizar"}</strong>
          </div>
          ${totales.estimado && totales.porCotizar
            ? `<p class="carrito-nota">Más ${totales.porCotizar} ${totales.porCotizar === 1 ? "artículo" : "artículos"} sin precio en la web: te lo cotizamos por WhatsApp.</p>`
            : ""}
          ${beneficios ? `<a class="carrito-gancho" href="${beneficios}" target="_blank" rel="noopener">
            <span class="carrito-gancho-icono" aria-hidden="true"><svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="8" width="18" height="4" rx="1"/><path d="M12 8v13M19 12v7a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2v-7M7.5 8a2.5 2.5 0 0 1 0-5C10 3 12 8 12 8s2-5 4.5-5a2.5 2.5 0 0 1 0 5"/></svg></span>
            <span><strong>Juega y gana grandes beneficios</strong>
            <small>Regístrate en Beneficios P1000 y descubre tu premio.</small></span>
            <span class="carrito-gancho-flecha" aria-hidden="true">→</span>
          </a>` : ""}
          <button type="submit" class="btn btn-turquesa carrito-enviar">
            Enviar pedido por WhatsApp
          </button>
          <p class="carrito-nota">
            Se abre WhatsApp con tu pedido escrito. P1000 confirma precio,
            disponibilidad y entrega antes de cerrar la compra.
          </p>
        </div>
      </form>
      </div>`;

    cuerpo.querySelector("#formPedido").addEventListener("submit", enviarPedido);
    cuerpo.querySelector("#formPedido").addEventListener("input", (evento) => {
      evento.target.classList.remove("campo-falta");
    });
  }

  function enviarPedido(evento) {
    evento.preventDefault();
    const formulario = evento.target;
    const datos = Object.fromEntries(new FormData(formulario));

    const pendientes = pedido.faltantes();
    if (pendientes.length > 0) {
      const falta = pendientes[0];
      cambiarPestana("productos");
      avisar(
        `Falta ${falta.faltaTalla ? "la talla" : "el color"} del par ${falta.numero} de ${falta.titulo}. Quítalo y agrégalo de nuevo.`
      );
      return;
    }

    const faltantes = ["nombre", "telefono", "ciudad", "direccion"].filter(
      (campo) => !String(datos[campo] || "").trim()
    );
    if (faltantes.length > 0) {
      const campo = formulario.elements[faltantes[0]];
      campo.focus();
      campo.classList.add("campo-falta");
      avisar(
        "Falta " +
          { nombre: "tu nombre", telefono: "tu teléfono", ciudad: "la ciudad", direccion: "la dirección de envío" }[faltantes[0]]
      );
      return;
    }

    const mensaje = armarMensaje(pedido, datos);
    window.open(enlaceWhatsApp(whatsapp, mensaje), "_blank", "noopener");
    avisar("Pedido enviado. Revisa WhatsApp.");
  }

  function cambiarPestana(nueva) {
    pestana = nueva;
    const columnas = cuerpo.querySelector(".carrito-columnas");
    if (!columnas) return;
    columnas.dataset.activa = nueva;
    cuerpo.querySelectorAll("[role=tab]").forEach((tab) => {
      tab.setAttribute("aria-selected", String(tab.dataset.pestana === nueva));
    });
    cuerpo.scrollTop = 0;
    columnas.querySelectorAll(".carrito-col").forEach((col) => { col.scrollTop = 0; });
  }

  cuerpo.addEventListener("click", (evento) => {
    const boton = evento.target.closest("[data-pestana]");
    if (!boton) return;
    cambiarPestana(boton.dataset.pestana);
    if (boton.dataset.pestana === "datos") {
      cuerpo.querySelector("#formPedido [name=nombre]")?.focus({ preventScroll: true });
    }
  });

  function opcionesColor(producto) {
    const lista = Array.isArray(producto?.colores)
      ? producto.colores
      : [producto?.color].filter(Boolean);
    return [...new Set(lista.filter(Boolean))];
  }

  function opcionesTalla(producto) {
    const lista = Array.isArray(producto?.tallas) ? producto.tallas : [];
    return [...new Set(lista.map((talla) => String(talla).trim()).filter(Boolean))];
  }

  function abrirModal(producto) {
    if (!necesitaOpciones(producto)) {
      pedido.agregar(producto, {});
      avisar(`Agregado al pedido: ${producto.titulo}`);
      return;
    }
    if (!modal || !modalFondo || !formPar) return;
    productoModal = producto;
    focoModal = document.activeElement;
    overflowPrevio = document.body.style.overflow;

    const colores = opcionesColor(producto);
    const tallas = opcionesTalla(producto);
    const esPar = (producto.categoria || "calzado") === "calzado";
    modalPideTalla = esPar || tallas.length > 0;
    tallaPar.closest("label").hidden = !modalPideTalla;
    colorPar.closest("label").firstChild.textContent = esPar ? "Color de este par" : "Color de esta unidad";
    tituloPar.textContent = producto.titulo || "Agregar al pedido";
    const indicaciones = [];
    if (modalPideTalla && !tallas.length) indicaciones.push("La talla se confirma por WhatsApp.");
    if (colores.length > 1) indicaciones.push("Elige uno de los colores disponibles.");
    refPar.textContent = indicaciones.join(" ") || "Elige la talla para este par.";
    tallaPar.innerHTML = tallas.length
      ? tallas.map((talla) => `<option value="${escapar(talla)}">${escapar(talla)}</option>`).join("")
      : '<option value="Por confirmar">Por confirmar</option>';
    tallaPar.value = modalPideTalla ? tallas[0] || "Por confirmar" : "";
    colorPar.innerHTML = colores.length
      ? colores.map((color) => `<option value="${escapar(color)}">${escapar(color)}</option>`).join("")
      : '<option value="">Por confirmar</option>';
    colorPar.value = colores.includes(producto.color) ? producto.color : colores[0] || "";

    modalFondo.hidden = false;
    modal.hidden = false;
    document.body.style.overflow = "hidden";
    requestAnimationFrame(() => (modalPideTalla ? tallaPar : colorPar).focus());
  }

  function cerrarModal() {
    if (!modal || !modalFondo) return;
    modal.hidden = true;
    modalFondo.hidden = true;
    productoModal = null;
    document.body.style.overflow = overflowPrevio;
    focoModal?.focus?.();
  }

  function agregarParDesdeModal(evento) {
    evento.preventDefault();
    if (!productoModal) return;

    const talla = modalPideTalla ? tallaPar.value.trim() : "";
    const color = colorPar.value.trim();
    if (modalPideTalla && !talla) {
      tallaPar.focus();
      tallaPar.classList.add("campo-falta");
      avisar("Elige la talla de este par");
      return;
    }
    if (!color) {
      colorPar.focus();
      colorPar.classList.add("campo-falta");
      avisar("Elige el color de este par");
      return;
    }

    pedido.agregar(productoModal, { talla, color });
    avisar(!modalPideTalla ? `Agregado: ${productoModal.titulo}, ${color.toLowerCase()}`
      : talla === "Por confirmar" ? "Par agregado; talla por confirmar" : `Par talla ${talla} agregado`);
    cerrarModal();
  }

  let ultimoFoco = null;

  const abrir = () => {
    ultimoFoco = document.activeElement;
    panel.hidden = false;
    fondo.hidden = false;
    requestAnimationFrame(() => panel.classList.add("abierto"));
    panel.setAttribute("aria-hidden", "false");
    document.body.style.overflow = "hidden";
    pintarPanel(pedido);
    panel.querySelector("#cerrarCarrito")?.focus();
  };

  const cerrar = () => {
    panel.classList.remove("abierto");
    panel.setAttribute("aria-hidden", "true");
    fondo.hidden = true;
    document.body.style.overflow = "";
    setTimeout(() => (panel.hidden = true), 280);
    ultimoFoco?.focus();
  };

  document.getElementById("abrirCarrito")?.addEventListener("click", abrir);
  document.getElementById("cerrarCarrito")?.addEventListener("click", cerrar);
  fondo?.addEventListener("click", cerrar);
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    if (modal && !modal.hidden) {
      cerrarModal();
      return;
    }
    if (!panel.hidden) cerrar();
  });

  // Modal para agregar un par desde la tarjeta o la ventana de promoción.
  modalFondo?.addEventListener("click", cerrarModal);
  document.getElementById("cerrarPar")?.addEventListener("click", cerrarModal);
  document.getElementById("cancelarPar")?.addEventListener("click", cerrarModal);
  formPar?.addEventListener("submit", agregarParDesdeModal);
  [tallaPar, colorPar].forEach((campo) => {
    campo?.addEventListener("input", () => campo.classList.remove("campo-falta"));
    campo?.addEventListener("change", () => campo.classList.remove("campo-falta"));
  });
  document.getElementById("formParDetalle")?.querySelectorAll("input, select").forEach((campo) => {
    campo.addEventListener("input", () => campo.classList.remove("campo-falta"));
    campo.addEventListener("change", () => campo.classList.remove("campo-falta"));
  });

  // Agregar desde tarjetas, ficha de producto y promoción.
  document.addEventListener("click", (evento) => {
    const agregar = evento.target.closest("[data-agregar]");
    if (agregar) {
      let colores = [];
      let tallas = [];
      try {
        colores = JSON.parse(agregar.dataset.colores || "[]");
        tallas = JSON.parse(agregar.dataset.tallas || "[]");
      } catch {
        colores = [];
        tallas = [];
      }
      const producto = {
        slug: agregar.dataset.agregar,
        categoria: agregar.dataset.categoria || "calzado",
        ref: agregar.dataset.ref || "",
        precio: agregar.dataset.precio || null,
        titulo: agregar.dataset.titulo,
        color: agregar.dataset.color || "",
        colores: Array.isArray(colores) ? colores : [],
        tallas: Array.isArray(tallas) ? tallas : [],
        imagen: agregar.dataset.imagen || "",
      };

      const idFormulario = agregar.dataset.formPar;
      if (idFormulario) {
        const formulario = document.getElementById(idFormulario);
        const talla = formulario?.querySelector("[name=talla]");
        const color = formulario?.querySelector("[name=color]");
        if (!formulario || !color) return;

        if (talla && !talla.value.trim()) {
          talla.focus();
          talla.classList.add("campo-falta");
          avisar("Elige la talla de este par");
          return;
        }
        if (!color.value.trim()) {
          color.focus();
          color.classList.add("campo-falta");
          avisar("Elige el color de este par");
          return;
        }

        pedido.agregar(producto, { talla: talla ? talla.value : "", color: color.value });
        if (talla) {
          avisar(`Par talla ${talla.value.trim()} agregado`);
          talla.value = talla.options[0]?.value || "";
          talla.focus();
        } else {
          avisar(`Agregado: ${producto.titulo}, ${color.value.toLowerCase()}`);
        }
        return;
      }

      abrirModal(producto);
      return;
    }

    const otro = evento.target.closest("[data-otro-par]");
    if (otro) {
      const linea = pedido.lineas().find((l) => l.slug === otro.dataset.otroPar);
      if (!linea) return;
      abrirModal({
        slug: linea.slug,
        categoria: linea.categoria,
        ref: linea.ref,
        precio: linea.precio,
        titulo: linea.titulo,
        color: linea.colorReferencia,
        colores: linea.colores?.length ? linea.colores : [linea.colorReferencia].filter(Boolean),
        tallas: linea.tallas?.length ? linea.tallas : [],
        imagen: linea.imagen,
      });
      return;
    }

    const quitarPar = evento.target.closest("[data-quitar-par]");
    if (quitarPar) {
      pedido.quitarPar(quitarPar.dataset.quitarPar, quitarPar.dataset.id);
      return;
    }

    const quitar = evento.target.closest("[data-quitar]");
    if (quitar) {
      pedido.quitar(quitar.dataset.quitar);
    }
  });

  let temporizador = null;
  function avisar(texto) {
    let aviso = document.getElementById("avisoPedido");
    if (!aviso) {
      aviso = document.createElement("div");
      aviso.id = "avisoPedido";
      aviso.className = "aviso-pedido";
      aviso.setAttribute("role", "status");
      document.body.appendChild(aviso);
    }
    aviso.textContent = texto;
    aviso.classList.add("visible");
    clearTimeout(temporizador);
    temporizador = setTimeout(() => aviso.classList.remove("visible"), 3000);
  }

  pedido.importar(recuperar());
  pintarContadores(pedido);
}
