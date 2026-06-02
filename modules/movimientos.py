from modules.database import get_connection

def obtener_historial_movimientos(componente_id=None, limite=100):
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        if componente_id:
            cursor.execute("""
                SELECT 
                    m.id,
                    m.componente_id,
                    c.valor AS nombre,
                    m.tipo,
                    m.cantidad,
                    m.fecha,
                    m.referencia
                FROM MovimientosInventario m
                LEFT JOIN Componentes c 
                    ON m.componente_id = c.id
                WHERE m.componente_id = ?
                ORDER BY m.fecha DESC
                LIMIT ?
            """, (componente_id, limite))
        else:
            cursor.execute("""
                SELECT 
                    m.id,
                    m.componente_id,
                    c.valor AS nombre,
                    m.tipo,
                    m.cantidad,
                    m.fecha,
                    m.referencia
                FROM MovimientosInventario m
                LEFT JOIN Componentes c 
                    ON m.componente_id = c.id
                ORDER BY m.fecha DESC
                LIMIT ?
            """, (limite,))
        
        return [dict(row) for row in cursor.fetchall()]
    
    finally:
        conn.close()

# Función auxiliar para obtener el ID de un tipo de movimiento por su nombre
# Esto es útil para registrar movimientos con el tipo correcto (COMPRA, USO, AJUSTE, etc.)
def obtener_tipo_movimiento_id(
    cursor,
    nombre
):

    cursor.execute("""

        SELECT id

        FROM TiposMovimiento

        WHERE nombre = ?

    """, (nombre,))

    fila = cursor.fetchone()

    if not fila:
        raise Exception(
            f"Tipo movimiento no existe: {nombre}"
        )

    return fila["id"]