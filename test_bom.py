from modules.bom_import import (
    leer_csv_bom,
    agrupar_componentes,
    buscar_o_crear_componente,
    crear_proyecto,
    insertar_bom
)

from modules.database import get_connection


# 📥 leer BOM
datos = leer_csv_bom("bom.csv")

# 📦 agrupar componentes
agrupados = agrupar_componentes(datos)

# 🔌 conexión DB
conn = get_connection()
cursor = conn.cursor()

# 🏭 crear proyecto
proyecto_id = crear_proyecto(
    cursor,
    "ESP32 Monitor Ambiental",
    "v2.0"
)

print(f"\n🏭 Proyecto ID: {proyecto_id}\n")


# 📦 insertar componentes + BOM
for item in agrupados:

    componente_id = buscar_o_crear_componente(
        cursor,
        item
    )

    insertar_bom(
        cursor,
        proyecto_id,
        componente_id,
        item["cantidad"]
    )

    print(
        f"✅ BOM → {item['valor']} "
        f"x{item['cantidad']}"
    )

conn.commit()
conn.close()

print("\n🎉 BOM importado correctamente")