"""Regresiones científicas R8: pares válidos, KGE y mes nominal GRACE."""
import numpy as np
import pandas as pd
import pytest

from siams.estadistica import kge_2009, kge_2012, componentes_kge
from siams.grace_analisis import combinar_grace_lluvia, indicadores_diarios, metricas_pares, pod_far_diario
from siams.chingaza_datos import comparar_precipitacion_mensual
from siams.precipitacion_satelital_datos import nasa_mensual


def test_kge_2009_distingue_amplitud_de_coeficiente_de_variacion():
    o = np.arange(1., 13.)
    e = 2 * o
    esperado = 1 - np.sqrt(2.)
    assert kge_2009(o, e) == pytest.approx(esperado)
    assert metricas_pares(pd.Series(o), pd.Series(e))['kge_2009'] == pytest.approx(esperado)
    assert indicadores_diarios(pd.Series(o), pd.Series(e))['kge_2009'] == pytest.approx(esperado)
    assert indicadores_diarios(pd.Series(o), pd.Series(e))['kge'] == pytest.approx(0.)
    assert metricas_pares(pd.Series(o), pd.Series(e))['kge_2012'] == pytest.approx(0.)
    assert kge_2012(o, e) == pytest.approx(0.)
    comp = componentes_kge(o, e)
    assert [comp['r'], comp['beta'], comp['alpha'], comp['gamma']] == pytest.approx([1, 2, 2, 1])
    t = pd.DataFrame({'Observada': o, 'Doble': e}, index=pd.date_range('2020-01-01', periods=12, freq='MS'))
    assert comparar_precipitacion_mensual(t).iloc[0]['KGE 2009'] == pytest.approx(esperado)
    assert comparar_precipitacion_mensual(t).iloc[0]['KGE 2012'] == pytest.approx(0.)


@pytest.mark.parametrize('o,e', [([1., 1., 1.], [2., 3., 4.]), ([1., 2., 3.], [0., 0., 0.]), ([0., 0., 0.], [1., 2., 3.])])
def test_kge_indefinido_con_series_constantes(o, e):
    assert np.isnan(kge_2009(o, e))
    assert np.isnan(kge_2012(o, e))


def test_kge_no_incluye_sentinelas_y_pares_no_finitos():
    o = pd.Series([1., 2., 3., -999., 4., np.inf, 5.])
    e = pd.Series([1., 2., 3., 5., -1., 8., np.nan])
    m = metricas_pares(o, e, min_kge=3)
    assert m['n'] == 3
    assert m['kge_2009'] == pytest.approx(1.)
    assert m['kge_2012'] == pytest.approx(1.)
    assert m['rmse_mm_mes'] == 0
    assert pod_far_diario(o, e)['n'] == 3
    assert np.isnan(kge_2009(o, e, min_pares=4))
    assert np.isnan(kge_2012(o, e, min_pares=4))


def test_kge_rechaza_longitudes_distintas():
    with pytest.raises(ValueError):
        kge_2009([1, 2, 3], [1, 2])


@pytest.mark.parametrize('faltante', [np.nan, -999., np.inf])
def test_lluvia_28_de_29_dias_no_es_total_mensual(faltante):
    dias = pd.date_range('2024-01-01', '2024-02-29', freq='D')
    n = pd.DataFrame({'fecha': dias, 'precipitacion_mm_dia': 1.})
    n.loc[n.fecha.eq('2024-02-10'), 'precipitacion_mm_dia'] = faltante
    g = pd.DataFrame({'nominal_month': ['2024-01', '2024-02'], 'GWSA_B_standard_cm': [1., 2.], 'GWSA_A_original_cm': [1., 2.]})
    p = pd.DataFrame({'fecha': ['2024-01', '2024-02'], 'precipitacion_mm_mes': [31., 29.]})
    x = combinar_grace_lluvia(g, p, n)
    assert x.NASA_POWER_mm_mes.iloc[0] == 31.
    assert pd.isna(x.NASA_POWER_mm_mes.iloc[1])
    assert pd.isna(nasa_mensual(n, hoy='2024-03-01').iloc[1])


def test_lluvia_dia_duplicado_no_se_suma_dos_veces():
    d = pd.DataFrame({'fecha': ['2024-01-01', '2024-01-01'], 'precipitacion_mm_dia': [1., 2.]})
    with pytest.raises(ValueError):
        nasa_mensual(d, hoy='2024-02-01')


def test_ggdi_mes_nominal_y_mes_sin_referencia():
    from siams.grace import calcular_ggdi, climatologia_gws
    # Solución nominal de diciembre cuyo centro cae el 1 de enero siguiente.
    d = pd.DataFrame({'Fecha': pd.to_datetime(['2020-01-01','2020-12-20','2021-01-20','2022-01-20','2022-02-20']),
                      'mes_nominal': ['2019-12','2020-12','2021-01','2022-01','2022-02'],
                      'GWSa (cm)': [0., 4., 10., 14., 99.]})
    c = climatologia_gws(d).set_index('Mes_num')['GWSa (cm)']
    assert c.loc[12] == 2 and c.loc[1] == 12
    x, m = calcular_ggdi(d)
    assert m['disponible'] and m['registros_sin_referencia'] == 1
    assert x.Fecha.dt.strftime('%Y-%m').tolist() == ['2019-12','2020-12','2021-01','2022-01']
    assert x['GSD (cm)'].tolist() == [-2., 2., -2., 2.]
    assert x.GGDI.std(ddof=1) == pytest.approx(1.)
    assert d['GWSa (cm)'].iloc[-1] == 99.


def test_ggdi_no_fabrica_referencia_con_meses_distintos():
    from siams.grace import calcular_ggdi
    d = pd.DataFrame({'Fecha': pd.to_datetime(['2020-01-01','2021-02-01']), 'GWSa (cm)': [1., 2.]})
    x, m = calcular_ggdi(d)
    assert x.empty and not m['disponible']


def test_ggdi_no_duplica_mes_nominal():
    from siams.grace import calcular_ggdi
    d = pd.DataFrame({'Fecha': pd.to_datetime(['2020-01-01','2020-01-20','2021-01-01']), 'GWSa (cm)': [1., 2., 3.]})
    x, m = calcular_ggdi(d)
    assert x.empty and not m['disponible'] and 'repetidos' in m['motivo']


def test_kge_2012_sesgo_aditivo_y_variabilidad():
    o = np.array([1., 2., 3., 4.])
    e = o + 2.5
    m = componentes_kge(o, e)
    assert m['alpha'] == pytest.approx(1.)
    assert m['beta'] == pytest.approx(2.)
    assert m['gamma'] == pytest.approx(.5)
    assert m['kge_2012'] == pytest.approx(1 - np.sqrt(1.25))
    assert m['kge_2009'] == pytest.approx(0.)


def test_kge_2012_correlacion_negativa_no_se_recorta():
    assert kge_2012([1., 2., 3.], [3., 2., 1.]) == pytest.approx(-1.)


def test_kge_ambas_versiones_sin_pares():
    m = indicadores_diarios(pd.Series([], dtype=float), pd.Series([], dtype=float))
    assert np.isnan(m['kge_2012']) and np.isnan(m['kge_2009'])
    assert np.isnan(m['gamma'])


def test_tabla_metricas_publica_ambas_versiones_y_componentes():
    from siams.grace_analisis import tabla_metricas
    o = np.arange(1., 13.)
    t = pd.DataFrame({'IDEAM_mm_mes': o, **{k: 2*o for k in ['CHIRPS_v3_mm_mes', 'CHIRPS_v2_mm_mes', 'IMERG_Final_V07_mm_mes', 'NASA_POWER_mm_mes']}})
    m = tabla_metricas(t)
    assert np.allclose(m['KGE 2012'], 0)
    assert np.allclose(m['KGE 2009'], 1 - np.sqrt(2))
    assert np.allclose(m['Gamma (CV)'], 1)
