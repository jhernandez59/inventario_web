# Base de Datos

Motor utilizado:

SQLite

---

# Tablas Principales

## Componentes

Catálogo principal de componentes electrónicos.

Campos importantes:

- valor
- footprint
- stock mínimo
- múltiplo compra
- compra mínima

---

## Inventario

Contiene stock actual.

Relación:

Inventario.componente_id
→ Componentes.id

---

## Proyectos

Lista de proyectos electrónicos.

Ejemplo:

- Alarma
- ESP32 Monitor Ambiental

---

## BOM

Relaciona proyectos con componentes.

Contiene:

- componente_id
- cantidad_requerida

---

## Produccion

Historial producción ejecutada.

Campos:

- proyecto_id
- cantidad
- fecha
- estado

Estados:

- COMPLETADA
- CANCELADA

---

## ConsumoProduccion

Guarda exactamente qué componentes fueron consumidos.

Permite:

- rollback
- trazabilidad
- auditoría

---

## MovimientosInventario

Historial movimientos inventario.

Tipos:

- ENTRADA
- SALIDA

Ejemplos:

- producción
- rollback
- recepción compra

---

## EquivalenciasComponentes

Define sustitutos compatibles.

Ejemplo:

AMS1117 ↔ LM1117

---

## OrdenesCompra

Cabecera órdenes compra.

Estados:

- PENDIENTE
- RECIBIDA

---

## OrdenCompraDetalle

Detalle componentes por orden.

Relación:

OrdenCompraDetalle.orden_id
→ OrdenesCompra.id

---

# Filosofía de Diseño

- lógica principal en Python
- evitar triggers complejos
- priorizar trazabilidad
- priorizar claridad sobre optimización prematura

---

# Relaciones Importantes

Proyectos
↓
BOM
↓
Componentes
↓
Inventario

Produccion
↓
ConsumoProduccion
↓
MovimientosInventario

OrdenesCompra
↓
OrdenCompraDetalle
↓
Inventario
