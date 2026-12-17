import numpy as np
import pandas as pd
import pytest
from siams.oga_analisis_consumo import (periodos_facturados,resumen_periodos,lluvia_anual,potencial_captacion,simular_tanque,CAMPUS)


def datos(periodos):
    return pd.DataFrame([dict(serie=CAMPUS,inicio=a,fin=b,valor_m3=v,control=c) for a,b,v,c in periodos])


def test_periodos_bimestrales_bisiesto():
    p=periodos_facturados(datos([('2024-01-01','2024-02-29',600,'')]),CAMPUS)
    assert p.dias_nominales.iloc[0]==60 and p.m3_dia_nominal.iloc[0]==10
    assert resumen_periodos(p,2).volumen_completo_m3.iloc[0]==600
    assert np.isnan(resumen_periodos(p,1).volumen_completo_m3.iloc[0])


def test_solapes_y_invalidos():
    p=periodos_facturados(datos([('2024-01-01','2024-02-29',600,''),('2024-02-01','2024-02-29',100,''),('2024-03-01','2024-03-31',-1,''),('2024-04-01','2024-04-30',1,'REVISAR'),('2024-05-01','2024-05-31',0,'')]),CAMPUS)
    assert p.volumen_m3.tolist()==[0]


def test_anios_comparables_sin_imputar():
    p=periodos_facturados(datos([('2023-01-01','2023-01-31',100,''),('2024-01-01','2024-01-31',150,''),('2026-01-01','2026-01-31',200,'')]),CAMPUS)
    r=resumen_periodos(p,1);assert r.variacion_pct.iloc[1]==50
    assert np.isnan(r.variacion_pct.iloc[-1]) and np.isnan(r.volumen_completo_m3.iloc[2])


def test_cobertura_incompleta():
    p=periodos_facturados(datos([('2024-01-01','2024-01-31',100,'')]),CAMPUS)
    r=resumen_periodos(p);assert r.volumen_observado_m3.iloc[0]==100 and np.isnan(r.volumen_completo_m3.iloc[0])


def test_lluvia_anual():
    s=pd.Series(1.,index=pd.date_range('2024-01-01','2024-12-31'))
    assert lluvia_anual(s,2024)==(366,366,366)
    assert np.isnan(lluvia_anual(s.iloc[:-1],2024)[0])


def test_captacion_y_meta():
    r=potencial_captacion(800,10000,.8,291800)
    assert r['captable_m3']==6400 and r['area_meta_m2']==45593.75
    assert potencial_captacion(800,1000000,.8,100)['sustitucion_max_pct']==100
    assert np.isnan(potencial_captacion(0,100,.8,100)['area_meta_m2'])
    with pytest.raises(ValueError): potencial_captacion(800,10000,1.1,291800)


def test_tanque_conservacion():
    s=pd.Series([10.,0.,0.,10.],index=pd.date_range('2024-01-01',periods=4))
    t=simular_tanque(s,1000,1,3,5)
    assert t.uso_m3.tolist()==[3,2,0,3]
    assert t.captacion_m3.sum()==pytest.approx(t.uso_m3.sum()+t.rebose_m3.sum()+t.almacenamiento_m3.iloc[-1])
    assert (t.uso_m3+t.deficit_m3).sum()==12


def test_tanque_rechaza_faltantes():
    s=pd.Series([1.,np.nan],index=pd.date_range('2024-01-01',periods=2))
    with pytest.raises(ValueError): simular_tanque(s,1000,1,3,5)
    with pytest.raises(ValueError): simular_tanque(s.dropna(),1000,1,3,-1)
