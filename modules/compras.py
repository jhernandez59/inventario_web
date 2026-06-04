from modules.database import get_connection
import modules.movimientos
from modules.produccion import TIPO_COMPRA

def registrar_compra(componente_id, cantidad, referencia=None):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT cantidad_actual 
            FROM Inventario 
            WHERE componente_id = ?
        """, (componente_id,))
        
        resultado = cursor.fetchone()

        if resultado:
            cursor.execute("""
                UPDATE Inventario
                SET cantidad_actual = cantidad_actual + ?
                WHERE componente_id = ?
            """, (cantidad, componente_id))
        else:
            cursor.execute("""
                INSERT INTO Inventario (componente_id, cantidad_actual)
                VALUES (?, ?)
            """, (componente_id, cantidad))

        cursor.execute("""
            INSERT INTO MovimientosInventario
            (componente_id, tipo, cantidad, referencia)
            VALUES (?, ?, ?, ?)
        """, (componente_id, TIPO_COMPRA, cantidad, referencia))

        conn.commit()

        return {
            "éxito": True,
            "mensaje": "Compra registrada correctamente",
            "componente_id": componente_id,
            "cantidad": cantidad
        }

    except Exception as e:
        conn.rollback()
        return {
            "éxito": False,
            "mensaje": str(e)
        }

    finally:
        conn.close()


def crear_orden_compra(cursor, sugerencias_compra):
    cursor.execute("""

    INSERT INTO OrdenesCompra (
        estado
    )

    VALUES ('PENDIENTE')

    """)

    orden_id = cursor.lastrowid

    for item in sugerencias_compra:

        # Obtener precio unitario del componente
        componente_id = item["componente_id"]

        cursor.execute("""

            SELECT costo_unitario

            FROM Componentes

            WHERE id = ?

        """, (componente_id,))

        precio_unitario = cursor.fetchone()["costo_unitario"]

        # Insertar detalle de la orden
        cursor.execute("""

            INSERT INTO OrdenCompraDetalle (

                orden_id,
                componente_id,
                cantidad,
                precio_unitario

            )

            VALUES (?, ?, ?, ?)

        """, (

            orden_id,
            componente_id,
            item["cantidad_a_comprar"],
            precio_unitario

        ))

    return {

        "éxito": True,

        "orden_id": orden_id,

        "mensaje":
            f"Orden de compra #{orden_id} creada"
    }

# 📦 Recibir Orden de Compra
def recibir_orden_compra(cursor, orden_id: int):

    # Obtener ID del tipo de movimiento COMPRA
    tipo_compra_id = modules.movimientos.obtener_tipo_movimiento_id(
        cursor,
        TIPO_COMPRA
    )

    # Verificar estado, que la orden exista y esté pendiente
    cursor.execute("""

        SELECT estado

        FROM OrdenesCompra

        WHERE id = ?

    """, (orden_id,))

    orden = cursor.fetchone()

    if not orden:

        return {
            "éxito": False,
            "mensaje": "Orden no encontrada"
        }

    if orden["estado"] == "RECIBIDA":

        return {
            "éxito": False,
            "mensaje": "La orden ya fue recibida"
        }

    # Leer detalles de la orden
    cursor.execute("""

        SELECT

            componente_id,
            cantidad

        FROM OrdenCompraDetalle

        WHERE orden_id = ?

    """, (orden_id,))

    items = cursor.fetchall()

    # Actualizar inventario
    for item in items:

        componente_id = item["componente_id"]
        cantidad = item["cantidad"]

        cursor.execute("""

            UPDATE Inventario

            SET cantidad_actual =
                cantidad_actual + ?

            WHERE componente_id = ?

        """, (

            cantidad,
            componente_id

        ))

        # Registrar movimiento
        cursor.execute("""

            INSERT INTO MovimientosInventario (

                componente_id,
                tipo_id,
                cantidad,
                referencia,
                motivo

            )

            VALUES (?, ?, ?, ?, ?)

        """, (

            componente_id,
            tipo_compra_id,
            cantidad,
            f"OC-{orden_id}",
            f"Recepción orden compra #{orden_id}"

        ))

    # Actualizar estado de la orden
    cursor.execute("""

        UPDATE OrdenesCompra

        SET estado = 'RECIBIDA'

        WHERE id = ?

    """, (orden_id,))

    return {

        "éxito": True,

        "mensaje":
            f"Orden #{orden_id} recibida correctamente"

    }

# 📦 Recibir Item de Orden de Compra
def recibir_item_orden(
    cursor,
    detalle_id,
    cantidad_recibir
):
    
    cursor.execute("""

    SELECT

        orden_id,
        componente_id,
        cantidad,
        cantidad_recibida

    FROM OrdenCompraDetalle

    WHERE id = ?

    """, (detalle_id,))

    detalle = cursor.fetchone()

    if not detalle:

        return {

            "éxito": False,
            "mensaje": "Detalle no encontrado"

        }
    
    orden_id = detalle["orden_id"]

    componente_id = detalle["componente_id"]

    cantidad_pedida = detalle["cantidad"]

    cantidad_recibida_actual = (
        detalle["cantidad_recibida"]
        )
    
    pendiente = (

    cantidad_pedida
    - cantidad_recibida_actual

    )

    if cantidad_recibir > pendiente:

        return {

            "éxito": False,

            "mensaje":
                f"Solo quedan {pendiente} pendientes"

        }
    
    tipo_compra_id = modules.movimientos.obtener_tipo_movimiento_id(
        cursor,
        "COMPRA"
    )

    # Actualizar cantidad_recibida en el detalle
    cursor.execute("""

        UPDATE OrdenCompraDetalle

        SET cantidad_recibida =
            cantidad_recibida + ?

        WHERE id = ?

    """, (

        cantidad_recibir,
        detalle_id

    ))
    
    # Actualizar inventario
    cursor.execute("""

        UPDATE Inventario

        SET cantidad_actual =
            cantidad_actual + ?

        WHERE componente_id = ?

    """, (

        cantidad_recibir,
        componente_id

    ))

    # Registrar movimiento COMPRA
    cursor.execute("""

        INSERT INTO MovimientosInventario (

            componente_id,
            tipo_id,
            cantidad,
            referencia,
            motivo

        )

        VALUES (?, ?, ?, ?, ?)

    """, (

        componente_id,

        tipo_compra_id,

        cantidad_recibir,

        f"OC-{orden_id}",

        f"Recepción parcial OC #{orden_id}"

    ))
    

    cursor.execute("""

        SELECT

            cantidad,
            cantidad_recibida

        FROM OrdenCompraDetalle

        WHERE orden_id = ?

    """, (orden_id,))

    detalles = cursor.fetchall()

    # Calcular estado de la orden
    todos_pendientes = True
    todos_recibidos = True

    for item in detalles:

        cantidad = item["cantidad"]
        recibida = item["cantidad_recibida"]

        if recibida > 0:
            todos_pendientes = False

        if recibida < cantidad:
            todos_recibidos = False

    # Determinar nuevo estado de la orden
    if todos_recibidos:

        nuevo_estado = "RECIBIDA"

    elif todos_pendientes:

        nuevo_estado = "PENDIENTE"

    else:

        nuevo_estado = "PARCIAL"

    # Actualizar estado de la orden
    cursor.execute("""

        UPDATE OrdenesCompra

        SET estado = ?

        WHERE id = ?

    """, (

        nuevo_estado,
        orden_id

    ))

    # Para pruebas, no actualizamos el inventario ni el estado de la orden, solo el detalle
    return {

        "éxito": True,

        "mensaje":
            f"Recibidas {cantidad_recibir} unidades",

        "estado_orden":
            nuevo_estado,

        "pendiente":
            pendiente - cantidad_recibir

    }