import numpy as np
import pandas as pd
import pytest
from siams.oga_analisis_hidraulica import (ajustar_escalones, eficiencia, serie_recuperacion,
    ajustar_recuperacion, sensibilidad, CESE, VENTANAS)


def test_escalones_tabla_oga():
    p,d=ajustar_escalones()
    assert p['B']==pytest.approx(.06876798)
    assert p['C']==pytest.approx(.00031306637)
    assert p['R2']==pytest.approx(.97895936)
    assert d.eficiencia_ajuste_pct.is_monotonic_decreasing


def test_escalones_sinteticos():
    q=np.array([10,20,30,40]); p,_=ajustar_escalones(q,.05*q+.001*q*q)
    assert p['B']==pytest.approx(.05)
    assert p['C']==pytest.approx(.001)


def test_eficiencia_rechaza_negativos():
    with pytest.raises(ValueError): eficiencia([1,2],1,-1)
    with pytest.raises(ValueError): eficiencia([0,2],1,1)


def test_escalones_rechaza_datos_invalidos():
    with pytest.raises(ValueError): ajustar_escalones([1,2,3],[1,np.nan,3])
    with pytest.raises(ValueError): ajustar_escalones([1,1,1],[1,2,3])


def test_recuperacion_sintetica():
    h=np.arange(1,169,1); x=np.log10(1+49/h)
    m=np.log(10)*2.127*86.4/(4*np.pi*7.1)
    d=pd.DataFrame({'horas':h,'log_t_tprima':x,'medicion':24+m*x})
    p,_=ajustar_recuperacion(d,6,24)
    assert p['T_m2_d']==pytest.approx(7.1)
    assert p['R2']==pytest.approx(1)
    assert p['n']==19


def test_recuperacion_ignora_referencia_constante():
    h=np.arange(1,169);x=np.log10(1+49/h)
    d=pd.DataFrame({'horas':h,'log_t_tprima':x,'medicion':4*x+24})
    a,_=ajustar_recuperacion(d,6,24)
    d.medicion+=10
    b,_=ajustar_recuperacion(d,6,24)
    assert a['T_m2_d']==pytest.approx(b['T_m2_d'])


def test_recuperacion_excluye_cese_y_duplicados():
    fechas=pd.Timestamp(CESE)+pd.to_timedelta([-1,0,1,2,2,3],unit='h')
    d=pd.DataFrame({'archivo':'a','fecha':fechas,'profundidad_m_original':[1,2,3,4,5,6]})
    r=serie_recuperacion(d)
    assert r.horas.tolist()==[1,3]
    assert r.log_t_tprima.iloc[0]==pytest.approx(np.log10(50))


def test_recuperacion_rechaza_pendiente_negativa():
    h=np.arange(1,10);x=np.log10(1+49/h)
    d=pd.DataFrame({'horas':h,'log_t_tprima':x,'medicion':-x})
    with pytest.raises(ValueError): ajustar_recuperacion(d,1,9)
    with pytest.raises(ValueError): ajustar_recuperacion(d,0,9)


def test_sensibilidad_registra_ventanas_sin_datos():
    d=pd.DataFrame({'horas':[1,2,3],'log_t_tprima':[3,2,1],'medicion':[3,2,1]})
    r=sensibilidad(d)
    assert len(r)==len(VENTANAS)
    assert not r.estado.eq('Exploratorio').any()
