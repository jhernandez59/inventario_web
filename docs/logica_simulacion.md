# Lógica de Simulación de Producción

## Objetivo

Determinar si un proyecto puede fabricarse utilizando:

- stock disponible
- componentes equivalentes
- consumo híbrido

La simulación también genera:

- sugerencias de compra
- plan de consumo
- máximo producible

---

# Flujo General

leer BOM
↓
evaluar cada componente
↓
consultar inventario
↓
buscar equivalentes
↓
calcular faltantes
↓
generar plan consumo
↓
determinar producción posible

---

# Conceptos Importantes

## Componente original

Componente definido directamente en el BOM.

Ejemplo:

AMS1117-3.3

---

## Componente equivalente

Componente sustituto compatible.

Ejemplo:

LM1117-3.3

---

## Consumo híbrido

La producción puede utilizar:

- parte stock original
- parte stock equivalente

Ejemplo:

Necesario: 10

Stock original: 7
Stock equivalente: 5

Resultado:

Consumir:
- 7 originales
- 3 equivalentes

Producción posible:
Sí

---

# Escenarios

---

## Escenario 1
Stock original suficiente

Ejemplo:

Necesario: 5
Disponible: 10

Resultado:

- producción posible
- no usar equivalentes
- no sugerir compra

Plan consumo:

[
    {
        "componente_id": 8,
        "cantidad": 5
    }
]

---

## Escenario 2
Stock original parcial + equivalente suficiente

Ejemplo:

Necesario: 10

Disponible original: 7
Disponible equivalente: 5

Resultado:

- producción posible
- usar equivalente parcialmente

Plan consumo:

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

Sugerencia compra:

0

---

## Escenario 3
Original insuficiente + equivalente insuficiente

Ejemplo:

Necesario: 10

Original: 4
Equivalente: 3

Total disponible: 7

Resultado:

- producción NO posible
- faltante real: 3

Plan consumo potencial:

[
    {
        "componente_id": 8,
        "cantidad": 4
    },
    {
        "componente_id": 23,
        "cantidad": 3
    }
]

Sugerencia compra:

3

---

## Escenario 4
Sin equivalentes

Ejemplo:

Necesario: 10
Disponible: 2

Resultado:

- producción NO posible
- faltante: 8

---

# Orden de Prioridad

La simulación consume:

1. componente original
2. equivalentes

Nunca consume equivalentes antes del original.

---

# Factor Seguridad

Actualmente:

factor_seguridad = 1.1

La sugerencia de compra agrega 10% extra.

Ejemplo:

Necesario: 10

Resultado cálculo:
11

---

# Plan de Consumo

El plan de consumo representa el consumo exacto esperado.

Es utilizado por:

- ejecutar_produccion()
- rollback_produccion()

---

# Fuente de Verdad

La simulación es la fuente principal de verdad para:

- validación producción
- consumo materiales
- sugerencias compra

La producción NO recalcula lógica compleja.

---

# Filosofía Actual

La lógica principal vive en Python.

Se evita:

- triggers complejos
- lógica oculta SQLite
- duplicación lógica

---

# Riesgos conocidos

## Cambios futuros equivalencias

Si se modifica la lógica equivalencias:

- revisar rollback
- revisar plan consumo
- revisar maximo_producible

---

# Posibles Mejoras Futuras

- equivalentes con prioridad
- equivalentes por fabricante
- equivalentes parciales
- variantes BOM
- costos equivalencias
- lotes componentes