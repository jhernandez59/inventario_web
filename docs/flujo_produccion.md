# Flujo de Producción

## Objetivo

Permitir fabricar proyectos electrónicos utilizando inventario disponible y componentes equivalentes.

---

# Flujo General

Usuario selecciona proyecto
↓
Usuario selecciona cantidad
↓
Simular producción
↓
Verificar stock
↓
Aplicar equivalencias
↓
Generar plan consumo
↓
Ejecutar producción
↓
Actualizar inventario
↓
Registrar movimientos
↓
Guardar historial producción

---

# Simulación Producción

Función principal:

simular_produccion()

Responsabilidades:

- leer BOM
- calcular materiales necesarios
- verificar inventario
- aplicar equivalencias
- generar sugerencias compra
- generar plan consumo

---

# Plan de Consumo

El plan de consumo contiene exactamente qué componentes serán consumidos.

Ejemplo:

[
    {
        "componente_id": 8,
        "cantidad": 7
    },
    {
        "componente_id": 23,
        "cantidad": 3
    }
]

Esto permite:

- consumo híbrido
- rollback exacto
- trazabilidad

---

# Ejecución Producción

Función:

ejecutar_produccion()

Responsabilidades:

- ejecutar simulación
- validar producción posible
- descontar inventario
- guardar producción
- guardar consumo histórico
- registrar movimientos

---

# Rollback Producción

Función:

rollback_produccion()

Responsabilidades:

- leer consumo histórico
- devolver inventario
- registrar movimientos
- marcar producción cancelada

---

# Componentes Equivalentes

El sistema permite reemplazar componentes automáticamente.

Ejemplo:

AMS1117-3.3
↓
LM1117-3.3

El consumo puede ser híbrido:

- parte original
- parte equivalente

---

# Filosofía

La simulación es la fuente principal de verdad del sistema.

La producción utiliza el resultado generado por la simulación.