"""Casos sintéticos del IRCA académico parcial (Resolución 2115/2007)."""
import math
import pytest
from siams import hidrogeoquimica_nucleo as hq


def test_puntajes_cuadro_6():
    assert [x[2] for x in hq.IRCA] == [6,15,1.5,15,1,1,1,1,1,1,1,1,1,1.5,1,1,3,3,1,3,15,25]


@pytest.mark.parametrize('codigo,ld,esperado', [('cloro_libre',.2,'no cumple'),('cloro_libre',.3,'no concluyente'),('cloro_libre',.5,'no concluyente'),('ph',6,'no cumple'),('ph',6.5,'no concluyente'),('ph',8,'no concluyente'),('turbiedad',2,'cumple'),('turbiedad',3,'no concluyente')])
def test_censura(codigo,ld,esperado):
    assert hq.evaluar(codigo,'<',ld)[0] == esperado


def test_no_hay_puntaje():
    _, r = hq.irca_muestra({'conductividad':('',100)})
    assert math.isnan(r['irca']) and math.isnan(r['irca_max'])
    assert r['nivel'] == r['nivel_max'] == 'No calculable'
    assert r['cobertura_puntaje_pct'] == 0


def test_rango_parcial():
    _, r = hq.irca_muestra({'turbiedad':('',3),'color_aparente':('<',20),'ph':('',7)})
    assert r['irca'] == pytest.approx(66.7)
    assert r['irca_max'] == pytest.approx(93.3)
    assert r['cobertura_puntaje_pct'] == 22.5
    assert r['nivel'] == 'Alto' and r['nivel_max'] == 'Inviable sanitariamente'


@pytest.mark.parametrize('signo,valor',[('',float('nan')),('',float('inf')),('',-1),('>',3),('<',0)])
def test_invalido_no_se_contabiliza(signo,valor):
    t,r=hq.irca_muestra({'turbiedad':(signo,valor),'ph':('',7)})
    assert t.loc[t.codigo=='turbiedad','estado'].item() == 'no válido'
    assert r['parametros_invalidos'] == 1
    assert r['suma_analizadas'] == 1.5
    assert r['irca'] == 0


@pytest.mark.parametrize('valor,nivel',[(0,'Sin riesgo'),(5,'Sin riesgo'),(5.1,'Bajo'),(14,'Bajo'),(14.1,'Medio'),(35,'Medio'),(35.1,'Alto'),(80,'Alto'),(80.1,'Inviable sanitariamente'),(100,'Inviable sanitariamente'),(float('nan'),'No calculable'),(101,'No calculable')])
def test_categorias(valor,nivel):
    assert hq.nivel(valor) == nivel


def test_nitrato_nitrito_unidades():
    assert hq.evaluar('nitratos_n','',2)[0] == 'cumple'
    assert hq.evaluar('nitratos_n','',3)[0] == 'no cumple'
    assert hq.evaluar('nitritos_n','',.04)[0] == 'no cumple'
