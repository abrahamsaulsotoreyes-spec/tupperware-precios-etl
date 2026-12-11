# data/raw

Aquí van los PDFs de los catálogos Tupper Tips 2026 (no se suben al repo por peso y derechos).

El ETL busca cada archivo por patrón (ver `src/tupper_etl/catalogs.py`). Si tus archivos tienen otro nombre, ajusta el patrón ahí.

TT11_26 es un PDF solo de imágenes: no se puede leer con pdfplumber, por eso sus datos vienen de `data/manual/tt11_26_transcripcion.csv`.
