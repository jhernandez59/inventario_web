from modules.database import get_connection

def obtener_proyectos():

    conn = get_connection()
    cursor = conn.cursor()

    try:

        cursor.execute("""
            SELECT id, nombre, version
            FROM Proyectos
            ORDER BY nombre
        """)

        return [dict(row) for row in cursor.fetchall()]

    finally:
        conn.close()