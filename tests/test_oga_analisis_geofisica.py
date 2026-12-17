import numpy as np
import pandas as pd
import pytest
from siams.oga_analisis_geofisica import respuesta, ajustar, observaciones, solapes, resumen


def sintetico(rho1=100,rho2=25,h=2):
    a=np.array([1.5,2,4,6,8,10,12,15,20,30,30,40,50,75,75,100,150])
    mn=np.array([1]*10+[10]*4+[25]*3)
    return pd.DataFrame({'ab2_m':a,'mn_m':mn,'resistividad_original':respuesta(a,mn,rho1,rho2,h),'sev':'SEV00'})


def test_homogeneo():
    assert np.allclose(respuesta([2,10,100],[1,2,25],60,60,3),60)


def test_asintotas_y_sentido():
    r=respuesta([.01,1,10,10000],[.001,.1,1,10],100,25,2)
    assert r[0]==pytest.approx(100,rel=1e-6)
    assert r[-1]==pytest.approx(25,rel=1e-5)
    assert np.all(np.diff(r)<0)
    assert np.all(np.diff(respuesta([.01,1,10,10000],[.001,.1,1,10],25,100,2))>0)


def test_mn_finito():
    a=30.; h=12.; rho1=50.; rho2=150.; k=.5
    for mn in [1,10,25]:
        r,s=a-mn/2,a+mn/2
        esperado=rho1*(1+2*sum(k**n*(1/np.hypot(r,2*n*h)-1/np.hypot(s,2*n*h))/(1/r-1/s) for n in range(1,161)))
        assert respuesta([a],[mn],rho1,rho2,h)[0]==pytest.approx(esperado)


def test_recupera_modelo_sintetico():
    p,q,s=ajustar(sintetico())
    assert p['h_m']==pytest.approx(2,rel=.10)
    assert p['rho1_ohm_m']==pytest.approx(100,rel=.05)
    assert p['rho2_ohm_m']==pytest.approx(25,rel=.05)
    assert p['error_factor_pct']<2
    assert p['h_min_m']<=p['h_m']<=p['h_max_m']
    assert len(q)==17 and len(s)==2


def test_no_reinterpreta_homogeneo():
    p,_,_=ajustar(sintetico(50,50))
    assert p['estado']=='Exploratorio; revisar'
    assert p['sensibilidad_limite']


def test_geometria_y_valores_invalidos():
    with pytest.raises(ValueError): respuesta([1],[2],100,25,2)
    with pytest.raises(ValueError): respuesta([1],[.2],100,0,2)
    with pytest.raises(ValueError): respuesta([1],[.2],100,1,2)
    d=pd.DataFrame({'ab2_m':[1,3,4,5],'mn_m':[2,1,1,1],'resistividad_original':[3,'ASFALTO',-5,20]})
    assert len(observaciones(d))==1
    with pytest.raises(ValueError): ajustar(d)


def test_solapes_preservados_y_alerta():
    d=sintetico();d.loc[10,'resistividad_original']*=5
    p,q,s=ajustar(d)
    assert len(q)==len(d)
    assert s.razon.max()>4
    assert p['estado']=='Exploratorio; revisar'


def test_resumen_no_mezcla_sondeos():
    d=sintetico();d2=d.copy();d2['sev']='SEV01'
    r=resumen(pd.concat([d,d2]))
    assert list(r.sev)==['SEV00','SEV01']
    assert list(r.n)==[17,17]
