"""Corre el ETL completo: PDFs (data/raw) -> limpieza -> data/processed (CSV + SQLite).

Uso:
    python run_pipeline.py                # usa data/raw y data/processed
    python run_pipeline.py --raw otra/carpeta
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent / "src"))
from tupper_etl.catalogs import CATALOGOS  # noqa: E402
from tupper_etl.extract import extract_catalog  # noqa: E402
from tupper_etl.transform import limpiar_extraccion, cargar_transcripcion, construir  # noqa: E402
from tupper_etl.load import guardar  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--manual", default="data/manual/tt11_26_transcripcion.csv")
    ap.add_argument("--out", default="data/processed")
    args = ap.parse_args()

    filas = []
    for cat, meta in CATALOGOS.items():
        if not meta["archivo"]:
            continue
        pdfs = sorted(Path(args.raw).glob(meta["archivo"]))
        if not pdfs:
            print(f"[aviso] No encontré el PDF de {cat} en {args.raw} ({meta['archivo']}), lo salto")
            continue
        r = extract_catalog(str(pdfs[0]), cat)
        print(f"[extract] {cat}: {len(r)} claves")
        filas += r
    if not filas:
        sys.exit("No hay PDFs en data/raw. Ver data/raw/README.md")
    df = limpiar_extraccion(filas)
    if Path(args.manual).exists():
        df = pd.concat([df, cargar_transcripcion(args.manual)], ignore_index=True)
    df = construir(df)
    print("[load]", guardar(df, args.out))


if __name__ == "__main__":
    main()
