"""Regresiones del perfil de calendario y pruebas de cambio."""
import numpy as np
import pandas as pd
import pytest
from siams.estadistica import (agregar_serie_anual, analizar_serie_tendencia,
    evaluar_homogeneidad, prueba_pettitt, prueba_snht, _snht_t)


def serie(fechas, valores=1.):
    return pd.DataFrame({'Fecha': pd.to_datetime(fechas), 'Valor': valores})


def test_diario_bisiesto_y_falta_interna():
    d=serie(pd.date_range('2000-01-01','2002-12-31'))
    d=d[d.Fecha.ne('2001-07-15')]
    a=agregar_serie_anual(d,'sum',frecuencia='diaria')
    assert a.Año.tolist()==[2000,2002] and a.Valor.tolist()==[366.,365.]
    assert a.N.tolist()==[366,365]


def test_todos_los_anios_parciales_no_se_convierten_en_totales():
    d=serie([f'{a}-{m:02d}-01' for a in range(2000,2010) for m in range(1,10)])
    assert len(agregar_serie_anual(d,'sum'))==10  # perfil legado, reproducible
    assert agregar_serie_anual(d,'sum',frecuencia='mensual').empty
    assert analizar_serie_tendencia(d,'sum',frecuencia='mensual')[1] is None


def test_mensual_media_ponderada_y_bisiesto():
    d=serie(pd.date_range('2024-01-01',periods=12,freq='MS'), [0,100]+[0]*10)
    assert agregar_serie_anual(d,'mean',frecuencia='mensual').Valor.item()==pytest.approx(2900/366)
    assert agregar_serie_anual(d,'sum',frecuencia='mensual').Valor.item()==100


@pytest.mark.parametrize('valor',[float('nan'),float('inf'),-999.,'sin dato'])
def test_faltante_o_lluvia_invalida_no_suma(valor):
    d=serie(pd.date_range('2023-01-01',periods=12,freq='MS'))
    d['Valor']=d.Valor.astype(object); d.loc[3,'Valor']=valor
    assert agregar_serie_anual(d,'sum',frecuencia='mensual').empty


@pytest.mark.parametrize('frecuencia,fechas',[
    ('diaria',['2024-01-01','2024-01-01 01:00']),
    ('mensual',['2024-01-01','2024-01-02']),
    ('anual',['2024-01-01','2024-12-31']),
])
def test_periodos_duplicados(frecuencia,fechas):
    with pytest.raises(ValueError,match='duplicados'):
        agregar_serie_anual(serie([pd.Timestamp(f) for f in fechas]),'sum',frecuencia=frecuencia)


def test_agregados_anuales_prevalidados():
    a=agregar_serie_anual(serie(['2020-01-01','2022-01-01'],[10,20]),'sum',frecuencia='anual')
    assert a.Año.tolist()==[2020,2022] and a.Valor.tolist()==[10,20]


@pytest.mark.parametrize('y',[[1,2,3,4,5], [3,1,1,3,2,4,4], [5,4,3,2,1]])
def test_pettitt_rangos_equivalen_a_pares(y):
    u=[sum(np.sign(a-b) for a in y[:k] for b in y[k:]) for k in range(1,len(y))]
    r=prueba_pettitt(y)
    assert r['K']==max(abs(v) for v in u) and r['indice']==int(np.argmax(np.abs(u)))


def test_snht_equivalencia_formulacion_directa():
    y=np.array([1.,3.,2.,5.,7.,4.,6.]); z=(y-y.mean())/y.std(ddof=1)
    t=[k*z[:k].mean()**2+(len(z)-k)*z[k:].mean()**2 for k in range(1,len(z))]
    v,i=_snht_t(y)
    assert v==pytest.approx(max(t)) and i==int(np.argmax(t))


def test_constante_no_tiene_corte_ficticio():
    y=[7]*10; h=evaluar_homogeneidad(range(2000,2010),y)
    assert prueba_pettitt(y)['indice'] is None
    assert prueba_snht(y)['indice'] is None and np.isnan(h['snht_p'])
    assert h['anio_cambio'] is None and h['anio_cambio_snht'] is None
    assert h['dictamen'].startswith('No evaluable')


def test_intervalo_cambio_con_hueco():
    x=[2000,2001,2002,2003,2004,2008,2009,2010,2011,2012]
    h=evaluar_homogeneidad(x,[1,2,1,2,1,10,11,10,11,10])
    assert h['ultimo_anio_antes_pettitt']==2004 and h['anio_cambio']==2008
    assert h['anios_faltantes']==3


@pytest.mark.parametrize('x',[[1,2,2,4,5],[5,4,3,2,1],[1,2,3.5,4,5]])
def test_eje_anual_invalido(x):
    with pytest.raises(ValueError,match='años'):
        evaluar_homogeneidad(x,[1,2,3,4,5])


def test_simulaciones_no_positivas():
    with pytest.raises(ValueError,match='simulación'):
        prueba_snht([1,2,3,4,5],simulaciones=0)


@pytest.mark.parametrize('fuente,hoja,esperada',[
    ('NASA POWER','Datos_diarios','diaria'),
    ('IDEAM','P_diaria','diaria'),
    ('IDEAM','P_mensual','mensual'),
    ('IDEAM · exploratorio','estación · años completos','anual'),
    ('GRACE/GRACE-FO + GLDAS','NetCDF',None),
    ('IDEAM','Datos',None),
])
def test_frecuencia_por_fuente_no_por_densidad(fuente,hoja,esperada):
    from siams.estadistica import frecuencia_climatica
    assert frecuencia_climatica({'fuente':fuente,'hoja':hoja})==esperada
