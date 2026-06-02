from modules.database import get_connection


def obtener_equivalentes(componente_id):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        cursor.execute("""

            SELECT
                c.id,
                c.valor

            FROM Equivalencias e

            LEFT JOIN Componentes c
            ON e.equivalente_id = c.id

            WHERE e.componente_id = ?

        """, (componente_id,))

        return [dict(row)
                for row in cursor.fetchall()]

    finally:
        conn.close()