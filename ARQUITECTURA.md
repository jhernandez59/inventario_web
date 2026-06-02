# Documentación Técnica - Sistema de Producción e Inventario

## Arquitectura General

```
Flask App (app.py)
    ↓
Módulo DB (modules/db.py)
    ↓
SQLite (database.db)
    ├── Inventario
    ├── BOM
    ├── Produccion
    └── MovimientosInventario
```

---

## Flujo de Procesamiento de Producción

```
POST /api/produccion
    ↓
procesar_produccion(proyecto_id, cantidad)
    ↓
[1] Leer BOM
    └─→ leer_bom(proyecto_id)
    ↓
[2] Validar Stock
    └─→ validar_stock_disponible(bom, cantidad)
    ↓
[3] ¿Stock OK?
    ├─ NO → Retornar error ❌
    └─ SÍ → Continuar
    ↓
[4] BEGIN TRANSACTION
    ↓
[5] Registrar en Produccion
    ├── INSERT Produccion
    └── Obtener produccion_id
    ↓
[6] Para cada material en BOM:
    ├── Calcular cantidad_necesaria = cantidad_requerida × cantidad
    ├── UPDATE Inventario (restar cantidad)
    └── INSERT MovimientosInventario (registrar salida)
    ↓
[7] COMMIT Transaction
    ↓
✓ Retornar éxito con produccion_id
```

---

## Funciones Principales

### `procesar_produccion(proyecto_id, cantidad_producida)`
**Responsabilidad:** Orquestar todo el flujo de producción

**Pasos:**
1. Lee el BOM del proyecto
2. Valida stock disponible
3. Si hay error, retorna sin modificar BD
4. Inicia transacción
5. Registra producción
6. Descuenta materiales
7. Registra movimientos
8. Commit o rollback automático

**Parámetros:**
- `proyecto_id` (int): Identificador del proyecto
- `cantidad_producida` (int): Cantidad a producir

**Retorna:**
```python
{
    'éxito': bool,
    'mensaje': str,
    'produccion_id': int | None,
    'cantidad_producida': int | None,
    'materiales_utilizados': int | None,
    'detalles': dict | None  # En caso de error
}
```

---

### `leer_bom(proyecto_id)`
**Responsabilidad:** Obtener los materiales necesarios

**Query:**
```sql
SELECT componente_id, cantidad_requerida
FROM BOM
WHERE proyecto_id = ? AND activo = 1
```

**Retorna:** Lista de dict con `componente_id` y `cantidad_requerida`

---

### `validar_stock_disponible(bom, cantidad_producida)`
**Responsabilidad:** Verificar si hay suficiente stock

**Lógica:**
```python
Para cada material en BOM:
    cantidad_necesaria = cantidad_requerida × cantidad_producida
    cantidad_disponible = SELECT FROM Inventario
    
    Si cantidad_disponible < cantidad_necesaria:
        Agregar a lista de insuficiencias
        
Si hay insuficiencias:
    Retornar (False, mensaje, detalles)
Else:
    Retornar (True, "", {})
```

**Retorna:** Tupla `(es_válido, mensaje_error, dict_insuficiencias)`

---

## Manejo de Transacciones

### ¿Por qué son importantes?

Sin transacciones:
```
UPDATE Inventario (Material 1) ✓
UPDATE Inventario (Material 2) ✗ ERROR
```
Resultado: Material 1 se resta pero Material 2 NO → **Inconsistencia**

Con transacciones:
```
BEGIN
    UPDATE Inventario (Material 1)
    UPDATE Inventario (Material 2) ✗ ERROR
ROLLBACK
```
Resultado: Se revierte TODO → **Consistencia garantizada**

### Implementación en el código:

```python
try:
    conn.execute("BEGIN TRANSACTION")
    
    # INSERT Producción
    cursor.execute("INSERT INTO Produccion ...")
    
    # UPDATE Inventario (puede haber múltiples)
    for material in bom:
        cursor.execute("UPDATE Inventario ...")
        cursor.execute("INSERT INTO MovimientosInventario ...")
    
    conn.commit()  # ✓ Todo OK
    
except Exception as e:
    conn.rollback()  # ✗ Revierte todo
    raise
```

---

## Validaciones en Múltiples Niveles

### Nivel 1: API (app.py)
```python
- JSON válido ✓
- Campos presentes ✓
- cantidad_producida > 0 ✓
```

### Nivel 2: BD (modules/db.py)
```python
- BOM existe ✓
- Materiales existen en Inventario ✓
- Stock suficiente ✓
```

### Nivel 3: SQLite (constraints)
```sql
- Foreign keys
- NOT NULL constraints
- Tipos de datos
```

---

## Casos de Error y Manejo

### Error 1: BOM no existe
```
Request: proyecto_id = 999
Response: 404 - No se encontró BOM para proyecto 999
BD: No se modifica ✓
```

### Error 2: Stock insuficiente
```
Request: proyecto_id = 1, cantidad = 1000
Response: 400 - Stock insuficiente
Detalles: Qué material falta y cuánto
BD: No se modifica ✓
```

### Error 3: Fallo durante la transacción
```
Request: válido hasta que falla UPDATE
Error: Constraint violation en BD
Response: 500 - Error durante procesamiento
BD: ROLLBACK automático ✓
```

### Error 4: Material no existe
```
Durante INSERT MovimientosInventario: FK constraint falla
Resultado: ROLLBACK completo ✓
```

---

## Modelos de Datos

### Inventario
```python
{
    'componente_id': 1,
    'nombre_componente': 'Placa Base',
    'cantidad_disponible': 95,
    'cantidad_minima': 10,
    'unidad_medida': 'unidades'
}
```

### BOM
```python
{
    'componente_id': 1,
    'cantidad_requerida': 1
}
```

### Producción
```python
{
    'produccion_id': 1,
    'proyecto_id': 1,
    'cantidad_producida': 5,
    'fecha_produccion': '2026-04-17T10:30:15.123456',
    'estado': 'completada'
}
```

### Movimientos
```python
{
    'movimiento_id': 1,
    'componente_id': 1,
    'tipo_movimiento': 'salida',
    'cantidad': 5,
    'fecha_movimiento': '2026-04-17T10:30:15.123456',
    'referencia_tipo': 'produccion',
    'referencia_id': 1
}
```

---

## Optimizaciones Posibles

1. **Índices en BD:**
   ```sql
   CREATE INDEX idx_bom_proyecto ON BOM(proyecto_id);
   CREATE INDEX idx_movimientos_fecha ON MovimientosInventario(fecha_movimiento);
   ```

2. **Caché de BOM:** Si se consulta mucho el mismo proyecto

3. **Batch de movimientos:** Insertar múltiples a la vez si hay muchos

4. **Trigger de cantidad_minima:** Alertar si stock < mínimo

---

## Testing Recomendado

### Casos de prueba básicos:
- ✓ Producción exitosa
- ✓ Stock insuficiente
- ✓ Proyecto sin BOM
- ✓ Material no existe
- ✓ Cantidad negativa

### Casos de prueba avanzados:
- ✓ Concurrencia (2 producciones simultáneas)
- ✓ Transacción interrumpida
- ✓ BD corrupta
- ✓ FK constraints violados

Ver `test_api.py` para ejemplos básicos.

---

## Security Considerations

1. **SQL Injection:** Protegido con parámetros preparados ✓
2. **Validación de entrada:** Todos los inputs validados ✓
3. **Transacciones:** Evitan race conditions ✓
4. **Rollback:** Revierte en caso de error ✓

Para producción:
- Agregar autenticación
- Rate limiting
- Logging detallado
- Backup automático de BD
