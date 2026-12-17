from pathlib import Path
import pandas as pd
import pytest
from siams.oga_hidraulica import leer_tabla, serie_graficable, COLUMNAS
from siams.oga_bogota import vista_habilitada
from scripts.preparar_oga_hidraulica import extraer_logger, parametros_reportados, extraer_hoja


def test_parametros_reportados(tmp_path):
    p=tmp_path/'param.csv'
    pd.DataFrame([dict(pozo='X',metodo='M',T_m2_d=3,K_m_d=.1,S='',SD='',SF='',c_d='',L_m='',S_acuitardo='')]).to_csv(p,index=False)
    d=parametros_reportados(p)
    assert d.T_m2_d.tolist()==['3'] and d.pagina.eq(28).all()
    assert d.S.tolist()==['']


def test_serie_excluye_ambiguos_y_no_finitos():
    d=pd.DataFrame({'archivo':['a']*6+['b'], 'fecha':pd.to_datetime(['2024-01-01','2024-01-01','2024-01-02',None,'2024-01-03','2024-01-04','2024-01-01']), 'valor':['1','2','3','4','inf','texto','5']})
    r=serie_graficable(d,'valor')
    assert r.medicion.tolist()==[5,3]
    assert len(d)==7


def test_lector_falla_esquema(tmp_path):
    (tmp_path/'bombeo.csv').write_text('a,b\n1,2\n')
    with pytest.raises(ValueError):leer_tabla(tmp_path,'bombeo')


def test_lector_fechas(tmp_path):
    d=pd.DataFrame([{k:'x' for k in COLUMNAS['bombeo']}]);d['fecha']='2023-11-27 10:00:00.123'
    d.to_csv(tmp_path/'bombeo.csv',index=False)
    assert leer_tabla(tmp_path,'bombeo').fecha.iloc[0].microsecond==123000


def test_logger_fecha_dia_mes(tmp_path):
    p=tmp_path/'logger.csv';p.write_text('Logger ID,X\nNo,Date,Time,Temperature(°C),Pressure(M)\n1,12/3/2024,15:30:00,24,7.643\n',encoding='latin-1')
    d=extraer_logger(p,'equipo');assert d.fecha.iloc[0].month==3 and d.fecha.iloc[0].day==12
    assert d.presion_m_original.iloc[0]=='7.643' and d.fila_csv.iloc[0]==3


def test_logger_rechaza_unidad(tmp_path):
    p=tmp_path/'logger.csv';p.write_text('No,Date,Time,Temperature(°C),Pressure(Pa)\n1,12/3/2024,15:30:00,24,7.643\n',encoding='latin-1')
    with pytest.raises(ValueError):extraer_logger(p,'equipo')


def test_hoja_cabecera(tmp_path):
    p=tmp_path/'a.xlsx';pd.DataFrame({'incorrecta':[1]}).to_excel(p,index=False)
    with pytest.raises(ValueError):extraer_hoja(p,'Sheet1',{0:('Fecha','fecha_original')},'fecha_original')


def test_solo_bogota_local():
    assert vista_habilitada('Bogotá','1','127.0.0.1')
    assert not vista_habilitada('Leticia','1','127.0.0.1')
    assert not vista_habilitada('Bogotá','1','0.0.0.0')
