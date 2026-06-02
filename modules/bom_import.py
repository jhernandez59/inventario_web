import csv


def leer_csv_bom(ruta_csv):

    componentes = []

    with open(ruta_csv, newline='', encoding='utf-8') as archivo:

        lector = csv.DictReader(archivo)

        print("📋 Columnas CSV:")
        print(lector.fieldnames)

        for fila in lector:

            referencias = fila.get("Reference", "")

            # 🔥 calcular cantidad automáticamente
            # cantidad = len(referencias.split(","))
            cantidad = int(fila.get("Qty", 1))

            componentes.append({
                "referencia": referencias,
                "valor": fila.get("Value"),
                "footprint": fila.get("Footprint"),
                "cantidad": cantidad
            })

    return componentes

def agrupar_componentes(componentes):
    """
    Agrupa componentes repetidos sumando cantidades.
    """

    agrupados = {}

    for item in componentes:

        clave = (
            item["valor"],
            item["footprint"]
        )

        if clave not in agrupados:

            agrupados[clave] = {
                "valor": item["valor"],
                "footprint": item["footprint"],
                "cantidad": item["cantidad"],
                "referencias": item["referencia"]
            }

        else:

            agrupados[clave]["cantidad"] += item["cantidad"]

            agrupados[clave]["referencias"] += (
                "," + item["referencia"]
            )

    return list(agrupados.values())

def buscar_o_crear_componente(cursor, componente):
    """
    Busca un componente existente.
    Si no existe, lo crea.
    """

    valor = componente["valor"]
    footprint = componente["footprint"]

    # 🔍 buscar componente existente
    cursor.execute("""
        SELECT id
        FROM Componentes
        WHERE valor = ?
        AND footprint = ?
    """, (valor, footprint))

    resultado = cursor.fetchone()

    # ✅ ya existe
    if resultado:
        return resultado["id"]

    # ➕ crear nuevo componente
    cursor.execute("""
        INSERT INTO Componentes (
            valor,
            footprint
        )
        VALUES (?, ?)
    """, (valor, footprint))

    # 🆔 obtener ID nuevo
    componente_id = cursor.lastrowid

    # 📦 crear inventario inicial
    cursor.execute("""
        INSERT INTO Inventario (
            componente_id,
            cantidad_actual,
            stock_minimo
        )
        VALUES (?, ?, ?)
    """, (
        componente_id,
        0,
        0
    ))

    return componente_id

def crear_proyecto(cursor, nombre, version="v1.0"):
    """
    Crea un nuevo proyecto.
    """

    cursor.execute("""
        INSERT INTO Proyectos (
            nombre,
            version
        )
        VALUES (?, ?)
    """, (nombre, version))

    return cursor.lastrowid

def insertar_bom(
    cursor,
    proyecto_id,
    componente_id,
    cantidad,
    dnp=0
):
    """
    Inserta un componente en el BOM.
    """

    cursor.execute("""
        INSERT INTO BOM (
            proyecto_id,
            componente_id,
            cantidad_requerida,
            dnp
        )
        VALUES (?, ?, ?, ?)
    """, (
        proyecto_id,
        componente_id,
        cantidad,
        dnp
    ))