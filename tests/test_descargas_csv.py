import pandas as pd
import pytest

from siams.descargas import csv_descarga


@pytest.mark.parametrize("index,date_format,encoding", [
    (False, None, "utf-8-sig"),
    (True, None, "utf-8-sig"),
    (False, "%Y-%m", "utf-8-sig"),
    (False, "%Y-%m-%d", "utf-8-sig"),
    (False, None, "utf-8"),
])
def test_csv_descarga_conserva_bytes(index, date_format, encoding):
    tabla = pd.DataFrame({"fecha": pd.to_datetime(["2025-01-01", "2025-02-01"]),
                          "precipitación": [1.25, float("nan")], "sede": ["Bogotá", "Leticia"]},
                         index=pd.Index([4, 9], name="registro"))
    esperado = tabla.to_csv(index=index, date_format=date_format).encode(encoding)
    assert csv_descarga(tabla, index=index, date_format=date_format, encoding=encoding) == esperado


def test_csv_descarga_bom_por_defecto():
    assert csv_descarga(pd.DataFrame({"sede": ["Bogotá"]}), index=False).startswith(b"\xef\xbb\xbf")
