"""Regresiones del motor compartido, sin datos de campo ni Streamlit."""
import math

import numpy as np
import pandas as pd
import pytest

from siams.estadistica import (analizar_serie_tendencia, mann_kendall,
                               mann_kendall_hamed_rao as hr, pendiente_sen)


Y = [2, 4, 5, 3, 1, 2, 4, 8, 10, 8, 5, 3]
X = np.arange(2000, 2012)


def test_factor_con_signo_referencia_manual():
    # Sen = 19/60; rangos de los residuos calculados por ordenación manual.
    r = np.array([5, 8, 9, 6, 2, 3, 7, 11, 12, 10, 4, 1]) - 6.5
    rho3 = sum(a*b for a, b in zip(r[:-3], r[3:])) / sum(r*r)
    esperado = 1 + 2 * 9 * 8 * 7 * rho3 / (12*11*10)
    a = hr(Y, anios=X, max_lags=3)
    assert a['disponible'] and a['lags_significativos'] == [3]
    assert a['factor_varianza'] == pytest.approx(esperado)
    assert a['factor_varianza'] == pytest.approx(0.49669421487603305)
    assert a['p'] == pytest.approx(math.erfc(18/math.sqrt(2*esperado*(623/3))))
    assert a['p'] < mann_kendall(Y)['p']


def test_mk_sen_y_tau_se_conservan():
    a = hr(Y, anios=X, max_lags=3)
    b = mann_kendall(Y)
    assert (a['S'], a['tau'], a['var_S_original']) == (b['S'], b['tau'], b['var_S'])
    assert pendiente_sen(X,Y)['pendiente'] == pytest.approx(19/60)


def test_perfiles_de_rezagos_explicitos():
    y = [25,19,15,8,9,1,2,0,5,24,19,27,15,18,29,21,18,16,16,28]
    x = np.arange(20)
    a = hr(y, anios=x, max_lags=3)
    b = hr(y, anios=x)
    assert a['max_lags'] == 3 and b['max_lags'] == 17
    assert a['factor_varianza'] == 1 and b['factor_varianza'] == pytest.approx(0.707590027700831)
    assert b['lags_significativos'] == [6]
    assert hr(y)['p'] == pytest.approx(b['p'])


@pytest.mark.parametrize('x,y', [
    (X + (X>=2005), Y),  # año omitido
    (np.r_[X[:5], X[4], X[6:]], Y),  # repetido
    (X[::-1], Y),  # orden incorrecto
    (X+0.5, Y),  # no son años enteros
    (X, [*Y[:5], float('nan'), *Y[6:]]),  # hueco tras filtrar
    (X[:9], Y[:9]),  # muestra corta
    (X, [3]*12),  # sin varianza
])
def test_serie_anual_no_evaluable(x, y):
    a = hr(y, anios=x, max_lags=3)
    assert not a['disponible'] and a['motivo']
    assert math.isnan(a['p']) and a['significativa'] is None


def test_factor_no_positivo_no_se_reemplaza_por_uno():
    y = [0.4863814,-0.47739198,0.66933962,-1.38729454,1.66588843,
         -0.19093152,0.53434886,0.77655179,0.24475037,0.17981042]
    a = hr(y, anios=np.arange(10), max_lags=3)
    assert a['factor_varianza'] < 0 and not a['disponible']
    assert math.isnan(a['p']) and math.isnan(a['var_S'])


def test_recta_exacta_no_tiene_autocorrelacion_residual_espuria():
    a = hr(0.3 + np.arange(10)*0.1, anios=np.arange(10), max_lags=3)
    assert a['disponible'] and a['factor_varianza'] == 1 and a['lags_significativos'] == []


def test_sen_usa_distancia_temporal_real():
    assert pendiente_sen([2000, 2002, 2005], [0, 4, 10])['pendiente'] == pytest.approx(2)


def test_analisis_historico_no_comprime_huecos():
    x = np.r_[np.arange(2000,2005),np.arange(2006,2013)]
    d = pd.DataFrame({'Fecha': pd.to_datetime([f'{a}-01-01' for a in x]), 'Valor': np.arange(len(x))})
    _, r = analizar_serie_tendencia(d, 'mean')
    assert r['significativa'] and math.isnan(r['p_hamed_rao'])
    assert r['significativa_hamed_rao'] is None and r['motivo_hamed_rao']


@pytest.mark.parametrize('kw', [{'alpha':0}, {'alpha_acf':1}, {'max_lags':0}, {'max_lags':1.5}])
def test_configuracion_invalida(kw):
    with pytest.raises(ValueError):
        hr(Y, **kw)


def test_umbral_acf_es_independiente_de_alpha_mk():
    a = hr(Y, alpha=0.01, alpha_acf=0.05)
    b = hr(Y, alpha=0.05, alpha_acf=0.05)
    assert a['umbral_acf'] == b['umbral_acf'] and a['p'] == b['p']
