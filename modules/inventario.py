from modules.database import get_connection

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