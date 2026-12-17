"""Casos sintéticos reproducibles, independientes de los archivos de campo."""
import math
import pandas as pd
import pytest
from siams import hidrogeoquimica_nucleo as hq
from siams.hidrogeoquimica_datos import analizar, normalizar_base


def muestra():
    # A pH 7, alcalinidad 2 meq/L; Ca=Mg=0.5 meq/L; Cl=1 meq/L.
    return {k: ('', v) for k, v in dict(ph=7, alcalinidad=2*hq.PEQ_CACO3,
        dureza_calcica=0.5*hq.PEQ_CACO3, dureza_magnesica=0.5*hq.PEQ_CACO3,
        cloruros=hq.MM['Cl'], sulfatos=0, nitratos_n=0, fluoruros=0).items()}


def test_medidos_no_se_sustituyen_por_cierre():
    p=muestra() | {'sodio': ('', hq.MM['Na']), 'potasio': ('', hq.MM['K']*2)}
    b=hq.balance(p)
    assert b['origen_nak']=='medido'
    assert b['nak_usado_meq']==pytest.approx(3)
    assert math.isnan(b['nak_dif_meq'])
    assert b['cationes']==pytest.approx(4)
    assert b['aniones']==pytest.approx(3)
    assert b['error_pct']==pytest.approx(100/7)


def test_ausentes_conservan_inferencia_historica():
    b=hq.balance(muestra())
    assert b['origen_nak']=='inferido'
    assert b['nak_usado_meq']==pytest.approx(2)
    assert b['nak_dif_meq']==pytest.approx(2)
    assert b['error_pct']==pytest.approx(-50)


def test_parcial_no_inventa_ion_faltante():
    b=hq.balance(muestra() | {'sodio': ('', hq.MM['Na'])})
    assert b['origen_nak']=='incompleto'
    assert b['cationes']==pytest.approx(2)
    assert math.isnan(b['nak_usado_meq'])
    assert math.isnan(b['ce_estimada'])


def test_exceso_cationico_no_se_corrige_con_cero():
    b=hq.balance(muestra() | {'dureza_calcica': ('', 5*hq.PEQ_CACO3)})
    assert b['origen_nak']=='no_inferible'
    assert b['error_pct']>0
    assert math.isnan(b['nak_usado_meq'])


@pytest.mark.parametrize('regla,esperado',[('0',1),('LD/2',2),('LD',3)])
def test_limite_deteccion(regla,esperado):
    b=hq.balance(muestra() | {'sodio': ('<', 2*hq.MM['Na']), 'potasio': ('', hq.MM['K'])},regla)
    assert b['origen_nak']=='reportado_LD'
    assert b['nak_usado_meq']==pytest.approx(esperado)


def test_carbonatos_negativos_no_publicados():
    with pytest.raises(ValueError, match='incompatibles'):
        hq.carbonatos(12,0)


def test_exportacion_procedencia_sin_mutar_base():
    p=muestra() | {'sodio': ('', hq.MM['Na']), 'potasio': ('', hq.MM['K'])}
    df=normalizar_base(pd.DataFrame([dict(informe='S1',parametro=k,signo=sg,valor=v) for k,(sg,v) in p.items()]))
    copia=df.copy(deep=True)
    r=analizar(df).iloc[0]
    assert r.origen_nak=='medido'
    assert r.nak_usado_meq==pytest.approx(2)
    assert math.isnan(r.nak_inferido_meq)
    pd.testing.assert_frame_equal(df,copia)


def test_conductividad_respeta_potasio_medido():
    na=hq.balance(muestra() | {'sodio': ('',hq.MM['Na']), 'potasio': ('',0)})
    k=hq.balance(muestra() | {'sodio': ('',0), 'potasio': ('',hq.MM['K'])})
    assert k['ce_estimada']-na['ce_estimada']==pytest.approx(hq.LAMBDA['K']-hq.LAMBDA['Na'])
