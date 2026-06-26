from datetime import datetime
from typing import List, Dict, Tuple
from modules.database import get_connection
from modules.equivalencias import obtener_equivalentes
from modules.movimientos import obtener_tipo_movimiento_id

TIPO_COMPRA = "COMPRA"
TIPO_CONSUMO = "CONSUMO"
TIPO_ROLLBACK = "ROLLBACK"
TIPO_SCRAP = "SCRAP"
TIPO_AJUSTE = "AJUSTE"

def leer_bom(cursor, proyecto_id: int) -> List[Dict]:
    """
    Lee el BOM (Bill of Materials) para un proyecto específico.
    
    Args:
        proyecto_id: ID del proyecto/producto
        
    Returns:
        Lista de diccionarios con los materiales del BOM
    """
    
    cursor.execute("""
        SELECT 
            componente_id,
            cantidad_requerida
        FROM BOM
        WHERE proyecto_id = ?
    """, (proyecto_id,))
    
    bom = [dict(row) for row in cursor.fetchall()]
    return bom


def procesar_produccion(proyecto_id: int, cantidad: int) -> Dict:

    conn = get_connection()

    cursor = conn.cursor()

    try:

        resultado = ejecutar_produccion(
            cursor,
            proyecto_id,
            cantidad
        )

        conn.commit()
        print("🔥 COMMIT OK")

        return resultado

    except Exception as e:

        conn.rollback()

        print("💥 ERROR PRODUCCION:")
        print(e)

        raise

        return {
            "éxito": False,
            "mensaje": str(e)
        }

    finally:

        conn.close()

def simular_produccion(cursor, proyecto_id: int, cantidad: int):
    bom = leer_bom(cursor, proyecto_id)

    if not bom:
        return {
            "éxito": False,
            "mensaje": f"No se encontró BOM para proyecto {proyecto_id}"
        }

    detalle = []
    plan_consumo = []
    maximos = []

    # Debug print
    print("🔥 BOM:")
    print(bom)


    for material in bom:
        componente_id = material['componente_id']
        cantidad_requerida = material['cantidad_requerida']

        cursor.execute("""
            SELECT
                i.cantidad_actual,
                c.valor as nombre,
                c.multiplo_compra,
                c.compra_minima
            FROM Inventario i
            LEFT JOIN Componentes c ON i.componente_id = c.id
            WHERE i.componente_id = ?
        """, (componente_id,))

        row = cursor.fetchone()

        if not row:
            return {
                "éxito": False,
                "mensaje": f"Componente {componente_id} no existe en inventario"
            }

        disponible = row["cantidad_actual"]
        stock_total = disponible
        nombre = row["nombre"] or f"ID {componente_id}"
        

        

        necesario = cantidad_requerida * cantidad
        cantidad_restante = necesario

        usar_original = min(
            disponible,
            cantidad_restante
        )

        if usar_original > 0:

            plan_consumo.append({

                "componente_id": componente_id,

                "nombre": nombre,

                "cantidad": usar_original
            })

            cantidad_restante -= usar_original


        factor_seguridad = 1.1  # 10% extra

        #faltante = max(0, int((necesario * factor_seguridad) - disponible))
        faltante = max(
            0,
            int(
                (necesario * factor_seguridad) - stock_total
            )
        )

        equivalentes_disponibles = []
        equivalentes = []

        # 🔍 buscar equivalentes
        if faltante > 0:
            equivalentes = obtener_equivalentes(material["componente_id"])

        for eq in equivalentes:

            cursor.execute("""

                SELECT cantidad_actual
                FROM Inventario
                WHERE componente_id = ?

            """, (eq["id"],))

            inventario_eq = cursor.fetchone()

            if inventario_eq:

                stock_eq = inventario_eq["cantidad_actual"]

                # equivalentes que tengan stock disponible
                if stock_eq > 0:
                    stock_total += stock_eq

                    if cantidad_restante > 0:

                        usar_eq = min(
                            stock_eq,
                            cantidad_restante
                        )

                        if usar_eq > 0:

                            plan_consumo.append({

                                "componente_id": eq["id"],

                                "nombre": eq["valor"],

                                "cantidad": usar_eq
                            })

                            cantidad_restante -= usar_eq

                    cantidad_utilizable = min(stock_eq, faltante)

                    equivalentes_disponibles.append({
                        "id": eq["id"],
                        "nombre": eq["valor"],
                        "stock": stock_eq,
                        "puede_cubrir": cantidad_utilizable,
                        "sustitucion_sugerida": cantidad_utilizable > 0
                    })

        faltante_real = faltante

        # 🔥 descontar cobertura equivalentes
        for eq in equivalentes_disponibles:
            faltante_real -= eq["puede_cubrir"]

        faltante_real = max(0, faltante_real)

        multiplo_compra = row["multiplo_compra"] or 1
        compra_minima = row["compra_minima"] or 1

        cantidad_compra = faltante_real

        # 🔥 aplicar minimo
        if cantidad_compra > 0:
            cantidad_compra =  max(
                    cantidad_compra,
                    compra_minima
                )
            
        # 🔥 aplicar múltiplo
        if cantidad_compra % multiplo_compra != 0:

            cantidad_compra = (
                (
                    cantidad_compra // multiplo_compra
                ) + 1
            ) * multiplo_compra            
                    

        # 🔥 cuánto se puede producir con ESTE componente
        # max_producible = disponible // cantidad_requerida if cantidad_requerida > 0 else 0
        max_producible = (

            stock_total // cantidad_requerida

            if cantidad_requerida > 0

            else 0
        )
        maximos.append(max_producible)

        detalle.append({
            "componente_id": componente_id,
            "nombre": nombre,
            "disponible": disponible,
            "necesario": necesario,
            "faltante": faltante_real,
            "sugerencia_compra": cantidad_compra,
            "max_producible": max_producible,
            "equivalentes": equivalentes_disponibles
        })
        

    maximo_total = min(maximos) if maximos else 0
    puede_producir = all(

        item["faltante"] == 0

        for item in detalle
    )

    sugerencias = [
        {
            "componente_id": d["componente_id"],
            "nombre": d["nombre"],
            "cantidad_a_comprar": d["sugerencia_compra"]
        }
        for d in detalle if d["sugerencia_compra"] > 0
    ]

    hay_equivalentes = any(

        len(item["equivalentes"]) > 0

        for item in detalle
    )
    
    mensaje = "Simulación completada"
    
    # debug print
    print("🔥 PUEDE PRODUCIR:")
    print(puede_producir)

    # Costos
    costos = calcular_costo_estimado(

        cursor,

        plan_consumo,

        cantidad

    )




    return {
        "éxito": True,
        "puede_producir": puede_producir,
        "cantidad": cantidad,
        "maximo_producible": maximo_total,

        "mensaje": mensaje +
            (
                " ⚡ Hay equivalentes disponibles"
                if hay_equivalentes
                else ""
            ),

        "detalle": detalle,
        "sugerencias_compra": sugerencias,
        "plan_consumo": plan_consumo, 

        "costo_estimado":
        costos["costo_total"],

        "costo_unitario_estimado":
            costos["costo_unitario"]
    }

def ejecutar_produccion(cursor, proyecto_id: int, cantidad: int):
    print("🔥 ejecutar_produccion INICIADA")

    # Simular producción para validar y obtener plan de consumo
    resultado_simulacion = simular_produccion(
    cursor,
    proyecto_id,
    cantidad
)

    if not resultado_simulacion["éxito"]:
        return resultado_simulacion

    if not resultado_simulacion["puede_producir"]:
        return {
            "éxito": False,
            "mensaje": "No se puede producir la cantidad solicitada. " + resultado_simulacion["mensaje"],
            "detalle": resultado_simulacion["detalle"]
        }

    tipo_consumo_id = obtener_tipo_movimiento_id(
        cursor,
        "CONSUMO"
    )

    fecha_actual = datetime.now().isoformat()

    # Aquí iría la lógica para descontar inventario y registrar la producción
    
    # 📦 obtener plan de consumo
    plan_consumo = resultado_simulacion["plan_consumo"]

    # si existe stock original → consume original
    # si falta original → consume equivalente
    # si mezcla ambos → consume ambos

    # 🔥 descontar inventario
    for item in plan_consumo:

        componente_id = item["componente_id"]
        cantidad_consumida = item["cantidad"]

        cursor.execute("""

            UPDATE Inventario

            SET cantidad_actual =
                cantidad_actual - ?

            WHERE componente_id = ?

        """, (
            cantidad_consumida,
            componente_id
        ))

    # registrar producción
    print("🔥 INSERTANDO PRODUCCION")
    cursor.execute("""

        INSERT INTO Produccion (
            proyecto_id,
            cantidad,
            fecha
        )

        VALUES (?, ?, ?)

    """, (
        proyecto_id,
        cantidad,
        fecha_actual
    ))
    print("🔥 PRODUCCION INSERTADA")

    produccion_id = cursor.lastrowid
    
    # registrar consumo de componentes (plan_consumo)
    for item in resultado_simulacion["plan_consumo"]:

        # Leer costo unitario del componente
        cursor.execute("""

            SELECT costo_unitario

            FROM Componentes

            WHERE id = ?

        """, (

            item["componente_id"],

        ))

        componente = cursor.fetchone()

        costo_unitario = 0

        if componente:

            costo_unitario = (
                componente["costo_unitario"]
                or 0
            )

        cursor.execute("""

            INSERT INTO ConsumoProduccion (

                produccion_id,
                componente_id,
                cantidad, 
                costo_unitario

            )

            VALUES (?, ?, ?, ?)

        """, (

        produccion_id,
        item["componente_id"],
        item["cantidad"],
        costo_unitario

    ))



    # registrar movimientos inventario
    for item in plan_consumo:

        cursor.execute("""

            INSERT INTO MovimientosInventario (

                componente_id,
                tipo_id,
                cantidad,
                fecha,
                referencia,
                motivo

            )

            VALUES (?, ?, ?, ?, ?, ?)

        """, (

            item["componente_id"],

            tipo_consumo_id,

            -item["cantidad"],

            fecha_actual,

            f"PROD-{produccion_id}",

            f"Consumo por producción proyecto {proyecto_id}"

        ))

    # confirmar cambios
    #cursor.connection.commit()

    return {
        "éxito": True,
        "mensaje": "Producción ejecutada exitosamente",
        "detalle": resultado_simulacion["detalle"],
        "plan_consumo": plan_consumo
    }


def rollback_produccion(cursor, produccion_id: int):

    tipo_rollback_id = obtener_tipo_movimiento_id(
        cursor,
        "ROLLBACK"
    )
    
    # 🔍 verificar producción
    cursor.execute("""

        SELECT estado
        FROM Produccion
        WHERE id = ?

    """, (produccion_id,))

    produccion = cursor.fetchone()

    if not produccion:

        return {
            "éxito": False,
            "mensaje": "Producción no encontrada"
        }

    # 🚫 evitar rollback doble
    if produccion["estado"] == "CANCELADA":

        return {
            "éxito": False,
            "mensaje": "La producción ya fue cancelada"
        }

    # 📦 leer consumo histórico
    cursor.execute("""

        SELECT
            componente_id,
            cantidad
        FROM ConsumoProduccion
        WHERE produccion_id = ?

    """, (produccion_id,))

    consumos = cursor.fetchall()

    # 🔄 revertir consumo (devolver inventario)
    for item in consumos:

        componente_id = item["componente_id"]
        cantidad = item["cantidad"]

        # devolver stock
        cursor.execute("""

            UPDATE Inventario

            SET cantidad_actual =
                cantidad_actual + ?

            WHERE componente_id = ?

        """, (

            cantidad,
            componente_id

        ))

        # registrar movimiento rollback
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

            tipo_rollback_id,

            cantidad,

            f"PROD-{produccion_id}",

            f"Rollback producción #{produccion_id}"

        ))
    
    # registrar cancelación de producción
    cursor.execute("""
        UPDATE Produccion
        SET estado = 'CANCELADA'
        WHERE id = ?
    """, (produccion_id,))

    # returnar resultado
    return {

        "éxito": True,

        "mensaje":
            f"Producción {produccion_id} revertida correctamente"
    }

# Función para registrar el costo de un producto terminado
def obtener_costo_produccion(
    cursor,
    produccion_id
):

    cursor.execute("""

        SELECT

            SUM(
                cantidad * costo_unitario
            ) AS costo_total

        FROM ConsumoProduccion

        WHERE produccion_id = ?

    """, (produccion_id,))

    resultado = cursor.fetchone()

    costo_total = (
        resultado["costo_total"]
        or 0
    )

    cursor.execute("""

        SELECT cantidad

        FROM Produccion

        WHERE id = ?

    """, (produccion_id,))

    produccion = cursor.fetchone()

    if not produccion:

        return {

            "éxito": False,

            "mensaje":
                "Producción no encontrada"

        }

    cantidad_producida = (
        produccion["cantidad"]
    )

    costo_unitario = 0

    if cantidad_producida > 0:

        costo_unitario = (

            costo_total /

            cantidad_producida

        )

    return {

        "éxito": True,

        "costo_total":
            round(costo_total, 2),

        "costo_unitario":
            round(costo_unitario, 2)

    }

# Función para obtener detalle de costos por componente en una producción
def obtener_detalle_costos_produccion(
    cursor,
    produccion_id
):

    cursor.execute("""
    
        SELECT

            cp.componente_id,

            c.valor AS componente,

            cp.cantidad,

            cp.costo_unitario,

            (
                cp.cantidad *
                cp.costo_unitario
            ) AS subtotal

        FROM ConsumoProduccion cp

        LEFT JOIN Componentes c
        ON cp.componente_id = c.id

        WHERE cp.produccion_id = ?

        ORDER BY subtotal DESC

    """, (

        produccion_id,

    ))

    return [

        dict(row)

        for row in cursor.fetchall()

    ]

# Función para calcular costo estimado de producción antes de ejecutarla
def calcular_costo_estimado(
    cursor,
    plan_consumo,
    cantidad_producir
):

    costo_total = 0

    for item in plan_consumo:

        cursor.execute("""

            SELECT costo_unitario

            FROM Componentes

            WHERE id = ?

        """, (

            item["componente_id"],

        ))

        componente = cursor.fetchone()

        if not componente:

            continue

        costo_total += (

            item["cantidad"]

            *

            (componente["costo_unitario"] or 0)

        )

    costo_unitario = 0

    if cantidad_producir > 0:

        costo_unitario = (

            costo_total /

            cantidad_producir

        )

    return {

        "costo_total":
            round(costo_total, 2),

        "costo_unitario":
            round(costo_unitario, 2)

    }    

def obtener_costos_por_proyecto(cursor):
    # producciones y unidades que tiene cada proyecto
    cursor.execute("""
        SELECT

            p.proyecto_id,

            pr.nombre AS proyecto,

            COUNT(*) AS producciones,

            SUM(p.cantidad) AS unidades

        FROM Produccion p

        INNER JOIN Proyectos pr
            ON pr.id = p.proyecto_id

        WHERE p.estado = 'COMPLETADA'

        GROUP BY

            p.proyecto_id,

            pr.nombre

        ORDER BY pr.nombre
    """)

    proyectos = [

        dict(row)

        for row in cursor.fetchall()

    ]

    for proyecto in proyectos:
        # calcular costo total de producción para cada proyecto
        cursor.execute("""

            SELECT

                SUM(
                    cp.cantidad *
                    cp.costo_unitario
                ) AS costo_total

            FROM Produccion p

            INNER JOIN ConsumoProduccion cp

                ON cp.produccion_id = p.id

            WHERE

                p.proyecto_id = ?

                AND

                p.estado = 'COMPLETADA'

        """, (

            proyecto["proyecto_id"],

        ))

        fila = cursor.fetchone()

        costo_total = 0

        if fila and fila["costo_total"]:

            costo_total = fila["costo_total"]

        proyecto["costo_total"] = round(

            costo_total,

            2

        )

        if proyecto["unidades"] > 0:

            proyecto["costo_promedio"] = round(

                costo_total /

                proyecto["unidades"],

                2

            )

        else:

            proyecto["costo_promedio"] = 0

    return proyectos

def obtener_producciones_proyecto(cursor, proyecto_id):

    cursor.execute("""

        SELECT

            p.id,

            p.proyecto_id,

            pr.nombre AS proyecto,

            p.fecha,

            p.cantidad,

            p.estado,

            COALESCE(

                SUM(

                    cp.cantidad *
                    cp.costo_unitario

                ),

                0

            ) AS costo_total

        FROM Produccion p

        INNER JOIN Proyectos pr

            ON pr.id = p.proyecto_id

        LEFT JOIN ConsumoProduccion cp

            ON cp.produccion_id = p.id

        WHERE

            p.proyecto_id = ?

            AND

            p.estado = 'COMPLETADA'

        GROUP BY

            p.id,

            p.proyecto_id,

            pr.nombre,

            p.fecha,

            p.cantidad,

            p.estado

        ORDER BY

            p.fecha DESC

    """, (

        proyecto_id,

    ))

    producciones = []

    for row in cursor.fetchall():

        item = dict(row)

        item["costo_unitario"] = round(

            item["costo_total"] / item["cantidad"],

            2

        ) if item["cantidad"] > 0 else 0

        producciones.append(item)

    return producciones