import os
import sqlite3
from typing import Dict, List, Tuple
from datetime import datetime
from modules.database import get_connection

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'database.db')


def leer_bom(proyecto_id: int) -> List[Dict]:
    """
    Lee el BOM (Bill of Materials) para un proyecto específico.
    
    Args:
        proyecto_id: ID del proyecto/producto
        
    Returns:
        Lista de diccionarios con los materiales del BOM
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT 
                componente_id,
                cantidad_requerida
            FROM BOM
            WHERE proyecto_id = ?
        """, (proyecto_id,))
        
        bom = [dict(row) for row in cursor.fetchall()]
        return bom
    finally:
        conn.close()


def validar_stock_disponible(bom: List[Dict], cantidad_producida: int) -> Tuple[bool, str, Dict]:
    """
    Valida si hay suficiente stock para la producción.
    
    Args:
        bom: Lista de materiales del BOM
        cantidad_producida: Cantidad a producir
        
    Returns:
        Tupla (es_válido, mensaje_error, materiales_insuficientes)
    """
    conn = get_connection()
    cursor = conn.cursor()
    materiales_insuficientes = {}
    
    try:
        for material in bom:
            componente_id = material['componente_id']
            cantidad_necesaria = material['cantidad_requerida'] * cantidad_producida
            
            # Obtener stock actual
            cursor.execute("""
                SELECT cantidad_actual
                FROM Inventario
                WHERE componente_id = ?
            """, (componente_id,))
            
            result = cursor.fetchone()
            
            if not result:
                return False, f"Componente {componente_id} no encontrado en inventario", {}
            
            cantidad_disponible = result[0]
            
            if cantidad_disponible < cantidad_necesaria:
                materiales_insuficientes[componente_id] = {
                    'disponible': cantidad_disponible,
                    'necesaria': cantidad_necesaria,
                    'diferencia': cantidad_necesaria - cantidad_disponible
                }
        
        if materiales_insuficientes:
            mensaje = f"Stock insuficiente para {len(materiales_insuficientes)} material(es)"
            return False, mensaje, materiales_insuficientes
        
        return True, "", {}
        
    finally:
        conn.close()


def procesar_produccion(proyecto_id: int, cantidad_producida: int) -> Dict:
    """
    Procesa la producción completa con validaciones y transacciones.
    
    Pasos:
    1. Lee el BOM
    2. Valida stock disponible
    3. Descuenta del inventario
    4. Registra movimientos de inventario
    5. Registra en tabla de Producción
    
    Args:
        proyecto_id: ID del proyecto/producto
        cantidad_producida: Cantidad a producir
        
    Returns:
        Diccionario con resultado {'éxito': bool, 'mensaje': str, 'produccion_id': int o None}
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # Leer BOM
        bom = leer_bom(proyecto_id)
        
        if not bom:
            return {
                'éxito': False,
                'mensaje': f'No se encontró BOM para proyecto {proyecto_id}',
                'produccion_id': None
            }
        
        # Validar stock
        es_válido, mensaje_error, materiales_insuficientes = validar_stock_disponible(
            bom, 
            cantidad_producida
        )
        
        if not es_válido:
            return {
                'éxito': False,
                'mensaje': mensaje_error,
                'produccion_id': None,
                'detalles': materiales_insuficientes
            }
        
        # Iniciar transacción
        conn.execute("BEGIN TRANSACTION")
        
        try:
            fecha_produccion = datetime.now().isoformat()
            
            # 1. Registrar en tabla Producción
            cursor.execute("""
                INSERT INTO Produccion (proyecto_id, cantidad_producida, fecha_produccion, estado)
                VALUES (?, ?, ?, ?)
            """, (proyecto_id, cantidad_producida, fecha_produccion, 'completada'))
            
            produccion_id = cursor.lastrowid
            
            # 2. Descontar inventario e insertar movimientos
            for material in bom:
                componente_id = material['componente_id']
                cantidad_necesaria = material['cantidad_requerida'] * cantidad_producida
                
                # Descontar del inventario
                cursor.execute("""
                    UPDATE Inventario
                    SET cantidad_actual = cantidad_actual - ?
                    WHERE componente_id = ?
                """, (cantidad_necesaria, componente_id))
                
                # Registrar movimiento de inventario
                cursor.execute("""
                    INSERT INTO MovimientosInventario 
                    (componente_id, tipo_movimiento, cantidad, fecha_movimiento, referencia_id, referencia_tipo)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    componente_id,
                    'salida',
                    cantidad_necesaria,
                    fecha_produccion,
                    produccion_id,
                    'produccion'
                ))
            
            # Confirmar transacción
            conn.commit()
            
            return {
                'éxito': True,
                'mensaje': f'Producción {produccion_id} registrada exitosamente',
                'produccion_id': produccion_id,
                'cantidad_producida': cantidad_producida,
                'materiales_utilizados': len(bom)
            }
            
        except Exception as e:
            # Revertir en caso de error
            conn.rollback()
            return {
                'éxito': False,
                'mensaje': f'Error durante el procesamiento: {str(e)}',
                'produccion_id': None
            }
    
    finally:
        conn.close()


def obtener_estado_inventario(componente_id: int = None) -> List[Dict]:
    """
    Obtiene el estado actual del inventario.
    
    Args:
        componente_id: ID opcional del componente para filtrar
        
    Returns:
        Lista de diccionarios con el inventario
    """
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
        
        inventario = [dict(row) for row in cursor.fetchall()]
        return inventario
    finally:
        conn.close()


def obtener_historial_movimientos(componente_id: int = None, limite: int = 100):
    """
    Obtiene el historial de movimientos del inventario.
    
    Args:
        componente_id: ID opcional del componente para filtrar
        limite: Número máximo de registros a retornar
        
    Returns:
        Lista de diccionarios con los movimientos
    """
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
        
        movimientos = [dict(row) for row in cursor.fetchall()]
        return movimientos

    finally:
        conn.close()

def registrar_compra(componente_id: int, cantidad: int) -> Dict:
    """
    Registra una compra en el inventario con transacción.
    
    Si el componente no existe en Inventario, lo crea.
    
    Args:
        componente_id: ID del componente
        cantidad: Cantidad comprada
        
    Returns:
        Diccionario con resultado {'éxito': bool, 'mensaje': str, 'movimiento_id': int o None}
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # Iniciar transacción
        conn.execute("BEGIN TRANSACTION")
        
        try:
            fecha_movimiento = datetime.now().isoformat()
            
            # 1. Verificar si el componente existe
            cursor.execute("""
                SELECT componente_id, cantidad_actual
                FROM Inventario
                WHERE componente_id = ?
            """, (componente_id,))
            
            resultado = cursor.fetchone()
            
            if resultado:
                # Componente existe: actualizar cantidad
                cursor.execute("""
                    UPDATE Inventario
                    SET cantidad_actual = cantidad_actual + ?
                    WHERE componente_id = ?
                """, (cantidad, componente_id))
            else:
                # Componente no existe: crearlo
                cursor.execute("""
                    INSERT INTO Inventario 
                    (componente_id, nombre_componente, cantidad_actual)
                    VALUES (?, ?, ?)
                """, (componente_id, f'Componente {componente_id}', cantidad))
            
            # 🔍 DEBUG: verificar el valor inmediatamente después
            cursor.execute("SELECT * FROM Inventario WHERE componente_id = ?", (componente_id,))
            print("🔥 DB dice:", dict(cursor.fetchone()))

            # 2. Registrar movimiento en MovimientosInventario
            cursor.execute("""
                INSERT INTO MovimientosInventario 
                (componente_id, tipo, cantidad, fecha)
                VALUES (?, ?, ?, datetime('now'))
            """, (componente_id, 'COMPRA', cantidad))
            
            movimiento_id = cursor.lastrowid
            
            # Debug: Imprimir detalles del movimiento registrado
            print("Filas afectadas:", cursor.rowcount)
            print(type(componente_id), type(cantidad))
            print("➡️ Antes del commit")

            # Confirmar transacción
            conn.commit()
            print("✅ Después del commit")

            return {
                'éxito': True,
                'mensaje': f'Compra registrada exitosamente',
                'movimiento_id': movimiento_id,
                'tipo': 'COMPRA',
                'componente_id': componente_id,
                'cantidad': cantidad
            }
            
        except Exception as e:
            # Revertir en caso de error
            conn.rollback()
            return {
                'éxito': False,
                'mensaje': f'Error durante el registro: {str(e)}',
                'tipo': None
            }
    
    finally:
        conn.close()
