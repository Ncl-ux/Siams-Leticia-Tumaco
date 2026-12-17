"""Regresiones de rendimiento y renovación de archivos (sin datos institucionales)."""
import os

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from siams.cache_archivos import leer_hojas_excel, version_archivo
from siams import clima, grace, tendencias


def escribir_excel(ruta, hojas):
    with pd.ExcelWriter(ruta, engine="openpyxl") as libro:
        for nombre, tabla in hojas.items():
            tabla.to_excel(libro, sheet_name=nombre, index=False)


def cambiar_mtime(ruta, anterior):
    # Evita depender de la resolución temporal del sistema de archivos.
    os.utime(ruta, ns=(ruta.stat().st_atime_ns, anterior[0] + 2_000_000_000))


def test_hojas_excel_equivalentes_y_una_apertura(tmp_path, monkeypatch):
    ruta = tmp_path / "libro.xlsx"
    hojas = {"a": pd.DataFrame({"fecha": pd.date_range("2020-01-01", periods=2), "p": [0., np.nan]}),
             "b": pd.DataFrame({"c": ["001", "002"], "v": [2., 3.]})}
    escribir_excel(ruta, hojas)
    esperado = {h: pd.read_excel(ruta, sheet_name=h) for h in hojas}
    original = pd.ExcelFile
    llamadas = []
    def abrir(*args, **kwargs):
        llamadas.append(args[0])
        return original(*args, **kwargs)
    monkeypatch.setattr(pd, "ExcelFile", abrir)
    real = leer_hojas_excel(ruta, tuple(hojas))
    assert llamadas == [ruta]
    for h in hojas:
        pd.testing.assert_frame_equal(real[h], esperado[h])


def test_version_archivo_detecta_reemplazo(tmp_path):
    p = tmp_path / "datos.csv"
    p.write_text("a\n1\n")
    anterior = version_archivo(p)
    p.write_text("a\n2\n")
    cambiar_mtime(p, anterior)
    assert version_archivo(p) != anterior
    p.unlink()
    with pytest.raises(FileNotFoundError):
        version_archivo(p)


def nasa_hojas(valor):
    return {
        "Regimen_P": pd.DataFrame({"mes": [1, 2], "precipitacion_mm_mes": [valor, 3.]}),
        "Regimen_T": pd.DataFrame({"mes": [1, 2], "temperatura_media_C": [20., 21.]}),
        "Regimen_HR": pd.DataFrame({"mes": [1, 2], "humedad_relativa_pct": [70., 80.]}),
        "Climatologia_mensual": pd.DataFrame({"mes": [1, 2], "viento_2m_m_s": [1., 2.],
                                             "presion_superficie_kPa": [75., 76.], "radiacion_solar_MJ_m2_dia": [12., 13.]}),
        "Indicadores": pd.DataFrame({"Indicador": ["Prueba"], "Valor": [1]}),
    }


def test_nasa_conserva_etiquetas_y_renueva_cache(tmp_path):
    p = tmp_path / "nasa.xlsx"
    escribir_excel(p, nasa_hojas(1.))
    anterior = version_archivo(p)
    a, indicadores = clima.cargar_clima_leticia(str(p))
    b, _ = clima.cargar_nasa_tumaco(str(p))
    assert a["Precipitación mensual (mm)"].tolist() == [1., 3.]
    assert b["Precipitación NASA (mm)"].tolist() == [1., 3.]
    assert a["Radiación solar (MJ/m²/día)"].tolist() == [12., 13.]
    assert indicadores == {"Prueba": 1}
    a.iloc[0, 1] = 999.
    assert clima.cargar_clima_leticia(str(p))[0].iloc[0, 1] == 1.
    escribir_excel(p, nasa_hojas(5.))
    cambiar_mtime(p, anterior)
    assert clima.cargar_clima_leticia(str(p))[0].iloc[0, 1] == 5.


def ideam_hojas(valor):
    return {"Climatologia": pd.DataFrame({"mes": [1, 2], "Mes": ["Ene", "Feb"],
            "Precipitacion_media_mensual": [valor, 3.], "Temperatura_media": [21., 22.],
            "Temperatura_maxima": [23., 24.], "Temperatura_minima": [18., 19.],
            "Humedad_relativa": [70., 80.]}),
            "Indicadores": pd.DataFrame({"Indicador": ["Prueba"], "Valor": [1]}),
            "Control_faltantes": pd.DataFrame({"Variable": ["P"], "Completitud [%]": [98.]}),
            "Fuentes": pd.DataFrame({"Fuente": ["IDEAM"]})}


def test_ideam_renueva_cache_sin_cambiar_ruta(tmp_path):
    p = tmp_path / "ideam.xlsx"
    escribir_excel(p, ideam_hojas(10.))
    anterior = version_archivo(p)
    a, i, c, f = clima.cargar_ideam_tumaco(str(p))
    assert a["Precipitación IDEAM (mm)"].tolist() == [10., 3.]
    assert i == {"Prueba": 1}
    assert c["Completitud [%]"].tolist() == [98.]
    assert f["Fuente"].tolist() == ["IDEAM"]
    escribir_excel(p, ideam_hojas(15.))
    cambiar_mtime(p, anterior)
    assert clima.cargar_ideam_tumaco(str(p))[0]["Precipitación IDEAM (mm)"].iloc[0] == 15.


def test_tendencias_usa_libro_actual_y_no_climatologia(tmp_path):
    p = tmp_path / "historia.xlsx"
    fechas = pd.date_range("2020-01-01", periods=36, freq="MS")
    def hojas(v):
        return {"Regimen": pd.DataFrame({"fecha": fechas, "precipitacion": 999.}),
                "Datos": pd.DataFrame({"fecha": fechas, "precipitacion": v}),
                "Datos_cortos": pd.DataFrame({"fecha": fechas[:24], "precipitacion": 50.})}
    escribir_excel(p, hojas(2.))
    anterior = version_archivo(p)
    r = tendencias.extraer_series_historicas_excel(str(p))["Precipitación"]
    assert r["hoja"] == "Datos" and r["serie"].Valor.tolist() == [2.] * 36
    escribir_excel(p, hojas(3.))
    cambiar_mtime(p, anterior)
    assert tendencias.extraer_series_historicas_excel(str(p))["Precipitación"]["serie"].Valor.tolist() == [3.] * 36
    p.unlink()
    assert tendencias.extraer_series_historicas_excel(str(p)) == {}


def test_grace_renueva_dataset_y_serie_en_misma_ruta(tmp_path):
    p = tmp_path / "grace.nc"
    def escribir(v):
        ds = xr.Dataset({"GWS_anom": (("time", "lat", "lon"), np.array([v, v + 1.]).reshape(2, 1, 1))},
                        coords={"time": pd.date_range("2020-01-01", periods=2, freq="MS"),
                                "lat": [4.5], "lon": [-74.], "mes_nominal": ("time", ["2020-01", "2020-02"])})
        ds.to_netcdf(p)
    escribir(1.)
    anterior = version_archivo(p)
    a = grace.cargar_dataset_gws(str(p))
    assert grace.cargar_dataset_gws(str(p)) is a
    d, meta = grace.extraer_gws_territorio(str(p), 4.5, -74.)
    assert meta["disponible"] and d["GWSa (cm)"].tolist() == [1., 2.]
    d.iloc[0, 1] = 999.
    assert grace.extraer_gws_territorio(str(p), 4.5, -74.)[0]["GWSa (cm)"].iloc[0] == 1.
    escribir(5.)
    cambiar_mtime(p, anterior)
    assert grace.cargar_dataset_gws(str(p)) is not a
    d, meta = grace.extraer_gws_territorio(str(p), 4.5, -74.)
    assert meta["disponible"] and d["GWSa (cm)"].tolist() == [5., 6.]
    assert d["mes_nominal"].tolist() == ["2020-01", "2020-02"]
