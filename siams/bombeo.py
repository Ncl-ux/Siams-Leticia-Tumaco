"""Controles de presentación de parámetros de bombeo transcritos.

No recalcula parámetros ni certifica los informes de origen.
"""
from __future__ import annotations

import math
import unicodedata

import pandas as pd

COLUMNAS_BOMBEO = (
    "sede", "parametro", "valor", "unidad", "metodo", "fecha_prueba",
    "pagina_pdf", "cita", "observacion", "fuente",
)


def columnas_faltantes_bombeo(datos: pd.DataFrame) -> list[str]:
    return [c for c in COLUMNAS_BOMBEO if c not in datos.columns]


def texto_presente(valor) -> bool:
    return bool(pd.notna(valor) and str(valor).strip())


def valor_finito(valor) -> float | None:
    try:
        numero = float(valor)
    except (ValueError, TypeError, OverflowError):
        return None
    return numero if math.isfinite(numero) else None


def con_trazabilidad(fila: pd.Series) -> bool:
    return all(texto_presente(fila[c]) for c in ("fuente", "pagina_pdf", "cita"))


def estado_bombeo(fila: pd.Series) -> str:
    if valor_finito(fila["valor"]) is None or not texto_presente(fila["unidad"]):
        return "Valor o unidad no evaluable"
    if not con_trazabilidad(fila):
        return "Trazabilidad incompleta"
    if texto_presente(fila["observacion"]):
        return "Reportado con observación"
    return "Reportado; no validado"


def preparar_bombeo(datos: pd.DataFrame) -> pd.DataFrame:
    faltan = columnas_faltantes_bombeo(datos)
    if faltan:
        raise ValueError("Faltan columnas: " + ", ".join(faltan))
    salida = datos.copy()
    salida["estado_revision"] = [estado_bombeo(f) for _, f in salida.iterrows()]
    return salida


def metrica_reportada(datos: pd.DataFrame, parametro: str) -> str | None:
    """No elige arbitrariamente entre múltiples valores de un parámetro."""
    filas = datos[datos["parametro"] == parametro]
    if len(filas) != 1:
        return None
    fila = filas.iloc[0]
    valor = valor_finito(fila["valor"])
    if valor is None or not texto_presente(fila["unidad"]) or not con_trazabilidad(fila):
        return None
    if texto_presente(fila["observacion"]):
        return None  # La tabla mantiene íntegro el valor observado y su advertencia.
    if parametro in {"caudal_constante", "capacidad_especifica"} and valor <= 0:
        return None
    if parametro == "abatimiento" and valor < 0:
        return None
    return f"{valor:g} {fila['unidad']}"


def transmisividades_graficables(datos: pd.DataFrame) -> pd.DataFrame:
    """Solo valores positivos, trazables y expresados explícitamente en m²/d.

    No convierte unidades ambiguas ni calcula promedios. Mantiene observaciones.
    """
    t = datos[datos["parametro"] == "transmisividad"].copy()
    unidades = t["unidad"].map(lambda u: "".join(unicodedata.normalize("NFKC", str(u)).lower().split()))
    valores = pd.to_numeric(t["valor"], errors="coerce")
    trazable = pd.Series([con_trazabilidad(f) for _, f in t.iterrows()], index=t.index, dtype=bool)
    valido = unidades.isin({"m2/d", "m^2/d", "m2/dia", "m2/día", "m^2/dia", "m^2/día"}) & valores.map(lambda v: valor_finito(v) is not None and v > 0) & trazable
    t = t.loc[valido].copy()
    t["valor"] = valores.loc[valido]
    return t
