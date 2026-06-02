# Arquitectura del Sistema

## Descripción General

Sistema de gestión de inventario y producción para proyectos electrónicos.

El sistema permite:

- Importar BOM desde KiCad
- Gestionar inventario
- Simular producción
- Utilizar componentes equivalentes
- Ejecutar producción
- Revertir producción (rollback)
- Generar órdenes de compra
- Recibir órdenes de compra

---

# Tecnologías

## Backend

- Python
- Flask
- SQLite

## Frontend

- HTML
- CSS
- JavaScript Vanilla

---

# Estructura General

inventario_web/

├── app.py
├── modules/
├── static/
├── templates/
├── docs/
└── database.db

---

# Responsabilidades

## app.py

Contiene:

- endpoints Flask
- conexión frontend/backend
- manejo HTTP/API

No debería contener lógica compleja de negocio.

---

## modules/

Contiene la lógica principal del sistema.

### produccion.py

Responsable de:

- simulación de producción
- ejecución producción
- rollback producción
- plan de consumo

---

### compras.py

Responsable de:

- crear órdenes de compra
- recibir órdenes de compra

---

### database.py

Responsable de:

- conexión SQLite
- configuración foreign keys

---

# Filosofía actual

La lógica principal se ejecuta en Python y NO en triggers SQLite.

Esto facilita:

- debugging
- mantenimiento
- trazabilidad
- evolución futura

---

# Flujo General

Simulación
↓
Producción
↓
Consumo Inventario
↓
Movimientos Inventario
↓
Rollback / Compras

---

# Objetivos futuros

- Dashboard
- Costos producción
- Recepción parcial compras
- Exportar PDF
- Trazabilidad lotes
- Variantes BOM
  