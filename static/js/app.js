let inventarioData = [];
let movimientosData = [];
let sugerenciasGlobal = [];
let ordenesCompra = [];
let ordenesOrdenActual = "id";
let direccionOrden = "desc";
let paginaActual = 1;
let ordenSeleccionadaId = null;

const ordenesPorPagina = 5;

console.log("🚀 app.js cargado");

// =========================
// 📂 importar BOM
// =========================
document.getElementById("formImportarBOM")
    .addEventListener("submit", async function (e) {

        e.preventDefault();

        const archivo =
            document.getElementById("archivoBOM").files[0];

        const nombre =
            document.getElementById("nombreProyecto").value;

        const version =
            document.getElementById("versionProyecto").value;

        const formData = new FormData();

        formData.append("archivo", archivo);
        formData.append("nombre", nombre);
        formData.append("version", version);

        const res = await fetch("/api/importar_bom", {
            method: "POST",
            body: formData
        });

        const data = await res.json();

        document.getElementById(
            "resultadoImportacion"
        ).innerText = data.mensaje || data.error;

        console.log(data);

        // 🔄 refrescar proyectos
        cargarProyectos();
    });

// ==============================================================================
// 🧹 sincronizar inventario
//
//  Agregar componentes faltantes detectados en producción del BOM inicial
// ==============================================================================    
document.getElementById("btnSyncInventario")
    .addEventListener("click", async function () {

        const res = await fetch(
            "/api/sincronizar_inventario",
            {
                method: "POST"
            }
        );

        const data = await res.json();

        console.log(data);

        document.getElementById(
            "resultadoSync"
        ).innerText =
            `Agregados ${data.cantidad} componentes`;

        // 🔄 refrescar inventario
        await cargarInventario();
    });

// ==============================================================================
// 🧹 comparar BOMs
//
//  Mostrar diferencias entre dos versiones de BOM para un mismo proyecto
// ==============================================================================    
document.getElementById("formCompararBOM")
    .addEventListener("submit", async function (e) {

        e.preventDefault();

        const proyecto_a =
            document.getElementById("bomA").value;

        const proyecto_b =
            document.getElementById("bomB").value;

        const res = await fetch(
            "/api/comparar_bom",
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    proyecto_a,
                    proyecto_b
                })
            }
        );

        const data = await res.json();

        mostrarComparacionBOM(data);
    });

function mostrarComparacionBOM(data) {

    let html = "";

    html += "<h3>➕ Agregados</h3>";

    data.agregados.forEach(item => {

        html += `
            <p>
                ${item.componente}
                (${item.cantidad})
            </p>
        `;
    });

    html += "<h3>➖ Eliminados</h3>";

    data.eliminados.forEach(item => {

        html += `
            <p>
                ${item.componente}
                (${item.cantidad})
            </p>
        `;
    });

    html += "<h3>🔄 Cambios</h3>";

    data.cambios.forEach(item => {

        html += `
            <p>
                ${item.componente}
                ${item.tipo}: 
                ${item.antes}
                →
                ${item.despues}
            </p>
        `;
    });

    document.getElementById(
        "resultadoComparacion"
    ).innerHTML = html;
}

// =========================
// 📦 CARGAR INVENTARIO
// =========================
async function cargarInventario() {
    const response = await fetch('/api/inventario');
    const data = await response.json();

    inventarioData = data.inventario; // 🔥 guardar

    renderInventario(inventarioData);
}

// =========================
// 📜 CARGAR MOVIMIENTOS
// =========================
async function cargarMovimientos() {
    const response = await fetch('/api/movimientos');
    const data = await response.json();

    movimientosData = data.movimientos; // 🔥 guardar

    renderMovimientos(movimientosData);
}

function renderInventario(lista) {
    let tabla = document.getElementById("tablaInventario");
    tabla.innerHTML = "";

    const busqueda = document.getElementById("busqueda").value.toLowerCase();

    lista.forEach(item => {
        let nombre = item.nombre || item.componente_id + "";
        let nombreResaltado = resaltarTexto(nombre, busqueda);

        let fila = `
            <tr>
                <td>${nombreResaltado}</td>
                <td>${item.cantidad_actual}</td>
                <td>

                    <button
                        onclick="registrarScrap(

                            ${item.componente_id},

                            '${item.nombre}'

                        )">

                        🔥 Scrap

                    </button>

                </td>
            </tr>
        `;
        tabla.innerHTML += fila;
    });
}

function renderMovimientos(lista) {
    let tabla = document.getElementById("tablaMovimientos");
    tabla.innerHTML = "";

    const busqueda = document.getElementById("busqueda").value.toLowerCase();

    lista.forEach(mov => {
        let color = mov.tipo === "COMPRA" ? "green" : "red";

        let nombre = mov.nombre || mov.componente_id + "";
        let nombreResaltado = resaltarTexto(nombre, busqueda);

        let fila = `
            <tr>
                <td>${mov.fecha}</td>
                <td>${nombreResaltado}</td>
                <td style="color:${color}">${mov.tipo}</td>
                <td>${mov.cantidad}</td>
            </tr>
        `;
        tabla.innerHTML += fila;
    });
}

// =========================
// 🔥 REGISTRAR SCRAP
// =========================
async function registrarScrap(
    componente_id,
    nombre
) {

    const cantidad = parseInt(

        prompt(

            `SCRAP de ${nombre}\n\nCantidad:`
        )

    );

    if (

        isNaN(cantidad) ||

        cantidad <= 0

    ) {

        return;
    }

    const motivo = prompt(

        "Motivo del SCRAP:"
    );

    if (!motivo) {

        return;
    }

    // confirmar acción SCRAP
    const confirmar = confirm(

        `¿Registrar SCRAP de ${cantidad} unidades?`

    );

    if (!confirmar) {

        return;
    }

    const res = await fetch(

        "/api/scrap",

        {

            method: "POST",

            headers: {

                "Content-Type":
                    "application/json"

            },

            body: JSON.stringify({

                componente_id,

                cantidad,

                motivo

            })

        }

    );

    const data = await res.json();

    alert(
        data.mensaje
    );

    if (data.éxito) {

        cargarInventario();

        cargarMovimientos();

    }
}



// < !--Filtro de búsqueda-- >
document.getElementById("busqueda").addEventListener("input", function () {

    const texto = this.value.toLowerCase();

    // 📦 filtrar inventario
    const inventarioFiltrado = inventarioData.filter(item =>
        (item.nombre || item.componente_id + "").toLowerCase().includes(texto)
    );

    // 📜 filtrar movimientos
    const movimientosFiltrados = movimientosData.filter(mov =>
        (mov.nombre || mov.componente_id + "").toLowerCase().includes(texto)
    );

    renderInventario(inventarioFiltrado);
    renderMovimientos(movimientosFiltrados);
});


// =========================
// 🧾 FORMULARIO COMPRA
// =========================
document.addEventListener("DOMContentLoaded", function () {

    // cargarInventario();
    // cargarMovimientos();

    document.getElementById("formCompra").addEventListener("submit", async function (e) {
        e.preventDefault();

        const componente_id = document.getElementById("componente_id").value;
        const cantidad = document.getElementById("cantidad").value;

        try {
            const response = await fetch("/api/compra", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    componente_id: parseInt(componente_id),
                    cantidad: parseInt(cantidad)
                })
            });

            const data = await response.json();

            document.getElementById("mensaje").innerText = data.mensaje;

            // 🔄 refrescar datos
            await cargarInventario();
            await cargarMovimientos();

        } catch (error) {
            console.error("Error:", error);
            document.getElementById("mensaje").innerText = "Error al registrar compra";
        }
    });

});

// ===============================
// Cargar proyectos en el select    
// ===============================
async function cargarProyectos() {

    const res = await fetch("/api/proyectos");

    const data = await res.json();

    // 🏭 producción
    let selectProduccion =
        document.getElementById("proyecto_id");

    // 🔍 comparación
    let selectA =
        document.getElementById("bomA");

    let selectB =
        document.getElementById("bomB");

    // limpiar
    selectProduccion.innerHTML = "";

    selectA.innerHTML = "";

    selectB.innerHTML = "";

    data.proyectos.forEach(p => {

        let option = `
            <option value="${p.id}">
                ${p.nombre} (${p.version})
            </option>
        `;

        selectProduccion.innerHTML += option;

        selectA.innerHTML += option;

        selectB.innerHTML += option;
    });
}


// ===============================
// Cargar historial de producción
// ===============================
async function cargarProduccion() {
    try {
        const res = await fetch("/api/produccion");
        const data = await res.json();

        let tabla = document.getElementById("tablaProduccionHistorial");
        tabla.innerHTML = "";

        data.produccion.forEach(p => {
            tabla.innerHTML += `
                <tr>
                    <td>${p.id}</td>
                    <td>${p.proyecto_nombre}</td>
                    <td>${p.cantidad}</td>
                    <td>${new Date(p.fecha).toLocaleString()}</td>
                    <td>${p.estado && p.estado.toUpperCase() === "COMPLETADA"
                    ? `
                            <button
                                onclick="rollbackProduccion(${p.id})">
                                ↩ Revertir
                            </button>
                        `
                    : "❌ Cancelada"}
                    </td>
                    <td>
                        ${p.costo_total > 0
                    ? `$${p.costo_total.toFixed(2)}`
                    : "N/D"
                }
                    </td>

                    <td>
                        ${p.costo_unitario > 0
                    ? `$${p.costo_unitario.toFixed(2)}`
                    : "N/D"
                }
                    </td>

                    <td>
                        ${p.costo_total > 0
                    ? `
                                <button
                                    onclick="verCostosProduccion(${p.id})">
                                    👁 Costos
                                </button>
                            `
                    : "N/D"
                }
                    </td>
                </tr>
            `;
        });

    } catch (error) {
        console.error("Error cargando producción:", error);
    }
}

// Ver desglose de costos de producción
async function verCostosProduccion(
    produccion_id
) {

    const res = await fetch(

        `/api/produccion/${produccion_id}/costos`

    );

    const data = await res.json();

    document.getElementById(
        "tituloCostosProduccion"
    ).innerText =

        `💰 Costos Producción #${produccion_id}`;

    const tabla = document.getElementById(
        "tablaCostosProduccion"
    );

    tabla.innerHTML = "";

    let total = 0;

    data.forEach(item => {

        total += item.subtotal;

        tabla.innerHTML += `

            <tr>

                <td>${item.componente}</td>

                <td>${item.cantidad}</td>

                <td>$${item.costo_unitario.toFixed(2)}</td>

                <td>$${item.subtotal.toFixed(2)}</td>

            </tr>

        `;
    });

    tabla.innerHTML += `

        <tr>

            <td colspan="3">

                <strong>Total</strong>

            </td>

            <td>

                <strong>

                    $${total.toFixed(2)}

                </strong>

            </td>

        </tr>

    `;
}


// Revertir producción
async function rollbackProduccion(produccion_id) {

    const confirmar = confirm(
        `¿Revertir producción #${produccion_id}?`
    );

    if (!confirmar) {
        return;
    }

    const res = await fetch(
        "/api/rollback_produccion",
        {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                produccion_id
            })
        }
    );

    const data = await res.json();

    alert(data.mensaje);

    cargarInventario();
    cargarProduccion();
}



// Cargar producción al inicio
// cargarProduccion();

// ============================================================
// 🏭 FORMULARIO PRODUCCIÓN
//
// 1. Simular producción para ver faltantes y sugerencias
// 2. Ejecutar producción real (si es posible)
// 3. Comprar sugerencias (si hay)
// 4. Refrescar datos
// ===============================================================
document.getElementById("formProduccion")
    .addEventListener("submit", async function (e) {

        e.preventDefault();

        const proyecto_id = parseInt(
            document.getElementById("proyecto_id").value
        );

        const cantidad = parseInt(
            document.getElementById("cantidad_producir").value
        );

        // 🛡️ evitar requests vacíos
        if (!proyecto_id || !cantidad) {
            alert("Complete los campos");
            return;
        }

        const res = await fetch("/api/simular_produccion", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                proyecto_id,
                cantidad
            })
        });

        const data = await res.json();

        mostrarResultadoProduccion(data);
    });

// Ejecutar producción real
document.getElementById("btnProducir").addEventListener("click", async function () {

    const proyecto_id = parseInt(
        document.getElementById("proyecto_id").value
    );

    const cantidad = parseInt(
        document.getElementById("cantidad_producir").value
    );

    const res = await fetch("/api/produccion", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            proyecto_id,
            cantidad
        })
    });

    const data = await res.json();

    alert(data.mensaje);

    // 🔄 refrescar inventario
    await cargarInventario();

    // 🔄 refrescar historial producción
    await cargarProduccion();
});

// Comprar todas las sugerencias
// (si hay sugerencias generadas por la simulación de producción)
// (este botón solo se muestra si hay sugerencias, controlado en mostrarResultadoProduccion)
document.getElementById("btnComprar").addEventListener("click", async function () {

    if (sugerenciasGlobal.length === 0) {
        alert("No hay sugerencias de compra");
        return;
    }

    if (!confirm("¿Deseas registrar todas las compras sugeridas?")) {
        return;
    }

    for (const item of sugerenciasGlobal) {

        try {
            const response = await fetch("/api/compra", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    componente_id: item.componente_id,
                    cantidad: item.cantidad_a_comprar,
                    referencia: "Compra automática por producción"
                })
            });

            const data = await response.json();

            if (!data.éxito) {
                console.error("Error comprando:", item.nombre, data.mensaje);
            }

        } catch (error) {
            console.error("Error:", error);
        }
    }

    alert("✅ Compras registradas");

    // 🔄 refrescar inventario y movimientos
    await cargarInventario();
    await cargarMovimientos();

});

// 🔄 volver a simular automáticamente
// document.getElementById("formProduccion").dispatchEvent(new Event("submit"));

// Mostrar resultado de simulación de producción
function mostrarResultadoProduccion(data) {

    // 🧾 mensaje
    document.getElementById("resultadoProduccion").innerText =
        data.mensaje || data.error || "Sin respuesta";

    // 📊 tabla
    let tabla = document.getElementById("tablaProduccion");
    tabla.innerHTML = "";


    if (!data.detalle) {

        console.log("🔥 RESPUESTA COMPLETA:", data);

        document.getElementById("resultadoProduccion").innerText =
            data.error || data.mensaje || "Error en simulación";

        return;
    }

    data.detalle.forEach(item => {
        let color = item.faltante > 0 ? "red" : "green";

        tabla.innerHTML += `
            <tr>
                <td>${item.nombre}</td>
                <td>${item.disponible}</td>
                <td>${item.necesario}</td>
                <td style="color:${color}">${item.faltante}</td>
                <td>

                    ${item.equivalentes.length > 0
                ?
                item.equivalentes.map(eq => `
                            🔄 ${eq.nombre}

                            (stock: ${eq.stock})

                            ${eq.sustitucion_sugerida
                        ?

                        `<br>
                            ⚡ Puede cubrir:
                            ${eq.puede_cubrir}`

                        :

                        ""
                    }   
                    `).join("<br>")

                :

                "-"
            }

                </td>
            </tr>
        `;
    });

    // 🛒 sugerencias
    let lista = document.getElementById("listaCompras");
    lista.innerHTML = "";

    // 🔥 AGREGA ESTA LÍNEA PARA GUARDAR LOS DATOS GLOBALMENTE
    sugerenciasGlobal = data.sugerencias_compra || [];

    data.sugerencias_compra.forEach(item => {
        lista.innerHTML += `
            <li>${item.nombre} → comprar ${item.cantidad_a_comprar}</li>
        `;
    });

    // 🔥 DEBUG: mostrar sugerencias en consola
    console.log(data.sugerencias_compra);

    // 🔥 BOTÓN PARA CREAR ORDEN DE COMPRA (SI HAY SUGERENCIAS)
    if (data.sugerencias_compra.length > 0) {

        lista.innerHTML += `

        <li>
            <button id="btnCrearOrdenCompra">
                🛒 Crear Orden Compra
            </button>
        </li>
        `;
    }

    // 🔥 RESUMEN DE COSTOS
    const resumenCostos = document.getElementById("resumenCostos");

    if (
        data.puede_producir &&
        data.costo_estimado !== undefined
    ) {

        resumenCostos.innerHTML = `

        <h3>💰 Costos Estimados</h3>

        <p>

            Costo Total:

            <strong>

                $${data.costo_estimado.toFixed(2)}

            </strong>

        </p>

        <p>

            Costo por Unidad:

            <strong>

                $${data.costo_unitario_estimado.toFixed(2)}

            </strong>

        </p>

    `;

    } else {

        resumenCostos.innerHTML = "";

    }

    // 🔥 CONTROLAR evento del botón de crear orden de compra
    const btnCrearOrdenCompra = document.getElementById("btnCrearOrdenCompra");
    if (btnCrearOrdenCompra) {
        btnCrearOrdenCompra.addEventListener("click", () => {
            crearOrdenCompra(sugerenciasGlobal);
        });
    }

    // 🔥 CONTROL BOTÓN COMPRAR
    const btnComprar = document.getElementById("btnComprar");

    if (data.sugerencias_compra.length > 0) {
        btnComprar.style.display = "block";
    } else {
        btnComprar.style.display = "none";
    }

    // 🔥 CONTROL BOTÓN PRODUCIR (AQUÍ SIEMPRE)
    const btnProducir = document.getElementById("btnProducir");

    if (data.puede_producir) {
        btnProducir.style.display = "block";
    } else {
        btnProducir.style.display = "none";
    }

    console.log("puede_producir:", data.puede_producir);
    console.log(data.plan_consumo);
}

async function crearOrdenCompra(sugerencias) {

    const res = await fetch(
        "/api/crear_orden_compra",
        {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                sugerencias
            })
        }
    );

    const data = await res.json();

    alert(data.mensaje || data.error || "Orden creada");

    if (data.éxito) {
        await cargarOrdenesCompra();
        await cargarResumenCompras();
    }
}

// Cargar órdenes de compra al inicio
async function cargarOrdenesCompra() {

    const res = await fetch(
        "/api/ordenes_compra"
    );

    ordenesCompra = await res.json();

    paginaActual = 1;

    aplicarFiltrosOrdenes();
}

function renderOrdenesCompra(
    ordenes
) {

    const tabla = document.getElementById(
        "tablaOrdenesCompra"
    );

    tabla.innerHTML = "";

    ordenes.forEach(item => {

        tabla.innerHTML += `

            <tr id="orden-${item.id}">

                <td>${item.id}</td>

                <td>${item.fecha}</td>

                <td>

                    <span class="
                        estado-orden
                        estado-${item.estado}
                    ">

                        ${item.estado}

                    </span>

                </td>

                <td>

                    $${Number(
            item.total
        ).toFixed(2)}

                </td>

                <td>

                    <button
                        onclick="verDetalleOrden(${item.id})">

                        👁 Ver

                    </button>

                    ${item.estado === "PENDIENTE"

                ? `
                            <button
                                onclick="recibirOrden(${item.id})">

                                📦 Recibir

                            </button>
                        `

                : "✅ Recibida"
            }

                </td>

            </tr>
        `;
    });
}

function aplicarFiltrosOrdenes() {

    const textoBusqueda =
        document.getElementById(
            "buscarOrden"
        ).value.toLowerCase();

    const estado =
        document.getElementById(
            "filtroEstado"
        ).value;

    const filtradas =
        ordenesCompra.filter(orden => {

            const coincideID =
                orden.id
                    .toString()
                    .includes(textoBusqueda);

            const coincideEstado =
                estado === ""
                ||
                orden.estado === estado;

            return (
                coincideID
                &&
                coincideEstado
            );
        });

    filtradas.sort((a, b) => {

        let valorA = a[ordenesOrdenActual];
        let valorB = b[ordenesOrdenActual];

        // fechas
        if (ordenesOrdenActual === "fecha") {

            valorA = new Date(valorA);

            valorB = new Date(valorB);
        }

        // texto
        if (
            typeof valorA === "string"
        ) {

            valorA =
                valorA.toLowerCase();

            valorB =
                valorB.toLowerCase();
        }

        if (valorA < valorB) {

            return direccionOrden === "asc"
                ? -1
                : 1;
        }

        if (valorA > valorB) {

            return direccionOrden === "asc"
                ? 1
                : -1;
        }

        return 0;
    });

    // ============
    // Paginación
    // ============
    const totalPaginas = Math.ceil(
        filtradas.length /
        ordenesPorPagina
    );

    if (paginaActual > totalPaginas) {

        paginaActual = 1;
    }

    const inicio =
        (paginaActual - 1)
        * ordenesPorPagina;

    const fin =
        inicio + ordenesPorPagina;

    const paginadas =
        filtradas.slice(
            inicio,
            fin
        );

    renderOrdenesCompra(
        paginadas
    );

    renderPaginacion(
        totalPaginas
    );
}

function renderPaginacion(
    totalPaginas
) {

    const contenedor =
        document.getElementById(
            "paginacionOrdenes"
        );

    contenedor.innerHTML = "";

    // ======================================
    // Botón anterior
    // ======================================

    contenedor.innerHTML += `

        <button
            onclick="cambiarPagina(-1)"

            ${paginaActual === 1
            ? "disabled"
            : ""
        }>

            ◀

        </button>
    `;

    // ======================================
    // Info páginas
    // ======================================

    contenedor.innerHTML += `

        <span>

            Página
            ${paginaActual}

            de

            ${totalPaginas || 1}

        </span>
    `;

    // ======================================
    // Botón siguiente
    // ======================================

    contenedor.innerHTML += `

        <button
            onclick="cambiarPagina(1)"

            ${paginaActual >= totalPaginas
            ? "disabled"
            : ""
        }>

            ▶

        </button>
    `;
}

function cambiarPagina(
    direccion
) {

    paginaActual += direccion;

    aplicarFiltrosOrdenes();
}

function ordenarOrdenes(campo) {

    // cambiar dirección si es mismo campo

    if (ordenesOrdenActual === campo) {

        direccionOrden =
            direccionOrden === "asc"
                ? "desc"
                : "asc";
    }

    else {

        ordenesOrdenActual = campo;

        direccionOrden = "asc";
    }

    aplicarFiltrosOrdenes();
}

function seleccionarOrden(orden_id) {

    // remover selección previa

    document
        .querySelectorAll(
            "#tablaOrdenesCompra tr"
        )
        .forEach(tr => {

            tr.classList.remove(
                "orden-seleccionada"
            );
        });

    // agregar nueva selección

    const fila = document.getElementById(
        `orden-${orden_id}`
    );

    if (fila) {

        fila.classList.add(
            "orden-seleccionada"
        );
    }
}

async function recibirOrden(orden_id) {

    const confirmar = confirm(
        `¿Recibir orden #${orden_id}?`
    );

    if (!confirmar) {
        return;
    }

    const res = await fetch(
        "/api/recibir_orden_compra",
        {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                orden_id
            })
        }
    );

    const data = await res.json();

    alert(data.mensaje);

    await cargarInventario();
    await cargarOrdenesCompra();
    await cargarMovimientos();
    await cargarResumenCompras();

    await verDetalleOrden(orden_id);
}

async function verDetalleOrden(
    orden_id
) {

    ordenSeleccionadaId = orden_id;

    seleccionarOrden(orden_id);

    const res = await fetch(
        `/api/orden_compra/${orden_id}`
    );

    const data = await res.json();

    if (!data.orden) {

        alert(
            "Orden no encontrada"
        );

        return;
    }

    renderDetalleOrden(
        data.orden,
        data.items
    );
}


function renderDetalleOrden(
    orden,
    items
) {

    document.getElementById(
        "tituloDetalleOrden"
    ).innerText = `Orden #${orden.id}`;

    document.getElementById(
        "infoDetalleOrden"
    ).innerHTML = `

        Fecha: ${orden.fecha}
        <br>
        Estado: ${orden.estado}
        <br>
        Items: ${items.length}

    `;

    const tabla = document.getElementById(
        "tablaDetalleOrden"
    );

    tabla.innerHTML = "";

    let total = 0;

    items.forEach(item => {

        const pendiente =
            item.cantidad - item.cantidad_recibida;

        let accion = "";

        if (pendiente > 0) {

            accion = `

            <button
                onclick="recibirItemOrden(

                    ${item.id},

                    ${pendiente}

                )">

                📦 Recibir

            </button>

            `;
        } else {

            accion = "✅ Completo";
        }

        const estadoLinea =
            pendiente === 0
                ? "✅"
                : "⏳";

        const subtotal =
            item.cantidad *
            item.precio_unitario;

        total += subtotal;

        tabla.innerHTML += `

            <tr>
                <td>${estadoLinea}</td>

                <td>${item.nombre}</td>

                <td>${item.cantidad}</td>

                <td>${item.cantidad_recibida}</td>

                <td>${pendiente}</td>

                <td>${accion}</td>

                <td>
                    $${item.precio_unitario}
                </td>

                <td>
                    $${subtotal.toFixed(2)}
                </td>

            </tr>
        `;
    });

    tabla.innerHTML += `

        <tr>

            <td colspan="3">

                <strong>Total</strong>

            </td>

            <td>

                <strong>
                    $${total.toFixed(2)}
                </strong>

            </td>

        </tr>
    `;
}

async function cargarResumenCompras() {

    const res = await fetch(
        "/api/resumen_compras"
    );

    const data = await res.json();

    const contenedor =
        document.getElementById(
            "resumenCompras"
        );

    contenedor.innerHTML = `

        <div class="card-resumen">

            <h3>
                📦 Pendientes
            </h3>

            <div class="valor">
                ${data.pendientes}
            </div>

        </div>

        <div class="card-resumen">

            <h3>
                ✅ Recibidas
            </h3>

            <div class="valor">
                ${data.recibidas}
            </div>

        </div>

        <div class="card-resumen">

            <h3>
                📄 Total
            </h3>

            <div class="valor">
                ${data.total_ordenes}
            </div>

        </div>

        <div class="card-resumen">

            <h3>
                💰 Pendiente
            </h3>

            <div class="valor">
                $${Number(
        data.total_pendiente
    ).toFixed(2)}
            </div>

        </div>

        <div class="card-resumen">

            <h3>
                🏦 Histórico
            </h3>

            <div class="valor">
                $${Number(
        data.total_general
    ).toFixed(2)}
            </div>

        </div>

        <div class="card-resumen">

        <h3>
            📅 Hoy
        </h3>

        <div class="valor">
            ${data.ordenes_hoy}
        </div>

        </div>

        <div class="card-resumen">

        <h3>
            🗓️ Este Mes
        </h3>

        <div class="valor">
            ${data.ordenes_mes}
        </div>

        </div>

        <div class="card-resumen">

            <h3>
                💰 Gasto Mes
            </h3>

            <div class="valor">

                $${Number(
        data.gasto_mes
    ).toFixed(2)}

            </div>

        </div>






    `;
}

cargarProyectos();
cargarResumenCompras();

// =========================
// ⏱️ AUTO REFRESH
// =========================
//setInterval(() => {
//    cargarInventario();
//    cargarMovimientos();
//}, 5000);

// =========================
// 🔍 RESALTAR BÚSQUEDA
// =========================
function resaltarTexto(texto, busqueda) {
    if (!busqueda) return texto;

    const regex = new RegExp(`(${escaparRegex(busqueda)})`, "gi");
    return texto.replace(regex, '<span class="resaltado">$1</span>');
}

// Escapar caracteres especiales para regex
function escaparRegex(texto) {
    return texto.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

// =========================
// 📊 GRÁFICO COMPRAS MENSUALES
// =========================
async function cargarGraficoCompras() {

    const res = await fetch(
        "/api/compras_mensuales"
    );

    const data = await res.json();

    const labels = data.map(
        item => item.mes
    );

    const valores = data.map(
        item => item.total
    );

    const ctx = document
        .getElementById(
            "graficoCompras"
        )
        .getContext("2d");

    new Chart(ctx, {

        type: "bar",

        data: {

            labels: labels,

            datasets: [{

                label: "Gasto Mensual",

                data: valores,
                backgroundColor: "rgba(54, 162, 235, 0.6)",
                borderColor: "rgba(54, 162, 235, 1)",
                borderWidth: 1

            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: true
                }
            }
        }
    });
}

// =========================
// 📊 GRÁFICO ESTADO ÓRDENES
// =========================
async function cargarGraficoEstado() {

    const res = await fetch(
        "/api/compras_estado"
    );

    const data = await res.json();

    const labels = data.map(
        item => item.estado
    );

    const valores = data.map(
        item => item.total
    );

    const ctx = document
        .getElementById(
            "graficoEstadoOrdenes"
        );

    new Chart(ctx, {

        type: "pie",

        data: {

            labels: labels,

            datasets: [{

                data: valores

            }]
        }
    });
}

async function cargarGraficoTopComponentes() {

    const res = await fetch(
        "/api/componentes_mas_comprados"
    );

    const data = await res.json();

    const labels = data.map(
        item => item.componente
    );

    const valores = data.map(
        item => item.total
    );

    const ctx = document
        .getElementById(
            "graficoTopComponentes"
        )
        .getContext("2d");

    new Chart(ctx, {

        type: "bar",

        data: {

            labels: labels,

            datasets: [{

                label: "Cantidad Comprada",

                data: valores,
                backgroundColor: "rgba(75, 192, 75, 0.6)",
                borderColor: "rgba(75, 192, 75, 1)",
                borderWidth: 1

            }]
        },

        options: {

            indexAxis: "y",
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: {
                    beginAtZero: true
                }
            }
        }
    });
}

async function cargarGraficoTopConsumidos() {

    const res = await fetch(
        "/api/componentes_mas_consumidos"
    );

    const data = await res.json();

    const labels = data.map(
        item => item.componente
    );

    const valores = data.map(
        item => item.total
    );

    const ctx = document
        .getElementById(
            "graficoTopConsumidos"
        );

    new Chart(ctx, {

        type: "bar",

        data: {

            labels: labels,

            datasets: [{

                label: "Cantidad Consumida",

                data: valores

            }]
        },

        options: {

            indexAxis: "y"
        }
    });
}

// =========================
// 📦 RECIBIR ITEM ORDEN COMPRA
// =========================
async function recibirItemOrden(
    detalle_id,
    pendiente
) {

    const cantidad = parseInt(

        prompt(

            `Pendiente: ${pendiente}\n\nCantidad a recibir:`
        )

    );

    if (

        isNaN(cantidad) ||

        cantidad <= 0

    ) {

        return;
    }

    const res = await fetch(

        "/api/recibir_item_orden",

        {

            method: "POST",

            headers: {

                "Content-Type":
                    "application/json"

            },

            body: JSON.stringify({

                detalle_id,
                cantidad

            })

        }

    );

    const data = await res.json();

    alert(data.mensaje);

    await cargarOrdenesCompra();

    if (ordenSeleccionadaId) {
        await verDetalleOrden(ordenSeleccionadaId);
    }

    await cargarInventario();

}

// =========================
//  Costos por proyecto
// =========================
function cargarCostosProyecto() {

    fetch("/api/costos_proyecto")

        .then(r => r.json())

        .then(data => {

            let tabla = document.getElementById(
                "tablaCostosProyecto"
            );

            tabla.innerHTML = "";

            data.proyectos.forEach(item => {

                tabla.innerHTML += `

                    <tr>
                        <td>

                            ${item.proyecto_id}

                        </td>

                        <td>

                            ${item.proyecto}

                        </td>

                        <td>

                            ${item.producciones}

                        </td>

                        <td>

                            ${item.unidades}

                        </td>

                        <td>

                            $${item.costo_total.toFixed(2)}

                        </td>

                        <td>

                            $${item.costo_promedio.toFixed(2)}

                        </td>

                        <td>

                            <button
                                onclick="verProduccionesProyecto(
                                    ${item.proyecto_id}
                                )">

                                👁 Producciones

                            </button>

                        </td>

                    </tr>

                `;

            });

        });

}

// =========================
//  Ver producciones por proyecto
// =========================
function verProduccionesProyecto(proyecto_id) {

    fetch(

        `/api/costos_proyecto/${proyecto_id}`

    )

        .then(r => r.json())

        .then(data => {

            const tabla = document.getElementById(
                "tablaProduccionesProyecto"
            );

            tabla.innerHTML = "";

            if (

                data.producciones.length === 0

            ) {

                return;

            }

            const nombreProyecto =

                data.producciones[0].proyecto;

            document.getElementById(

                "tituloProduccionesProyecto"

            ).innerText =

                `📊 Producciones de ${nombreProyecto}`;

            data.producciones.forEach(item => {

                tabla.innerHTML += `

                <tr>

                    <td>${item.id}</td>

                    <td>

                        ${new Date(
                    item.fecha
                ).toLocaleString()}

                    </td>

                    <td>${item.cantidad}</td>

                    <td>${item.estado}</td>

                    <td>

                        $${item.costo_total.toFixed(2)}

                    </td>

                    <td>

                        $${item.costo_unitario.toFixed(2)}

                    </td>

                    <td>

                        <button

                            onclick="verCostosProduccion(
                                ${item.id}
                            )">

                            👁 Costos

                        </button>

                    </td>

                </tr>

            `;

            });

        });

}


// ======================================
// Alertas
// ======================================
async function cargarAlertasStock() {

    const res = await fetch(
        "/api/stock_bajo"
    );

    const data = await res.json();

    const contenedor =
        document.getElementById(
            "alertasStock"
        );

    contenedor.innerHTML = "";

    // ======================================
    // Sin alertas
    // ======================================

    if (data.length === 0) {

        contenedor.innerHTML = `

            <p>
                ✅ Sin alertas de stock
            </p>
        `;

        return;
    }

    // ======================================
    // Mostrar alertas
    // ======================================

    data.forEach(item => {

        contenedor.innerHTML += `

            <div class="alerta-stock">

                <strong>
                    ⚠️ ${item.componente}
                </strong>

                <br>

                Stock actual:
                ${item.stock}

                <br>

                Stock mínimo:
                ${item.stock_minimo}

            </div>
        `;
    });
}

// ======================================
// Eventos filtros
// ======================================

document
    .getElementById(
        "buscarOrden"
    )
    .addEventListener(
        "input",
        () => {

            paginaActual = 1;

            aplicarFiltrosOrdenes();
        }
    );

document
    .getElementById(
        "filtroEstado"
    )
    .addEventListener(
        "change",
        () => {

            paginaActual = 1;

            aplicarFiltrosOrdenes();
        }
    );


document.addEventListener("DOMContentLoaded", () => {

    cargarInventario();
    cargarMovimientos();
    cargarProduccion();
    cargarProyectos();
    cargarOrdenesCompra();
    cargarGraficoCompras();
    cargarGraficoEstado();
    cargarGraficoTopComponentes();
    cargarGraficoTopConsumidos();
    cargarAlertasStock();
    cargarCostosProyecto();

});
