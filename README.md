# Monitor de precios y promociones · Tupperware México 2026

Pipeline **ETL en Python** que toma 8 catálogos digitales *Tupper Tips 2026* (campañas 06 a 13, mayo a diciembre de 2026), extrae los productos (clave, nombre, capacidad, precio regular y precio de oferta) y los deja listos para análisis en **SQL** y **Power BI**.

![Descuento por categoría](reports/figures/02_descuento_por_categoria.png)

## Qué resuelve
Los catálogos vienen en PDF, pensados para verse, no para analizarse. Este proyecto los convierte en una base de datos para responder:
- ¿Cuántos productos trae cada campaña y cuántos son nuevos?
- ¿Qué categorías tienen los descuentos más agresivos?
- ¿Cómo cambia el precio de oferta de un mismo producto entre campañas?

## Resultados
- **1,329 registros** producto-campaña y **837 claves únicas** de 8 catálogos.
- **Descuento mediano: 33.3 %** (de 1,064 registros con precio regular y de oferta).
- **Preparación y utensilios** tiene el descuento mediano más alto (40 %) y **Microondas** el más bajo (27.3 %).
- 104 claves aparecen en 3 campañas o más, lo que permite seguir su precio en el tiempo.

El detalle está en [`notebooks/01_monitor_precios.ipynb`](notebooks/01_monitor_precios.ipynb).

## Arquitectura
```
data/raw/*.pdf ──► extract.py ──► transform.py ──► load.py ──► data/processed/
 (catálogos)     pdfplumber      limpieza,         CSV + SQLite      │
                 por posición    categorías,       (modelo estrella)  ├─► sql/kpis.sql
                                 descuento                            ├─► notebooks/
data/manual/tt11 (PDF imagen, transcrito) ─┘                          └─► Power BI
```

**Modelo estrella**
- `dim_campana` (catálogo, nombre, vigencia, orden)
- `dim_producto` (clave, nombre, categoría, capacidad, es_paquete)
- `fact_precio` (catálogo, clave, color, precio_regular, precio_oferta, descuento_pct, confianza_precio)

## Cómo correrlo
```bash
pip install -r requirements.txt
# copia los PDFs a data/raw/ (ver data/raw/README.md)
python run_pipeline.py
jupyter notebook notebooks/01_monitor_precios.ipynb
```
Los datos ya procesados vienen en `data/processed/`, así que el notebook corre sin los PDFs.

## Estructura
```
├── run_pipeline.py          # orquesta el ETL
├── src/tupper_etl/
│   ├── catalogs.py          # campañas y vigencias
│   ├── extract.py           # lectura del PDF por coordenadas
│   ├── transform.py         # limpieza, categorías, descuento, banderas de calidad
│   └── load.py              # CSV + SQLite (modelo estrella)
├── data/{raw,manual,processed}
├── sql/kpis.sql             # KPIs con JOIN, GROUP BY y funciones de ventana (LAG)
├── notebooks/               # análisis exploratorio con gráficas
├── powerbi/README.md        # modelo, relaciones y medidas DAX
└── reports/figures/
```

## Calidad de datos y limitaciones
- Cada fila trae `confianza_precio` (`alta`, `media`, `sin precio`) y una columna `revisar` cuando algo no se pudo leer bien.
- 172 registros quedaron **sin precio**: son páginas con texto volteado o en espejo dentro del PDF.
- El catálogo TT11 es un PDF de solo imágenes; se transcribió a mano (`data/manual/`).
- `categoria` se asigna por palabras clave del nombre; es aproximada.
- `descuento_pct` se calcula como `1 - oferta / regular`, no se copia del catálogo.

## Herramientas
Python (pdfplumber, pandas, matplotlib) · SQL (SQLite) · Power BI · Jupyter

---
Datos tomados de catálogos públicos de Tupperware México solo con fines de práctica y portafolio. Tupperware® es marca de su titular.
