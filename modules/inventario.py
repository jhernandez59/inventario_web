from modules.database import get_connection
from modules.movimientos import obtener_tipo_movimiento_id

def obtener_estado_inventario(componente_id=None):
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        if componente_id:
            cursor.execute("""
                SELECT 
                    i.componente_id,
                    c.valor AS nombre,
                    i.cantidad_actual,
                    i.stock_minimo,
                    i.ubicacion
                FROM Inventario i
                LEFT JOIN Componentes c 
                    ON i.componente_id = c.id
                WHERE i.componente_id = ?
            """, (componente_id,))
        else:
            cursor.execute("""
                SELECT 
                    i.componente_id,
                    c.valor AS nombre,
                    i.cantidad_actual,
                    i.stock_minimo,
                    i.ubicacion
                FROM Inventario i
                LEFT JOIN Componentes c 
                    ON i.componente_id = c.id
            """)
        
        return [dict(row) for row in cursor.fetchall()]
    
    finally:
        conn.close()

# Registrar un scrap de componentes
def registrar_scrap(
    cursor,
    componente_id,
    cantidad,
    motivo
):
    # Validar cantidad
    if cantidad <= 0:

        return {

            "éxito": False,

            "mensaje":
                "Cantidad inválida"

        }
    
    # Verificar stock actual
    cursor.execute("""

        SELECT cantidad_actual

        FROM Inventario

        WHERE componente_id = ?

    """, (componente_id,))

    inventario = cursor.fetchone()

    if not inventario:

        return {

            "éxito": False,

            "mensaje":
                "Componente no encontrado"

        }
    
    stock_actual = inventario["cantidad_actual"]

    if cantidad > stock_actual:

        return {

            "éxito": False,

            "mensaje":
                f"Stock insuficiente ({stock_actual})"

        }
    
    # Obtener ID del tipo de movimiento "SCRAP"
    tipo_scrap_id = obtener_tipo_movimiento_id(
    cursor,
    "SCRAP"
    )
    
    # Descontar del inventario
    cursor.execute("""

        UPDATE Inventario

        SET cantidad_actual =
            cantidad_actual - ?

        WHERE componente_id = ?

    """, (

        cantidad,
        componente_id

    ))

    # Registrar movimiento de scrap
    cursor.execute("""

        INSERT INTO MovimientosInventario (

            componente_id,
            tipo_id,
            cantidad,
            motivo

        )

        VALUES (?, ?, ?, ?)

    """, (

        componente_id,

        tipo_scrap_id,

        -cantidad,

        motivo

    ))

    
    return {

        "éxito": True,

        "mensaje":
            f"SCRAP registrado ({cantidad})"

    }