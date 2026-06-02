import sqlite3

DB_PATH = "/home/jose/Documents/inventario_web/modules/database.db"

def get_connection():
    """Obtiene una conexión a la base de datos SQLite"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    # 🔥 activar foreign keys
    conn.execute("PRAGMA foreign_keys = ON")
    return conn