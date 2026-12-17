import pandas as pd
import pytest
from siams.oga_analisis_facies import (porcentajes, dominante, facies_informes, conductividad, isotopos_por_punto, diferencias_misma_fecha, _composicion)
from siams.oga_fq_datos import parametros
from test_oga_fq import muestra


def test_dominancia():
    assert dominante(porcentajes({'Ca':2,'Mg':1}))=='Ca'
    assert dominante(porcentajes({'Ca':1,'Mg':1}))=='Mixta'
    with pytest.raises(ValueError): porcentajes({'Ca':-1,'Mg':2})


def datos():
    return muestra().assign(informe='a',punto='PA01',fecha=pd.Timestamp('2023-01-01'),tipo_revision='SUBTERRÁNEA')


def test_normalizacion_separada():
    r=_composicion(parametros(datos()),'LD/2')
    assert sum(r[k] for k in ('Ca','Mg','Na+K'))==pytest.approx(100)
    assert sum(r[k] for k in ('HCO3+CO3','Cl','SO4'))==pytest.approx(100)
    assert r['minoritarios_pct']>0


def test_identidad():
    f=facies_informes(datos().assign(tipo_revision='Por conciliar'))
    assert f.estado.iloc[0]=='Identidad por conciliar'


def test_incompleta():
    d=datos();f=facies_informes(d[d.parametro!='Sodio'])
    assert f.estado.iloc[0]=='Composición incompleta o inválida'
    assert pd.isna(f.facies.iloc[0])


def test_sensibilidad():
    d=datos();d.loc[d.parametro=='Potasio','resultado']='<100'
    f=facies_informes(d,100)
    assert f.estado.iloc[0]=='Sensible al tratamiento de LD'
    assert f.facies_0.iloc[0]!=f.facies_LD.iloc[0]


def test_conductividad():
    d=pd.DataFrame(dict(informe=['a','b','c'],punto=['PA01']*3,fecha=['2023-01-01']*3,tipo_revision=['SUBTERRÁNEA','SUBTERRÁNEA','Por conciliar'],parametro=['Conductividad Específica']*3,unidad=['µS/cm 25oC']*3,resultado=['123,5','<2','100']))
    assert conductividad(d).ce.tolist()==[123.5]


def iso():
    return pd.DataFrame(dict(muestra=['a','b','c','d'],punto=['PA01','PA02','PA01','Lluvia'],fecha=pd.to_datetime(['2023-01-01','2023-01-01','2023-02-01','2023-01-01']),par=[True,True,False,True],d18O=[-9,-8,None,-5],d2H=[-60,-55,None,-30],exceso_d=[12,9,None,10]))


def test_pares():
    r=isotopos_por_punto(iso()); assert r.n.tolist()==[1,1]
    q=diferencias_misma_fecha(iso(),'PA01','PA02'); assert q.delta_d18O.tolist()==[-1];assert q.delta_d2H.tolist()==[-5]


def test_duplicado():
    d=iso();d=pd.concat([d,d.iloc[:1]],ignore_index=True)
    assert diferencias_misma_fecha(d,'PA01','PA02').empty
