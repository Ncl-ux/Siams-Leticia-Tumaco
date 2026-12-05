# Archivo reorganizado a partir de SIAMS V39.
# No modificar la lógica científica aquí sin pruebas y revisión metodológica.
from __future__ import annotations

from pathlib import Path
from textwrap import dedent
from html import escape
import math
import unicodedata
import base64
import subprocess
import tempfile
import re

import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

try:
    import numpy as np
    import xarray as xr
except ImportError:
    np = None
    xr = None

from .utilidades import _fechas_desde_dataframe, normalizar_etiqueta
from .estadistica import (agregar_serie_anual, frecuencia_climatica, mann_kendall, pendiente_sen,
                         mann_kendall_hamed_rao as _hamed_rao_central)
from .cache_archivos import version_archivo as _version_archivo

VARIABLES_TENDENCIA = {
    "Precipitación": {
        "unidad": "mm",
        "agregacion": "sum",
        "aliases": [
            "precipitacion_mm_dia", "precipitacion", "precipitation",
            "prectotcorr", "prectot", "rainfall",
        ],
    },
    "Temperatura media": {
        "unidad": "°C",
        "agregacion": "mean",
        "aliases": ["temperatura_media_c", "temperatura_media", "t2m", "temperature_mean"],
    },
    "Temperatura máxima": {
        "unidad": "°C",
        "agregacion": "mean",
        "aliases": ["temperatura_maxima_c", "temperatura_maxima", "t2m_max", "t2mmax", "temperature_max"],
    },
    "Temperatura mínima": {
        "unidad": "°C",
        "agregacion": "mean",
        "aliases": ["temperatura_minima_c", "temperatura_minima", "t2m_min", "t2mmin", "temperature_min"],
    },
    "Humedad relativa": {
        "unidad": "%",
        "agregacion": "mean",
        "aliases": ["humedad_relativa_pct", "humedad_relativa", "rh2m", "relative_humidity"],
    },
    "Viento a 2 m": {
        "unidad": "m/s",
        "agregacion": "mean",
        "aliases": ["viento_2m_m_s", "viento_2m", "ws2m", "wind_speed_2m", "wind_speed"],
    },
    "Presión superficial": {
        "unidad": "kPa",
        "agregacion": "mean",
        "aliases": ["presion_superficie_kpa", "presion_superficie", "ps", "surface_pressure"],
    },
    "Radiación solar": {
        "unidad": "MJ/m²/día",
        "agregacion": "mean",
        "aliases": [
            "radiacion_solar_mj_m2_dia", "radiacion_solar_kwh_m2_dia", "radiacion_solar", "allsky_sfc_sw_dwn",
            "solar_radiation", "radiation",
        ],
    },
}

def _buscar_columna_variable(df: pd.DataFrame, aliases) -> str | None:
    """Encuentra una variable usando coincidencia exacta normalizada y luego parcial."""
    columnas = [(c, normalizar_etiqueta(c)) for c in df.columns]
    aliases_norm = [normalizar_etiqueta(a) for a in aliases]

    # Primero coincidencia exacta para evitar confundir T2M con T2M_MAX/T2M_MIN.
    for alias in aliases_norm:
        for original, norm in columnas:
            if norm == alias:
                return original

    # Después coincidencia contenida para nombres descriptivos más largos.
    for alias in aliases_norm:
        if len(alias) < 4:
            continue
        for original, norm in columnas:
            if alias in norm:
                return original
    return None

def extraer_series_historicas_excel(ruta_texto: str, version_archivo=None):
    """Mantiene la API anterior y comprueba la versión real antes de usar caché."""
    ruta = Path(ruta_texto)
    try:
        version = _version_archivo(ruta)
    except FileNotFoundError:
        return {}
    return _extraer_series_historicas_excel(str(ruta), version, version_archivo)


@st.cache_data(show_spinner=False, max_entries=32)
def _extraer_series_historicas_excel(ruta_texto: str, version, version_externa=None):
    """
    Busca automáticamente series históricas dentro de un Excel procesado.

    Se ignoran hojas de climatología/regímenes porque sus 12 meses NO constituyen
    una serie temporal apropiada para Mann-Kendall. Se priorizan hojas con fechas
    reales o con columnas YEAR/MO/DY.
    """
    ruta = Path(ruta_texto)
    if not ruta.exists():
        return {}

    resultados = {}
    excluir = ("regimen", "climatologia", "indicador", "control", "fuente", "resumen")
    with pd.ExcelFile(ruta) as xls:
        for hoja in xls.sheet_names:
            hoja_norm = normalizar_etiqueta(hoja)
            if any(token in hoja_norm for token in excluir):
                continue
            try:
                df = xls.parse(sheet_name=hoja)
            except Exception:
                continue
            if df.empty or len(df.columns) < 2:
                continue

            fechas = _fechas_desde_dataframe(df)
            if fechas is None:
                continue
            fechas = pd.Series(fechas, index=df.index)
            validas = fechas.notna()
            if validas.sum() < 20:
                continue
            if fechas[validas].dt.year.nunique() < 3:
                continue

            for nombre, cfg in VARIABLES_TENDENCIA.items():
                columna = _buscar_columna_variable(df, cfg["aliases"])
                if columna is None:
                    continue
                valores = pd.to_numeric(df[columna], errors="coerce")
                serie = pd.DataFrame({"Fecha": fechas, "Valor": valores}).dropna()
                serie = serie.sort_values("Fecha").drop_duplicates(subset=["Fecha"], keep="last")
                if len(serie) < 20 or serie["Fecha"].dt.year.nunique() < 3:
                    continue

                actual = resultados.get(nombre)
                if actual is None or len(serie) > len(actual["serie"]):
                    resultados[nombre] = {
                        "serie": serie.reset_index(drop=True),
                        "unidad": cfg["unidad"],
                        "agregacion": cfg["agregacion"],
                        "hoja": hoja,
                    }
    return resultados


def analizar_serie_tendencia(serie: pd.DataFrame, agregacion: str, alpha: float = 0.05, *, frecuencia=None):
    anual = agregar_serie_anual(serie, agregacion, frecuencia=frecuencia)
    if len(anual) < 5:
        return anual, None
    mk = mann_kendall(anual["Valor"].values, alpha=alpha)
    sen = pendiente_sen(anual["Año"].values, anual["Valor"].values)
    resultado = {**mk, **sen}
    return anual, resultado

__all__ = ['VARIABLES_TENDENCIA', '_buscar_columna_variable', 'extraer_series_historicas_excel', 'agregar_serie_anual', 'mann_kendall', 'pendiente_sen', 'analizar_serie_tendencia']


# SIAMS_M5_INICIO — corrección por autocorrelación Hamed–Rao (1998)
def mann_kendall_hamed_rao(anios, valores, alpha: float = 0.05, max_lags: int = 3) -> dict:
    """Perfil anual de la interfaz: 10 años consecutivos, hasta 3 rezagos."""
    return _hamed_rao_central(valores, alpha=alpha, anios=anios, max_lags=max_lags)
# SIAMS_M5_FIN
