"""
Script para inicializar la base de datos con las tablas necesarias.
Ejecutar una sola vez: python setup_database.py
"""

import sqlite3
from pathlib import Path

DB_PATH = 'database.db'


def crear_tablas():
    """Crea las tablas necesarias para el sistema de inventario"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Tabla de Componentes
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Inventario (
            componente_id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre_componente TEXT NOT NULL,
            descripcion TEXT,
            cantidad_actual INTEGER NOT NULL DEFAULT 0,
            cantidad_minima INTEGER DEFAULT 10,
            unidad_medida TEXT DEFAULT 'unidades',
            fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            fecha_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Tabla BOM (Bill of Materials)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS BOM (
            bom_id INTEGER PRIMARY KEY AUTOINCREMENT,
            proyecto_id INTEGER NOT NULL,
            componente_id INTEGER NOT NULL,
            cantidad_requerida REAL NOT NULL,
            fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (componente_id) REFERENCES Inventario(componente_id),
            FOREIGN KEY (proyecto_id) REFERENCES Produccion(proyecto_id)
        )
    """)
    
    # Tabla de Proyectos/Productos
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Produccion (
            produccion_id INTEGER PRIMARY KEY AUTOINCREMENT,
            proyecto_id INTEGER NOT NULL,
            cantidad_producida INTEGER NOT NULL,
            fecha_produccion TIMESTAMP NOT NULL,
            estado TEXT DEFAULT 'completada',
            notas TEXT,
            fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Tabla de Movimientos de Inventario
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS MovimientosInventario (
            movimiento_id INTEGER PRIMARY KEY AUTOINCREMENT,
            componente_id INTEGER NOT NULL,
            tipo_movimiento TEXT NOT NULL,
            cantidad REAL NOT NULL,
            fecha_movimiento TIMESTAMP NOT NULL,
            referencia_tipo TEXT,
            referencia_id INTEGER,
            notas TEXT,
            fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (componente_id) REFERENCES Inventario(componente_id)
        )
    """)
    
    conn.commit()
    conn.close()
    print("✓ Tablas creadas exitosamente")


def insertar_datos_ejemplo():
    """Inserta datos de ejemplo para pruebas"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Insertar materiales
    materiales = [
        ('Placa Base', 'Componente electrónico', 100, 'unidades'),
        ('Resistencia 1k', 'Componente electrónico', 500, 'unidades'),
        ('Condensador 10uF', 'Componente electrónico', 300, 'unidades'),
        ('Cable USB', 'Accesorio', 50, 'unidades'),
    ]
    
    for nombre, desc, cantidad, unidad in materiales:
        cursor.execute("""
            INSERT OR IGNORE INTO Inventario (nombre_componente, descripcion, cantidad_disponible, unidad_medida)
            VALUES (?, ?, ?, ?)
        """, (nombre, desc, cantidad, unidad))
    
    conn.commit()
    
    # Obtener IDs de componentes
    cursor.execute("SELECT componente_id FROM Inventario LIMIT 4")
    componente_ids = [row[0] for row in cursor.fetchall()]
    
    if len(componente_ids) >= 4:
        # Insertar BOM para proyecto 1
        bom_items = [
            (1, componente_ids[0], 1),    # Placa Base: 1 unidad
            (1, componente_ids[1], 10),   # Resistencias: 10 unidades
            (1, componente_ids[2], 5),    # Condensadores: 5 unidades
            (1, componente_ids[3], 2),    # Cables: 2 unidades
        ]
        
        for proyecto_id, comp_id, cantidad in bom_items:
            cursor.execute("""
                INSERT OR IGNORE INTO BOM (proyecto_id, componente_id, cantidad_requerida)
                VALUES (?, ?, ?)
            """, (proyecto_id, comp_id, cantidad))
    
    conn.commit()
    conn.close()
    print("✓ Datos de ejemplo insertados")


if __name__ == "__main__":
    # Verificar si la BD ya existe
    if Path(DB_PATH).exists():
        print(f"La base de datos '{DB_PATH}' ya existe.")
        respuesta = input("¿Deseas recrearla? (s/n): ").lower()
        if respuesta == 's':
            Path(DB_PATH).unlink()
        else:
            print("Abortado.")
            exit(1)
    
    crear_tablas()
    insertar_datos_ejemplo()
    print(f"\n✓ Base de datos '{DB_PATH}' configurada correctamente")
    print("\nEjemplos de uso:")
    print("1. POST /api/produccion")
    print("   {'proyecto_id': 1, 'cantidad_producida': 5}")
    print("2. GET /api/inventario")
    print("3. GET /api/movimientos?limite=50")
