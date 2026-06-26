from flask import Flask, jsonify, request, render_template
from modules.inventario import obtener_estado_inventario, registrar_scrap
from modules.movimientos import obtener_historial_movimientos, obtener_tipo_movimiento_id
from modules.compras import recibir_item_orden, registrar_compra, crear_orden_compra, recibir_orden_compra
from modules.produccion import leer_bom, obtener_costo_produccion, obtener_costos_por_proyecto, obtener_detalle_costos_produccion, obtener_producciones_proyecto, procesar_produccion, rollback_produccion, simular_produccion
from modules.database import get_connection
from modules.proyectos import obtener_proyectos
import modules.bom_import
from modules.inventory_sync import sincronizar_inventario
from modules.bom_compare import comparar_boms

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/sincronizar_inventario", methods=["POST"])
def endpoint_sincronizar_inventario():

    resultado = sincronizar_inventario()

    return jsonify(resultado)

@app.route("/api/comparar_bom", methods=["POST"])
def endpoint_comparar_boms():
    datos = request.get_json()
    proyecto_a = datos.get("proyecto_a")
    proyecto_b = datos.get("proyecto_b")

    if not proyecto_a or not proyecto_b:
        return jsonify({"error": "Se requieren ambos proyectos para comparar"}), 400

    resultado = comparar_boms(proyecto_a, proyecto_b)

    return jsonify(resultado)

@app.route("/api/importar_bom", methods=["POST"])
def importar_bom():

    try:

        # 📂 archivo CSV
        archivo = request.files.get("archivo")

        if not archivo:
            return jsonify({
                "error": "No se envió archivo"
            }), 400

        # 🏭 datos proyecto
        nombre = request.form.get("nombre")
        version = request.form.get("version")

        if not nombre:
            return jsonify({
                "error": "Nombre proyecto requerido"
            }), 400

        # 💾 guardar temporalmente
        ruta_temp = "bom_temp.csv"
        archivo.save(ruta_temp)

        # 📥 leer CSV
        datos = modules.bom_import.leer_csv_bom(ruta_temp)

        # 📦 agrupar
        agrupados = modules.bom_import.agrupar_componentes(datos)

        # 🔌 DB
        conn = get_connection()
        cursor = conn.cursor()

        # 🏭 crear proyecto
        proyecto_id = modules.bom_import.crear_proyecto(
            cursor,
            nombre,
            version or "v1.0"
        )

        # 📦 insertar BOM
        for item in agrupados:

            componente_id = modules.bom_import.buscar_o_crear_componente(
                cursor,
                item
            )

            modules.bom_import.insertar_bom(
                cursor,
                proyecto_id,
                componente_id,
                item["cantidad"]
            )

        conn.commit()
        conn.close()

        return jsonify({
            "éxito": True,
            "mensaje": "BOM importado correctamente",
            "proyecto_id": proyecto_id,
            "componentes": len(agrupados)
        })

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500

@app.route("/api/proyectos", methods=['GET'])
def api_obtener_proyectos():

    try:

        proyectos = obtener_proyectos()

        return jsonify({
            "proyectos": proyectos
        })

    except Exception as e:
        return jsonify({
            "error": str(e)
        }), 500

    
@app.route("/api/produccion", methods=['POST'])
def crear_produccion():
    """
    Endpoint para procesar una producción.
    
    JSON esperado:
    {
        "proyecto_id": 1,
        "cantidad": 10
    }
    """
    try:
        datos = request.get_json()
        
        if not datos:
            return jsonify({'error': 'No se proporcionó JSON'}), 400
        
        proyecto_id = datos.get('proyecto_id')
        cantidad = datos.get('cantidad')
        
        # Validaciones básicas
        if not proyecto_id or not cantidad:
            return jsonify({'error': 'Faltan campos: proyecto_id y cantidad'}), 400
        
        if cantidad <= 0:
            return jsonify({'error': 'La cantidad debe ser mayor a 0'}), 400
        
        # Procesar producción
        resultado = procesar_produccion(proyecto_id, cantidad)
        
        if resultado['éxito']:
            return jsonify(resultado), 201
        else:
            return jsonify(resultado), 400
            
    except Exception as e:
        return jsonify({'error': f'Error interno: {str(e)}'}), 500


@app.route("/api/bom/<int:proyecto_id>", methods=['GET'])
def obtener_bom(proyecto_id):
    """Obtiene el BOM de un proyecto"""
    try:
        bom = leer_bom(proyecto_id)
        
        if not bom:
            return jsonify({'error': f'No se encontró BOM para proyecto {proyecto_id}'}), 404
        
        return jsonify({'proyecto_id': proyecto_id, 'materiales': bom}), 200
        
    except Exception as e:
        return jsonify({'error': f'Error: {str(e)}'}), 500

"""
@app.route("/api/validar-produccion", methods=['POST'])
def validar_produccion():
   

    try:
        datos = request.get_json()
        
        if not datos:
            return jsonify({'error': 'No se proporcionó JSON'}), 400
        
        proyecto_id = datos.get('proyecto_id')
        cantidad = datos.get('cantidad')
        
        if not proyecto_id or not cantidad:
            return jsonify({'error': 'Faltan campos: proyecto_id y cantidad'}), 400
        
        bom = leer_bom(proyecto_id)
        
        if not bom:
            return jsonify({'error': f'No se encontró BOM para proyecto {proyecto_id}'}), 404
        
        es_válido, mensaje, detalles = validar_stock_disponible(bom, cantidad)
        
        return jsonify({
            'válido': es_válido,
            'mensaje': mensaje,
            'detalles': detalles
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Error: {str(e)}'}), 500
"""

@app.route("/api/simular_produccion", methods=['POST'])
def endpoint_simular_produccion():

    datos = request.get_json()

    proyecto_id = datos.get('proyecto_id')
    cantidad = datos.get('cantidad')

    if not proyecto_id or not cantidad:
        return jsonify({'error': 'Faltan campos'}), 400

    conn = get_connection()
    cursor = conn.cursor()

    resultado = simular_produccion(
        cursor,
        proyecto_id,
        cantidad
    )

    conn.close()

    return jsonify(resultado)
    
@app.route("/api/produccion", methods=['GET'])
def obtener_produccion():

    try:

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""

            SELECT

                p.id,
                p.proyecto_id,

                pr.nombre AS proyecto_nombre,

                p.cantidad,
                p.fecha,
                p.estado

            FROM Produccion p

            LEFT JOIN Proyectos pr
                ON p.proyecto_id = pr.id

            ORDER BY p.fecha DESC

            LIMIT 50

        """)

        produccion = []

        for row in cursor.fetchall():

            item = dict(row)

            costo = obtener_costo_produccion(

                cursor,

                item["id"]

            )

            item["costo_total"] = (

                costo["costo_total"]

                if costo["éxito"]

                else 0

            )

            item["costo_unitario"] = (

                costo["costo_unitario"]

                if costo["éxito"]

                else 0

            )

            produccion.append(item)

        conn.close()

        return jsonify({

            "total": len(produccion),

            "produccion": produccion

        })

    except Exception as e:

        return jsonify({

            "error": str(e)

        }), 500

@app.route("/api/compra", methods=['POST'])
def registrar_compra_endpoint():
    try:
        datos = request.get_json()
        
        if not datos:
            return jsonify({'error': 'No se proporcionó JSON'}), 400
        
        componente_id = datos.get('componente_id')
        cantidad = datos.get('cantidad')
        referencia = datos.get('referencia')  # 🔥 nuevo opcional
        
        if not componente_id or not cantidad:
            return jsonify({'error': 'Faltan campos: componente_id y cantidad'}), 400
        
        if cantidad <= 0:
            return jsonify({'error': 'La cantidad debe ser mayor a 0'}), 400
        
        resultado = registrar_compra(componente_id, cantidad, referencia)
        
        if resultado['éxito']:
            return jsonify(resultado), 201
        else:
            return jsonify(resultado), 400
            
    except Exception as e:
        return jsonify({'error': f'Error interno: {str(e)}'}), 500


@app.route("/api/inventario", methods=['GET'])
def api_inventario():
    try:
        componente_id = request.args.get('componente_id', type=int)
        inventario = obtener_estado_inventario(componente_id)
        
        return jsonify({
            'total_materiales': len(inventario),
            'inventario': inventario
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route("/api/movimientos", methods=['GET'])
def api_movimientos():
    try:
        componente_id = request.args.get('componente_id', type=int)
        movimientos = obtener_historial_movimientos(componente_id)
        
        return jsonify({
            'movimientos': movimientos
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route("/api/rollback_produccion", methods=["POST"])
def endpoint_rollback_produccion():

    datos = request.get_json()

    produccion_id = datos.get("produccion_id")

    if not produccion_id:

        return jsonify({
            "éxito": False,
            "mensaje": "Falta produccion_id"
        }), 400

    conn = get_connection()
    cursor = conn.cursor()

    try:

        resultado = rollback_produccion(
            cursor,
            produccion_id
        )

        conn.commit()

        return jsonify(resultado)

    except Exception as e:

        conn.rollback()

        return jsonify({
            "éxito": False,
            "mensaje": str(e)
        }), 500

    finally:

        conn.close()


@app.route("/api/crear_orden_compra", methods=["POST"])
def endpoint_crear_orden_compra():

    datos = request.get_json()

    sugerencias = datos.get("sugerencias")

    if not sugerencias:

        return jsonify({
            "éxito": False,
            "mensaje": "No hay sugerencias"
        }), 400

    conn = get_connection()
    cursor = conn.cursor()

    try:

        resultado = crear_orden_compra(
            cursor,
            sugerencias
        )

        conn.commit()

        return jsonify(resultado)

    except Exception as e:

        conn.rollback()

        return jsonify({
            "éxito": False,
            "mensaje": str(e)
        }), 500

    finally:

        conn.close()

@app.route("/api/recibir_orden_compra", methods=["POST"])
def endpoint_recibir_orden_compra():

    datos = request.get_json()

    orden_id = datos.get("orden_id")

    if not orden_id:

        return jsonify({
            "éxito": False,
            "mensaje": "Falta orden_id"
        }), 400

    conn = get_connection()
    cursor = conn.cursor()

    try:

        resultado = recibir_orden_compra(
            cursor,
            orden_id
        )

        conn.commit()

        return jsonify(resultado)

    except Exception as e:

        conn.rollback()

        return jsonify({
            "éxito": False,
            "mensaje": str(e)
        }), 500

    finally:

        conn.close()


# Obtener ordenes de compra
@app.route("/api/ordenes_compra", methods=["GET"])
def obtener_ordenes_compra():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""

        SELECT

            o.*,

            COALESCE(

                SUM(
                    d.cantidad *
                    d.precio_unitario
                ),

                0

            ) AS total

        FROM OrdenesCompra o

        LEFT JOIN OrdenCompraDetalle d
        ON o.id = d.orden_id

        GROUP BY o.id

        ORDER BY o.id DESC

    """)

    ordenes = [
        dict(row)
        for row in cursor.fetchall()
    ]

    conn.close()

    return jsonify(ordenes)


# Obtener detalle de orden de compra
@app.route("/api/orden_compra/<int:orden_id>")
def obtener_detalle_orden(orden_id):

    conn = get_connection()
    cursor = conn.cursor()

    # =========================
    # Obtener orden
    # =========================

    cursor.execute("""

        SELECT *
        FROM OrdenesCompra
        WHERE id = ?

    """, (orden_id,))

    orden = cursor.fetchone()

    if not orden:

        conn.close()

        return jsonify({
            "éxito": False,
            "mensaje": "Orden no encontrada"
        }), 404

    # =========================
    # Obtener items
    # =========================

    cursor.execute("""

        SELECT
            d.id,
            d.componente_id,
            c.valor AS nombre,
            d.cantidad,
            d.cantidad_recibida,       
            d.precio_unitario

        FROM OrdenCompraDetalle d

        LEFT JOIN Componentes c
        ON d.componente_id = c.id

        WHERE d.orden_id = ?

    """, (orden_id,))

    items = [
        dict(row)
        for row in cursor.fetchall()
    ]

    conn.close()

    return jsonify({

        "orden": dict(orden),

        "items": items

    })


# ==========================================
# Resumen compras
# ==========================================

@app.route("/api/resumen_compras")
def resumen_compras():

    conn = get_connection()
    cursor = conn.cursor()

    # ==========================================
    # Órdenes pendientes
    # ==========================================

    cursor.execute("""

        SELECT COUNT(*) AS total
        FROM OrdenesCompra
        WHERE estado = 'PENDIENTE'

    """)

    pendientes = cursor.fetchone()["total"]

    # ==========================================
    # Órdenes recibidas
    # ==========================================

    cursor.execute("""

        SELECT COUNT(*) AS total
        FROM OrdenesCompra
        WHERE estado = 'RECIBIDA'

    """)

    recibidas = cursor.fetchone()["total"]

    # ==========================================
    # Total órdenes
    # ==========================================

    cursor.execute("""

        SELECT COUNT(*) AS total
        FROM OrdenesCompra

    """)

    total_ordenes = cursor.fetchone()["total"]

    # ==========================================
    # Total monetario pendiente
    # ==========================================

    cursor.execute("""

        SELECT
            SUM(
                d.cantidad *
                d.precio_unitario
            ) AS total

        FROM OrdenCompraDetalle d

        INNER JOIN OrdenesCompra o
        ON d.orden_id = o.id

        WHERE o.estado = 'PENDIENTE'

    """)

    resultado = cursor.fetchone()

    total_pendiente = (
        resultado["total"]
        if resultado["total"]
        else 0
    )

    # ==========================================
    # Total monetario general
    # ==========================================

    cursor.execute("""

        SELECT
            SUM(
                cantidad *
                precio_unitario
            ) AS total

        FROM OrdenCompraDetalle

    """)

    resultado = cursor.fetchone()

    total_general = (
        resultado["total"]
        if resultado["total"]
        else 0
    )

    # ==========================================
    # Ordenes creadas hoy
    # ==========================================
    cursor.execute("""

    SELECT COUNT(*) AS total

    FROM OrdenesCompra

    WHERE DATE(fecha) = DATE('now')

""")

    ordenes_hoy = cursor.fetchone()["total"]

    # ==========================================
    # Ordenes este mes
    # ==========================================
    cursor.execute("""

    SELECT COUNT(*) AS total

    FROM OrdenesCompra

    WHERE strftime('%Y-%m', fecha)
          =
          strftime('%Y-%m', 'now')

""")

    ordenes_mes = cursor.fetchone()["total"]

    # ==========================================
    # Gasto este mes
    # ==========================================
    cursor.execute("""

    SELECT

        SUM(
            d.cantidad *
            d.precio_unitario
        ) AS total

    FROM OrdenCompraDetalle d

    INNER JOIN OrdenesCompra o
    ON d.orden_id = o.id

    WHERE strftime('%Y-%m', o.fecha)
          =
          strftime('%Y-%m', 'now')

""")

    resultado = cursor.fetchone()

    gasto_mes = (
        resultado["total"]
        if resultado["total"]
        else 0
    )


    conn.close()

    return jsonify({

        "pendientes": pendientes,

        "recibidas": recibidas,

        "total_ordenes": total_ordenes,

        "total_pendiente": total_pendiente,

        "total_general": total_general,

        # NUEVO

        "ordenes_hoy": ordenes_hoy,

        "ordenes_mes": ordenes_mes,

        "gasto_mes": gasto_mes

    })

@app.route("/api/compras_mensuales")
def compras_mensuales():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""

        SELECT

            strftime(
                '%Y-%m',
                o.fecha
            ) AS mes,

            SUM(
                d.cantidad *
                d.precio_unitario
            ) AS total

        FROM OrdenesCompra o

        INNER JOIN OrdenCompraDetalle d
        ON o.id = d.orden_id

        GROUP BY mes

        ORDER BY mes

    """)

    datos = [
        dict(row)
        for row in cursor.fetchall()
    ]

    conn.close()

    return jsonify(datos)

@app.route("/api/compras_estado")
def compras_estado():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""

        SELECT

            estado,

            COUNT(*) AS total

        FROM OrdenesCompra

        GROUP BY estado

    """)

    datos = [
        dict(row)
        for row in cursor.fetchall()
    ]

    conn.close()

    return jsonify(datos)

@app.route("/api/componentes_mas_comprados")
def componentes_mas_comprados():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""

        SELECT

            c.valor AS componente,

            SUM(d.cantidad) AS total

        FROM OrdenCompraDetalle d

        INNER JOIN Componentes c
        ON d.componente_id = c.id

        GROUP BY d.componente_id

        ORDER BY total DESC

        LIMIT 10

    """)

    datos = [
        dict(row)
        for row in cursor.fetchall()
    ]

    conn.close()

    return jsonify(datos)

@app.route("/api/componentes_mas_consumidos")
def componentes_mas_consumidos():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""

        SELECT

            c.valor AS componente,

            SUM(cp.cantidad) AS total

        FROM ConsumoProduccion cp

        INNER JOIN Componentes c
        ON cp.componente_id = c.id

        GROUP BY cp.componente_id

        ORDER BY total DESC

        LIMIT 10

    """)

    datos = [
        dict(row)
        for row in cursor.fetchall()
    ]

    conn.close()

    return jsonify(datos)


@app.route("/api/stock_bajo")
def stock_bajo():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""

        SELECT

            c.id,

            c.valor AS componente,

            i.cantidad_actual AS stock,

            c.stock_minimo

        FROM Inventario i

        INNER JOIN Componentes c
        ON i.componente_id = c.id

        WHERE i.cantidad_actual <= c.stock_minimo

        ORDER BY i.cantidad_actual ASC

    """)

    datos = [
        dict(row)
        for row in cursor.fetchall()
    ]

    conn.close()

    return jsonify(datos)

# ==========================================
# Endpoint para recibir un item específico de una orden de compra
# ==========================================
@app.route(
    "/api/recibir_item_orden",
    methods=["POST"]
)
def endpoint_recibir_item_orden():

    datos = request.get_json()

    detalle_id = datos.get("detalle_id")
    cantidad = datos.get("cantidad")

    if not detalle_id:

        return jsonify({
            "éxito": False,
            "mensaje": "Falta detalle_id"
        }), 400

    if not cantidad:

        return jsonify({
            "éxito": False,
            "mensaje": "Falta cantidad"
        }), 400

    conn = get_connection()
    cursor = conn.cursor()

    try:

        resultado = recibir_item_orden(

            cursor,
            detalle_id,
            cantidad

        )

        conn.commit()

        return jsonify(resultado)

    except Exception as e:

        conn.rollback()

        return jsonify({

            "éxito": False,
            "mensaje": str(e)

        }), 500

    finally:

        conn.close()

# ==========================================
# Endpoint para registrar un scrap de componentes
# ==========================================
@app.route(
    "/api/scrap",
    methods=["POST"]
)
def endpoint_scrap():

    # Validar datos de entrada
    datos = request.get_json()

    componente_id = datos.get(
        "componente_id"
    )

    cantidad = datos.get(
        "cantidad"
    )

    motivo = datos.get(
        "motivo"
    )

    if not componente_id:

        return jsonify({

            "éxito": False,

            "mensaje":
                "Falta componente_id"

        }), 400

    if not cantidad:

        return jsonify({

            "éxito": False,

            "mensaje":
                "Falta cantidad"

        }), 400

    # Registrar scrap en DB
    conn = get_connection()
    cursor = conn.cursor()

    try:

        resultado = registrar_scrap(

            cursor,

            componente_id,

            cantidad,

            motivo

        )

        conn.commit()

        return jsonify(
            resultado
        )

    except Exception as e:

        conn.rollback()

        return jsonify({

            "éxito": False,

            "mensaje": str(e)

        }), 500

    finally:

        conn.close()

# ==========================================
# Endpoint para obtener el costo de producción de una orden de producción
# ==========================================
@app.route(
    "/api/costo_produccion/<int:produccion_id>"
)
def endpoint_costo_produccion(
    produccion_id
):
    conn = get_connection()
    cursor = conn.cursor()

    resultado = obtener_costo_produccion(
    cursor,
    produccion_id
    )

    conn.close()
    return jsonify(resultado)

# ==========================================
# Endpoint para obtener el detalle de costos de una orden de producción
# ==========================================
@app.route(
    "/api/produccion/<int:produccion_id>/costos"
)
def endpoint_detalle_costos(
    produccion_id
):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        detalle = (
            obtener_detalle_costos_produccion(

                cursor,

                produccion_id

            )
        )

        return jsonify(detalle)

    finally:

        conn.close()

# ==========================================
# Endpoint para obtener los costos de producción por proyecto
# ==========================================
@app.route("/api/costos_proyecto", methods=["GET"])
def obtener_costos_proyecto():

    try:

        conn = get_connection()

        cursor = conn.cursor()

        proyectos = obtener_costos_por_proyecto(cursor)

        conn.close()

        return jsonify({

            "total": len(proyectos),

            "proyectos": proyectos

        })

    except Exception as e:

        return jsonify({

            "éxito": False,

            "mensaje": str(e)

        }), 500

# ==========================================
# Endpoint para obtener los costos de producción de un proyecto específico
# ==========================================
@app.route("/api/costos_proyecto/<int:proyecto_id>")
def api_costos_proyecto(proyecto_id):

    try:

        conn = get_connection()

        cursor = conn.cursor()

        producciones = obtener_producciones_proyecto(

            cursor,

            proyecto_id

        )

        conn.close()

        return jsonify({

            "éxito": True,

            "proyecto_id": proyecto_id,

            "producciones": producciones

        })

    except Exception as e:

        return jsonify({

            "éxito": False,

            "mensaje": str(e)

        }), 500
            

if __name__ == "__main__":
    app.run(debug=True)