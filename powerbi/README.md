# Tablero en Power BI

## 1. Importar
Obtener datos → Texto/CSV → carga estos 3 archivos de `data/processed/`:
- `dim_campana.csv`
- `dim_producto.csv`
- `fact_precio.csv`

## 2. Relaciones (modelo estrella)
- `dim_campana[catalogo]` 1 → * `fact_precio[catalogo]`
- `dim_producto[clave]` 1 → * `fact_precio[clave]`

Ordena `dim_campana[campana]` por la columna `orden`.

## 3. Medidas DAX
```DAX
Claves = DISTINCTCOUNT ( fact_precio[clave] )

Precio oferta prom = AVERAGE ( fact_precio[precio_oferta] )

Descuento prom % = AVERAGE ( fact_precio[descuento_pct] )

% filas con precio =
DIVIDE (
    CALCULATE ( COUNTROWS ( fact_precio ), fact_precio[confianza_precio] <> "sin precio" ),
    COUNTROWS ( fact_precio )
)

Precio oferta campaña anterior =
VAR ordenActual = MAX ( dim_campana[orden] )
RETURN
    CALCULATE (
        [Precio oferta prom],
        FILTER ( ALL ( dim_campana ), dim_campana[orden] = ordenActual - 1 )
    )

Cambio vs anterior = [Precio oferta prom] - [Precio oferta campaña anterior]
```

## 4. Páginas sugeridas
1. **Resumen:** tarjetas (Claves, Descuento prom %, % filas con precio) y columnas de claves por campaña.
2. **Categorías:** barras de Descuento prom % por `dim_producto[categoria]`, con segmentador por campaña.
3. **Producto:** segmentador por clave/nombre y línea de Precio oferta prom por campaña.
4. **Calidad de datos:** tabla con `confianza_precio` para mostrar qué quedó sin precio.
