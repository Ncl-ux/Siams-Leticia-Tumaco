"""Identidad local de archivos y lectura de libros sin aperturas redundantes."""
from pathlib import Path

import pandas as pd


def version_archivo(ruta: str | Path) -> tuple[int, int]:
    """Clave barata para invalidar caché tras una actualización local del archivo."""
    estado = Path(ruta).stat()
    return estado.st_mtime_ns, estado.st_size


def leer_hojas_excel(ruta: str | Path, hojas: tuple[str, ...]) -> dict[str, pd.DataFrame]:
    """Abre el libro una sola vez; usa las mismas opciones de lectura de pandas."""
    with pd.ExcelFile(ruta) as libro:
        return {hoja: libro.parse(sheet_name=hoja) for hoja in hojas}
