"""
Script de pruebas para la API de Inventario y Producción.
Ejecutar: python test_api.py
"""

import requests
import json
from time import sleep

BASE_URL = "http://localhost:5000"


def print_response(response, titulo=""):
    """Imprime la respuesta formateada"""
    print(f"\n{'='*60}")
    if titulo:
        print(f"✓ {titulo}")
    print(f"Status: {response.status_code}")
    print(json.dumps(response.json(), indent=2, ensure_ascii=False))
    print('='*60)


def test_obtener_bom():
    """Prueba obtener BOM"""
    print("\n[TEST 1] Obtener BOM del Proyecto 1")
    response = requests.get(f"{BASE_URL}/api/bom/1")
    print_response(response, "GET /api/bom/1")


def test_inventario_inicial():
    """Prueba obtener inventario inicial"""
    print("\n[TEST 2] Obtener estado inicial del inventario")
    response = requests.get(f"{BASE_URL}/api/inventario")
    print_response(response, "GET /api/inventario")


def test_validar_produccion_exito():
    """Prueba validar producción con stock suficiente"""
    print("\n[TEST 3] Validar producción con stock suficiente")
    response = requests.post(f"{BASE_URL}/api/validar-produccion", json={
        "proyecto_id": 1,
        "cantidad_producida": 3
    })
    print_response(response, "POST /api/validar-produccion (éxito esperado)")


def test_validar_produccion_fallo():
    """Prueba validar producción sin stock suficiente"""
    print("\n[TEST 4] Validar producción sin stock suficiente")
    response = requests.post(f"{BASE_URL}/api/validar-produccion", json={
        "proyecto_id": 1,
        "cantidad_producida": 1000  # Cantidad muy alta
    })
    print_response(response, "POST /api/validar-produccion (fallo esperado)")


def test_procesar_produccion():
    """Prueba procesar una producción exitosa"""
    print("\n[TEST 5] Procesar producción exitosa")
    response = requests.post(f"{BASE_URL}/api/produccion", json={
        "proyecto_id": 1,
        "cantidad_producida": 2
    })
    print_response(response, "POST /api/produccion (exitosa)")
    return response.json().get('produccion_id') if response.json().get('éxito') else None


def test_inventario_despues():
    """Prueba obtener inventario después de la producción"""
    print("\n[TEST 6] Verificar inventario después de producción")
    response = requests.get(f"{BASE_URL}/api/inventario")
    print_response(response, "GET /api/inventario (después)")


def test_movimientos():
    """Prueba obtener historial de movimientos"""
    print("\n[TEST 7] Obtener historial de movimientos")
    response = requests.get(f"{BASE_URL}/api/movimientos?limite=10")
    print_response(response, "GET /api/movimientos")


def test_procesar_produccion_fallo():
    """Prueba procesar producción sin stock suficiente"""
    print("\n[TEST 8] Procesar producción sin stock suficiente (fallo)")
    response = requests.post(f"{BASE_URL}/api/produccion", json={
        "proyecto_id": 1,
        "cantidad_producida": 500
    })
    print_response(response, "POST /api/produccion (fallo esperado)")


def test_validar_json():
    """Prueba con JSON inválido"""
    print("\n[TEST 9] Validar manejo de JSON inválido")
    response = requests.post(f"{BASE_URL}/api/produccion", json={})
    print_response(response, "POST /api/produccion (JSON vacío)")


def test_inventario_material_especifico():
    """Prueba obtener inventario de un componente específico"""
    print("\n[TEST 10] Obtener inventario de componente específico")
    response = requests.get(f"{BASE_URL}/api/inventario?componente_id=1")
    print_response(response, "GET /api/inventario?componente_id=1")


def main():
    """Ejecuta todas las pruebas"""
    print("\n" + "="*60)
    print("PRUEBAS DE API - INVENTARIO Y PRODUCCIÓN")
    print("="*60)
    
    try:
        # Pruebas de lectura
        test_obtener_bom()
        test_inventario_inicial()
        test_inventario_material_especifico()
        
        # Pruebas de validación
        test_validar_produccion_exito()
        test_validar_produccion_fallo()
        
        # Pruebas de procesamiento
        produccion_id = test_procesar_produccion()
        test_inventario_despues()
        test_movimientos()
        
        # Pruebas de error
        test_procesar_produccion_fallo()
        test_validar_json()
        
        print("\n" + "="*60)
        print("✓ TODAS LAS PRUEBAS COMPLETADAS")
        print("="*60)
        
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: No se puede conectar a http://localhost:5000")
        print("Asegúrate de que Flask esté corriendo con: python app.py")
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")


if __name__ == "__main__":
    main()
