from modules.database import get_connection


def sincronizar_inventario():

    conn = get_connection()
    cursor = conn.cursor()

    try:

        # 🔍 detectar componentes huérfanos
        cursor.execute("""

            SELECT
                c.id,
                c.valor

            FROM Componentes c

            LEFT JOIN Inventario i
            ON c.id = i.componente_id

            WHERE i.componente_id IS NULL

        """)

        faltantes = cursor.fetchall()

        agregados = []

        # 📦 crear inventario faltante
        for item in faltantes:

            cursor.execute("""

                INSERT INTO Inventario (
                    componente_id,
                    cantidad_actual,
                    stock_minimo
                )
                VALUES (?, ?, ?)

            """, (
                item["id"],
                0,
                0
            ))

            agregados.append({
                "id": item["id"],
                "nombre": item["valor"]
            })

        conn.commit()

        return {
            "éxito": True,
            "cantidad": len(agregados),
            "componentes": agregados
        }

    finally:
        conn.close()