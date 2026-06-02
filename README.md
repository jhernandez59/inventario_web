# API de Inventario y Producción con Flask + SQLite

## Configuración Inicial

### 1. Instalar dependencias
```bash
pip install flask
```

### 2. Inicializar la base de datos
```bash
python setup_database.py
```

Esto creará:
- Tabla `Inventario`: materiales/productos
- Tabla `BOM`: especificaciones de producción
- Tabla `Produccion`: registro de producciones
- Tabla `MovimientosInventario`: historial de movimientos

### 3. Iniciar la aplicación
```bash
python app.py
```

---

## Endpoints de la API

### 1. **POST /api/produccion** - Procesar Producción
Crea una orden de producción, valida stock y descuenta inventario.

**Request:**
```bash
curl -X POST http://localhost:5000/api/produccion \
  -H "Content-Type: application/json" \
  -d '{"proyecto_id": 1, "cantidad_producida": 5}'
```

**Response (Éxito):**
```json
{
  "éxito": true,
  "mensaje": "Producción 1 registrada exitosamente",
  "produccion_id": 1,
  "cantidad_producida": 5,
  "materiales_utilizados": 4
}
```

**Response (Error - Stock insuficiente):**
```json
{
  "éxito": false,
  "mensaje": "Stock insuficiente para 2 material(es)",
  "produccion_id": null,
  "detalles": {
    "1": {
      "disponible": 5,
      "necesaria": 20,
      "diferencia": 15
    }
  }
}
```

---

### 2. **GET /api/bom/{proyecto_id}** - Obtener BOM
Obtiene los materiales necesarios para un proyecto.

**Request:**
```bash
curl http://localhost:5000/api/bom/1
```

**Response:**
```json
{
  "proyecto_id": 1,
  "materiales": [
    {"material_id": 1, "cantidad_requerida": 1},
    {"material_id": 2, "cantidad_requerida": 10},
    {"material_id": 3, "cantidad_requerida": 5},
    {"material_id": 4, "cantidad_requerida": 2}
  ]
}
```

---

### 3. **POST /api/validar-produccion** - Validar sin Ejecutar
Valida si es posible realizar una producción sin ejecutarla.

**Request:**
```bash
curl -X POST http://localhost:5000/api/validar-produccion \
  -H "Content-Type: application/json" \
  -d '{"proyecto_id": 1, "cantidad_producida": 10}'
```

**Response:**
```json
{
  "válido": false,
  "mensaje": "Stock insuficiente para 1 material(es)",
  "detalles": {
    "4": {
      "disponible": 50,
      "necesaria": 100,
      "diferencia": 50
    }
  }
}
```

---

### 4. **GET /api/inventario** - Estado del Inventario
Obtiene el inventario completo o de un material específico.

**Request (Completo):**
```bash
curl http://localhost:5000/api/inventario
```

**Request (Por componente):**
```bash
curl http://localhost:5000/api/inventario?componente_id=1
```

**Response:**
```json
{
  "total_materiales": 4,
  "inventario": [
    {
      "componente_id": 1,
      "nombre_componente": "Placa Base",
      "cantidad_disponible": 95,
      "cantidad_minima": 10,
      "unidad_medida": "unidades"
    }
  ]
}
```

---

### 5. **GET /api/movimientos** - Historial de Movimientos
Obtiene el historial de movimientos del inventario.

**Request (Últimos 50):**
```bash
curl http://localhost:5000/api/movimientos?limite=50
```

**Request (De un componente):**
```bash
curl http://localhost:5000/api/movimientos?componente_id=1&limite=20
```

**Response:**
```json
{
  "total_movimientos": 5,
  "movimientos": [
    {
      "movimiento_id": 1,
      "componente_id": 1,
      "tipo_movimiento": "salida",
      "cantidad": 5,
      "fecha_movimiento": "2026-04-17T10:30:15.123456",
      "referencia_tipo": "produccion",
      "referencia_id": 1,
      "notas": null
    }
  ]
}
```

---

## Características Principales

### ✓ Transacciones Automáticas
- Todas las operaciones de producción usan `BEGIN TRANSACTION` y `COMMIT/ROLLBACK`
- Si algún paso falla, se revierte todo automáticamente

### ✓ Validaciones de Stock
- Verifica disponibilidad de cada material antes de producir
- Retorna detalles específicos de qué falta

### ✓ Trazabilidad Completa
- Registro de cada producción en `Produccion`
- Cada movimiento de inventario en `MovimientosInventario`
- Referencia cruzada entre producción y movimientos

### ✓ Manejo de Errores
- Validaciones en nivel de API
- Gestión de excepciones en BD
- Rollback automático en caso de fallo

---

## Estructura de la Base de Datos

```
Inventario
├── componente_id (PK)
├── nombre_componente
├── cantidad_disponible
├── cantidad_minima
└── ...

BOM
├── bom_id (PK)
├── proyecto_id (FK)
├── componente_id (FK)
└── cantidad_requerida

Produccion
├── produccion_id (PK)
├── proyecto_id
├── cantidad_producida
├── fecha_produccion
├── estado
└── ...

MovimientosInventario
├── movimiento_id (PK)
├── componente_id (FK)
├── tipo_movimiento (entrada/salida)
├── cantidad
├── referencia_id (produccion_id)
└── ...
```

---

## Ejemplo Completo de Uso

```python
# Python
import requests

# 1. Validar antes de producir
response = requests.post('http://localhost:5000/api/validar-produccion', json={
    'proyecto_id': 1,
    'cantidad_producida': 5
})

if response.json()['válido']:
    # 2. Procesar producción
    response = requests.post('http://localhost:5000/api/produccion', json={
        'proyecto_id': 1,
        'cantidad_producida': 5
    })
    print(response.json())

# 3. Verificar inventario después
response = requests.get('http://localhost:5000/api/inventario')
print(response.json())
```

---

## Notas Importantes

1. **Proyecto ID**: Debe existir en la tabla `BOM` para poder procesar
2. **Cantidad debe ser positiva**: Se valida en API
3. **Transacciones atómicas**: Si falla un descuento, todo se revierte
4. **Stock negativo no permitido**: Se valida antes de procesar
5. **Historial completo**: Todos los movimientos quedan registrados
