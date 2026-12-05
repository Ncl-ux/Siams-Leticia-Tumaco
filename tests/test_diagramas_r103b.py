import math
import pytest
from siams import hidrogeoquimica_nucleo as hq
from siams.hidrogeoquimica_diagramas import coordenadas_piper, coordenadas_stiff, valores_gibbs


@pytest.mark.parametrize('cation,anion,vertice', [
    ((1,0,0),(1,0,0),(.6,1.2)),
    ((0,0,1),(0,1,0),(1.6,1.2)),
    ((1,0,0),(0,1,0),(1.1,2.2)),
    ((0,0,1),(1,0,0),(1.1,.2)),
])
def test_piper_vertices(cation, anion, vertice):
    _, _, rombo = coordenadas_piper(*cation, *anion)
    assert rombo == pytest.approx((vertice[0],vertice[1]*math.sqrt(3)/2))


def test_piper_invariante_a_escala():
    a=coordenadas_piper(1,2,3,4,5,6)
    b=coordenadas_piper(10,20,30,12,15,18)
    for x,y in zip(a,b): assert x==pytest.approx(y)


@pytest.mark.parametrize('valores', [(0,0,0,1,1,1),(-1,2,3,4,5,6),(math.nan,2,3,4,5,6)])
def test_piper_invalidos(valores):
    with pytest.raises(ValueError): coordenadas_piper(*valores)


def test_stiff_poligono():
    x,y=coordenadas_stiff(1,2,3,4,5,6)
    assert x==[-3,-1,-2,6,4,5,-3]
    assert y==[2,1,0,0,1,2,2]


def muestra():
    return {k: ('',v) for k,v in dict(ph=10, alcalinidad=5*hq.PEQ_CACO3,
        dureza_calcica=2*hq.PEQ_CACO3,dureza_magnesica=hq.PEQ_CACO3,
        cloruros=hq.MM['Cl']*2,sulfatos=0,nitratos_n=0,fluoruros=0,
        sodio=hq.MM['Na'],potasio=0,solidos_totales=100,sst=20).items()}


def test_gibbs_moles_no_equivalentes_ni_carbonato():
    p=muestra(); b=hq.balance(p)
    cat, an, sdt=valores_gibbs(p,b)
    assert cat==pytest.approx(.5)
    assert an==pytest.approx(2/(2+b['carb']['hco3_mmol']))
    assert b['meq']['CO3']>0
    assert sdt==80


@pytest.mark.parametrize('regla,cl,sdt',[('0',0,100),('LD/2',1,90),('LD',2,80)])
def test_gibbs_respeta_ld(regla,cl,sdt):
    p=muestra() | {'cloruros':('<',2*hq.MM['Cl']),'sst':('<',20)}
    b=hq.balance(p,regla)
    _,an,sol=valores_gibbs(p,b,regla)
    assert an==pytest.approx(cl/(cl+b['meq']['HCO3']))
    assert sol==sdt


def test_gibbs_sdt_no_positivo():
    p=muestra() | {'sst':('',101)}
    assert valores_gibbs(p,hq.balance(p)) is None


def test_gibbs_nak_incompleto():
    p=muestra(); del p['potasio']
    cat, an, _=valores_gibbs(p,hq.balance(p))
    assert math.isnan(cat) and 0<=an<=1
