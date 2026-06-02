from modules.database import get_connection


def obtener_bom_proyecto(cursor, proyecto_id):

    cursor.execute("""

        SELECT
            c.valor,
            c.footprint,
            b.cantidad_requerida

        FROM BOM b

        LEFT JOIN Componentes c
        ON b.componente_id = c.id

        WHERE b.proyecto_id = ?

    """, (proyecto_id,))

    return cursor.fetchall()


def comparar_boms(proyecto_a, proyecto_b):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        bom_a = obtener_bom_proyecto(
            cursor,
            proyecto_a
        )

        bom_b = obtener_bom_proyecto(
            cursor,
            proyecto_b
        )

        # 🔄 convertir a diccionario
        dict_a = {
            item["valor"]: {
                "cantidad": item["cantidad_requerida"],
                "footprint": item["footprint"]
            }
            for item in bom_a
        }

        dict_b = {
            item["valor"]: {
                "cantidad": item["cantidad_requerida"],
                "footprint": item["footprint"]
            }
            for item in bom_b
        }

        agregados = []
        eliminados = []
        cambios = []

        # ➕ agregados
        for componente in dict_b:

            if componente not in dict_a:

                agregados.append({
                    "componente": componente,
                    "cantidad": dict_b[componente]["cantidad"],
                    "footprint": dict_b[componente]["footprint"]
                })

        # ➖ eliminados
        for componente in dict_a:

            if componente not in dict_b:

                eliminados.append({
                    "componente": componente,
                    "cantidad": dict_a[componente]["cantidad"],
                    "footprint": dict_a[componente]["footprint"]
                })

        # 🔄 cambios
        for componente in dict_a:

            if componente in dict_b:

                cantidad_a = dict_a[componente]["cantidad"]

                cantidad_b = dict_b[componente]["cantidad"]

                footprint_a = dict_a[componente]["footprint"]

                footprint_b = dict_b[componente]["footprint"]

                # cantidad cambió
                if cantidad_a != cantidad_b:

                    cambios.append({
                        "tipo": "cantidad",
                        "componente": componente,
                        "antes": cantidad_a,
                        "despues": cantidad_b
                    })

                # footprint cambió
                if footprint_a != footprint_b:

                    cambios.append({
                        "tipo": "footprint",
                        "componente": componente,
                        "antes": footprint_a,
                        "despues": footprint_b
                    })

        return {
            "éxito": True,
            "agregados": agregados,
            "eliminados": eliminados,
            "cambios": cambios
        }

    finally:
        conn.close()