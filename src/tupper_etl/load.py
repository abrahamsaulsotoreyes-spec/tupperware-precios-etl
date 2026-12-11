"""Load: guarda la tabla plana y un modelo estrella (CSV + SQLite) listo para Power BI."""
import sqlite3
from pathlib import Path

import pandas as pd

from .catalogs import CATALOGOS


def modelo_estrella(df):
    dim_campana = pd.DataFrame([
        {"catalogo": k, "campana": v["campana"], "vigencia_inicio": v["inicio"], "vigencia_fin": v["fin"], "orden": i + 1}
        for i, (k, v) in enumerate(CATALOGOS.items())
    ])
    dim_producto = (df.sort_values("catalogo")
                    .groupby("clave")
                    .agg(nombre=("nombre", lambda s: s[s != ""].mode().iloc[0] if (s != "").any() else ""),
                         categoria=("categoria", "last"),
                         capacidad=("capacidad", lambda s: next((x for x in s if x), "")),
                         es_paquete=("es_paquete", "max"),
                         codigo_sap=("codigo_sap", lambda s: next((x for x in s if isinstance(x, str) and x), None)))
                    .reset_index())
    fact_precio = df[["catalogo", "clave", "pagina", "color", "precio_regular", "precio_oferta", "descuento_pct",
                      "confianza_precio"]].copy()
    return dim_campana, dim_producto, fact_precio


def guardar(df, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / "productos_campana.csv", index=False, encoding="utf-8-sig")
    dim_campana, dim_producto, fact_precio = modelo_estrella(df)
    dim_campana.to_csv(out / "dim_campana.csv", index=False, encoding="utf-8-sig")
    dim_producto.to_csv(out / "dim_producto.csv", index=False, encoding="utf-8-sig")
    fact_precio.to_csv(out / "fact_precio.csv", index=False, encoding="utf-8-sig")
    db = out / "tupperware.db"
    if db.exists():
        db.unlink()
    with sqlite3.connect(db) as con:
        dim_campana.to_sql("dim_campana", con, index=False)
        dim_producto.to_sql("dim_producto", con, index=False)
        fact_precio.to_sql("fact_precio", con, index=False)
    return {"filas": len(df), "claves": df.clave.nunique(), "db": str(db)}
