"""Serialización común de tablas descargables, sin dependencia de Streamlit."""
from __future__ import annotations

import pandas as pd


def csv_descarga(
    tabla: pd.DataFrame,
    *,
    index: bool,
    date_format: str | None = None,
    encoding: str = "utf-8-sig",
) -> bytes:
    """Conserva el índice y formato solicitados; UTF-8 con BOM para Excel por defecto."""
    return tabla.to_csv(index=index, date_format=date_format).encode(encoding)
