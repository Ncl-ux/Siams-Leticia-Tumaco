import pandas as pd
import pytest
from siams.oga_analisis_piezometria import (medianas_diarias, resumen_anual, resumen_mensual,
    comparar_anios, similitud_puntos)


def datos():
    d = pd.DataFrame([('A','2024-02-28 00:00',2,True,''),('A','2024-02-28 10:00',4,True,'manual'),
                      ('A','2024-02-28 11:00',99,False,''),('A','2024-02-29 00:00',7,True,''),
                      ('A','2025-02-28 00:00',4,True,''),('A','2025-03-01 00:00',6,True,''),
                      ('B','2024-02-28 01:00',3.04,True,''),('B','2024-02-29 01:00',10,True,'')],
                     columns=['id','fecha','profundidad_m','graficable','metodo'])
    d.fecha = pd.to_datetime(d.fecha)
    return d


def test_mediana_diaria_y_exclusion():
    d = medianas_diarias(datos()); r=d.iloc[0]
    assert r.profundidad_m == 3 and r.registros == 2 and r.sin_metodo == 1
    assert len(d)==6


def test_anual_bisiesto_y_pocos_dias():
    r=resumen_anual(medianas_diarias(datos())).iloc[0]
    assert r.dias_calendario==366 and r.dias==2
    assert r.cobertura_pct == pytest.approx(200/366)
    assert pd.isna(r.p10_m)


def test_mensual_bisiesto():
    r=resumen_mensual(medianas_diarias(datos())).iloc[0]
    assert r.dias_calendario==29 and r.mediana_m==5


def test_pares_no_imputan_bisiesto_ni_otro_mes():
    r=comparar_anios(medianas_diarias(datos()),'A',2024,2025,(2,2))
    assert r.mes_dia.tolist()==['02-28'] and r.delta_m.tolist()==[1]


def test_comparacion_sin_solape():
    assert comparar_anios(medianas_diarias(datos()),'A',2024,2025,(3,3)).empty


def test_anios_invalidos():
    with pytest.raises(ValueError): comparar_anios(medianas_diarias(datos()),'A',2025,2024)


def test_similitud_todos_los_puntos():
    r=similitud_puntos(medianas_diarias(datos()),['A','B'],2024,.05)
    assert r.similares.tolist()==[True,False]
    assert r.rango_m.tolist()==pytest.approx([.04,3])
    assert similitud_puntos(medianas_diarias(datos()),['A','B','C'],2024).empty


def test_sin_datos():
    d=medianas_diarias(datos().iloc[:0]); assert d.empty
    assert resumen_anual(d).empty and resumen_mensual(d).empty


def test_percentiles_dias_igualmente_ponderados():
    d=pd.DataFrame({'id':'A','dia':pd.date_range('2025-01-01',periods=10),'profundidad_m':range(10),'registros':[1000]+[1]*9,'sin_metodo':0})
    r=resumen_anual(d).iloc[0]
    assert r.mediana_m==4.5 and r.amplitud_p90_p10_m==pytest.approx(7.2)
