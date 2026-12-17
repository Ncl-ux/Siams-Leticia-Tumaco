from pathlib import Path
import pandas as pd
import pytest
from siams.oga_fq_datos import MAPA, calcular, parametros, leer_isotopos, leer_laboratorio


def muestra():
    datos={'pH':('Unidades','7'),'Alcalinidad total':('mg/L CaCO3','50'),'Dureza Cálcica':('mg/L CaCO3','50'),'Dureza Magnésica':('mg/L CaCO3','20'),'Sodio':('mg/L Na','10'),'Potasio':('mg/L K','<1'),'Cloruros':('mg/L Cl -','10'),'Sulfatos':('mg/L SO4 =','20'),'Nitratos':('mg/L N- NO3 -','1'),'Fluoruros':('mg/L F-','0.1'),'SólidosTotales':('mg/L','100'),'Sólidos Suspendidos Totales':('mg/L','10')}
    return pd.DataFrame([dict(parametro=k,unidad=u,resultado=v) for k,(u,v) in datos.items()])


def test_calculo():
    v=calcular(muestra());assert v is not None and v['origen_nak']=='reportado_LD'
    assert v['Ca']==pytest.approx(50/50.043)
    assert v['gibbs'][2]==90


def test_no_inferir():
    d=muestra();assert calcular(d[d.parametro!='Sodio']) is None


def test_unidad_incorrecta():
    d=muestra();d.loc[d.parametro=='Dureza Cálcica','unidad']='mg/L Ca';assert calcular(d) is None


def test_nitrato_como_n():
    assert parametros(muestra())['nitratos_n']==('',1.)


def test_limite_superior():
    d=muestra();d.loc[d.parametro=='Sodio','resultado']='>10';assert calcular(d) is None


def test_gibbs_censurado():
    d=muestra();d.loc[d.parametro=='SólidosTotales','resultado']='<100';assert calcular(d)['gibbs'] is None


def test_isotopos(tmp_path):
    p=tmp_path/'i.csv';pd.DataFrame(dict(muestra=['a','b'],fecha=['2023-01-01','2023-01-02'],d2H_original=['-60','NA'],d18O_original=['-9','-'])).to_csv(p,index=False)
    d=leer_isotopos(p);assert d.par.tolist()==[True,False];assert d.exceso_d.iloc[0]==12


def test_tipo_original(tmp_path):
    p=tmp_path/'l.csv';pd.DataFrame(dict(informe=['38144'],fecha=['2023-01-31'],parametro=['pH'],tipo=['LLUVIA'])).to_csv(p,index=False)
    d=leer_laboratorio(p);assert d.tipo.iloc[0]=='LLUVIA';assert d.tipo_revision.iloc[0]=='Por conciliar'
