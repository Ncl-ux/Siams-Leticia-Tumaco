import numpy as np
import pandas as pd
import pytest
from siams.oga_analisis_recarga import serie_diaria, ocurrencia_liater, pares_respuesta, correlaciones, cargar_lluvias


def test_dias_faltantes_y_negativos():
    s=serie_diaria(['2025-01-01','2025-01-03','2025-01-04'],[0,2,-1],True)
    assert s.iloc[0]==0 and s.iloc[2]==2 and s.isna().sum()==2

@pytest.mark.parametrize('f',[['2025-01-01','2025-01-01'],['2025-01-01 01:00','2025-01-02']])
def test_fechas_invalidas(f):
    with pytest.raises(ValueError): serie_diaria(f,[0,1])


def test_liater_franjas_y_no_suma():
    f=pd.date_range('2025-01-01',periods=192,freq='15min')
    d=pd.DataFrame({'fecha':f,'valor':0.,'estacion':'LIATER Atmósfera','variable':'Lluvia reportada (mm)'})
    d.loc[5,'valor']=3
    assert ocurrencia_liater(d).tolist()==[1,0]
    assert np.isnan(ocurrencia_liater(d.drop(index=100)).iloc[1])


def test_rezago_y_signo():
    f=pd.date_range('2025-01-01',periods=100)
    rng=np.random.default_rng(2); l=pd.Series(rng.uniform(0,10,100),index=f)
    d=10-l.shift(2).fillna(0).cumsum()/100
    p=pares_respuesta(d,l,f[5],f[-1],1,4)
    r=correlaciones(p)
    assert r.loc[r.pearson.idxmax(),'rezago_d']==2
    assert r.pearson.max()==pytest.approx(1)
    assert (r.n==len(p)).all()


def test_no_cruza_dias_faltantes():
    f=pd.date_range('2025-01-01',periods=12); d=pd.Series(np.arange(12),index=f,dtype=float); l=d.copy()
    d.iloc[5]=np.nan; l.iloc[1]=np.nan
    p=pares_respuesta(d,l,f[0],f[-1],3,2)
    assert p.index.tolist()==list(f[7:])
    assert p.ascenso_m.eq(-1).all()


def test_constantes_y_minimo():
    p=pd.DataFrame({'ascenso_m':range(40),'lag_0':1,'lag_1':range(40)})
    r=correlaciones(p)
    assert np.isnan(r.pearson.iloc[0]) and r.pearson.iloc[1]==pytest.approx(1)
    assert correlaciones(p.iloc[:29]).pearson.isna().all()


def test_fuentes_ausentes(tmp_path):
    f,n=cargar_lluvias(tmp_path); assert not f and len(n)==3


def test_ideam_fuentes_independientes(tmp_path):
    p=tmp_path/'data/processed/ideam_bogota'; p.mkdir(parents=True)
    pd.DataFrame({'CodigoEstacion':['001','002','001'],'Variable':['Precipitación']*3,'Unidad':['mm','mm','mm'],'Fecha':['2025-01-01','2025-01-01','2025-01-03'],'Valor':[0,5,3]}).to_csv(p/'diario.csv',index=False)
    f,n=cargar_lluvias(tmp_path); assert set(f)=={'IDEAM · 001','IDEAM · 002'}
    assert np.isnan(f['IDEAM · 001'][0].iloc[1]); assert f['IDEAM · 002'][0].iloc[0]==5
