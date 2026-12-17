import pandas as pd
import numpy as np
import pytest
from siams.oga_clima_datos import ARCHIVOS, LIATER, ENF, normalizar, resumir

LI = next(k for k in ARCHIVOS if 'LIATER' in k)
EN = next(k for k in ARCHIVOS if '2024' in k)
T = 'Temperatura (°C)'


def liater(fechas):
    return pd.DataFrame({'Date & Time': fechas, **{k:['10,0']*len(fechas) for k in LIATER}})


def test_decimal_y_presion():
    d = liater(pd.date_range('2025-01-01', periods=2, freq='15min'))
    d['Barometer - mm Hg'] = ['565,0','///']
    f = normalizar(d, LI)
    assert f.iloc[0]['Presión atmosférica (hPa)'] == pytest.approx(565*1.33322387415)
    assert pd.isna(f.iloc[1]['Presión atmosférica (hPa)'])


def test_enfermeria_fecha_y_unidades():
    d = pd.DataFrame({'fecha':[pd.Timestamp('2024-01-09')], 'hora':['18:41:41.844'],
                      **{' '+k:[10] for k in ENF}})
    f = normalizar(d, EN)
    assert f.fecha.iloc[0] == pd.Timestamp('2024-01-09 18:41:41.844')
    assert f.iloc[0][T] == 10


def test_limites_fisicos():
    d = liater(pd.date_range('2025-01-01', periods=2, freq='15min'))
    d['Hum - %'] = [-1, 101]; d['Rain - mm'] = [-1, np.inf]
    f = normalizar(d, LI)
    assert f['Humedad relativa (%)'].isna().all()
    assert f['Lluvia reportada (mm)'].isna().all()


def test_dia_completo_y_mes_incompleto():
    f = normalizar(liater(pd.date_range('2025-01-01', periods=24, freq='h')), LI)
    d,m,r,_ = resumir([f])
    assert d.loc[d.variable.eq(T),'valor'].iloc[0] == 10
    assert m.valor.isna().all()
    assert not d.variable.str.contains('Lluvia').any()
    assert len(r)==24


def test_mes_bisiesto_completo():
    f = normalizar(liater(pd.date_range('2024-02-01', periods=29*24, freq='h')), LI)
    _,m,_,_ = resumir([f])
    assert m.loc[m.variable.eq(T),'valor'].iloc[0] == 10
    assert m.dias_esperados.eq(29).all()


def test_duplicado_y_conflicto():
    fechas = pd.date_range('2025-01-01', periods=24, freq='h')
    f = normalizar(liater(fechas), LI)
    dup = f.iloc[[0]].copy()
    dup[T] = 20
    d,_,_,diag = resumir([f,dup])
    t = d.loc[d.variable.eq(T)].iloc[0]
    assert t.horas == 23 and pd.isna(t.valor)
    assert diag['conflictos_por_variable'][T] == 1
    assert d.loc[d.variable.eq('Humedad relativa (%)'),'registros'].iloc[0] == 24


def test_mismo_dia_horas_ponderadas():
    fechas = pd.date_range('2025-01-01', periods=24, freq='h').append(pd.DatetimeIndex(['2025-01-01 00:15']))
    f = normalizar(liater(fechas), LI)
    f.loc[f.fecha.dt.hour.eq(0),T] = 34
    d,_,_,_ = resumir([f])
    assert d.loc[d.variable.eq(T),'valor'].iloc[0] == 11


def test_cabecera_desconocida():
    with pytest.raises(ValueError):
        normalizar(pd.DataFrame({'a':[1]}), LI)


def test_rafaga_no_sobrerrepresenta_bloque():
    fechas = pd.date_range('2025-01-01', periods=24, freq='h').append(pd.DatetimeIndex(['2025-01-01 00:01','2025-01-01 00:02','2025-01-01 00:15']))
    f = normalizar(liater(fechas), LI)
    f.loc[f.fecha.dt.hour.eq(0),T] = 34
    f.loc[f.fecha.eq(pd.Timestamp('2025-01-01 00:15')),T] = 10
    d,_,_,_ = resumir([f])
    assert d.loc[d.variable.eq(T),'valor'].iloc[0] == 10.5


def test_lectura_fechas_mixtas(tmp_path):
    from siams.oga_clima import cargar_productos
    for n in ('diario','mensual','lluvia_registrada'):
        pd.DataFrame({'fecha':['2025-01-01 00:00:00','2025-01-01 00:10:00.123'],'valor':[1,2]}).to_csv(tmp_path/f'{n}.csv',index=False)
    assert cargar_productos(tmp_path)[2].fecha.dt.microsecond.tolist() == [0,123000]
