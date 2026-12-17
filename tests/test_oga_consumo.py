import datetime as dt
import pandas as pd
from openpyxl import Workbook
from scripts.preparar_oga_consumo import fecha_ultra, fecha_mecanica, mecanicos, facturacion
from siams.oga_consumo import serie_graficable, cargar_consumo, figura_consumo


def test_fecha_ultra_ambigua():
    assert fecha_ultra(dt.datetime(2017,1,10),3)==('', 'FECHA_AMBIGUA_DIA_MES')
    assert fecha_ultra('10/13/17 0:00',15)==('2017-10-13','')
    assert fecha_ultra(dt.datetime(2024,6,2),2175)==('2024-06-02','')


def test_fecha_mecanica():
    assert fecha_mecanica('4/08/2026 4:33:00.000 a. m.')[0]=='2026-08-04'
    assert fecha_mecanica('no fecha')[0]==''


def test_litros_y_control_duplicados():
    s=Workbook().active;s.append(['ID','Fecha','Edificio','L']);s.append(['A',dt.datetime(2026,8,3),'E',1000]);s.append(['A',dt.datetime(2026,8,3),'E',2000]);d=mecanicos(s,'x',True)
    assert d.valor_m3.tolist()==[1,2] and d.control.eq('FECHA_REPETIDA').all()


def test_factura_bimestral_y_cero_artificial():
    s=Workbook().active
    for _ in range(5):s.append([None]*8)
    s.append([None,'Año','Mes','Campus','H','E','I','Subtotal']);s.append([None]*8)
    s.append([None,2024,'Enero - Febrero',None,None,None,None,0]);s.append([None,None,'Marzo',10,None,None,None,10]);s.append([None,None,'TOTAL 2024',10,None,None,None,10]);d=facturacion(s,'x')
    assert len(d)==10 and d.fin.iloc[0]=='2024-02-29'
    assert d.loc[d.serie.eq('Subtotal'),'control'].tolist()==['SUBTOTAL_CERO_SIN_COMPONENTES','']


def test_serie_excluye_conflictos():
    d=pd.DataFrame({'serie':['A']*6,'fecha':['2024-01-01','2024-01-01','2024-01-02','2024-01-03','2024-01-04',''],'valor_m3_dia':['1','2','0','-1','inf','5'],'control':['']*6})
    assert serie_graficable(d,'Medidores ultrasónicos').valor_grafica.tolist()==[0]


def test_lectura_y_figura(tmp_path):
    d=pd.DataFrame({'medidor':['A'],'fecha':['2026-08-01'],'valor_m3':['1.2'],'control':[''],'archivo':['x'],'fila_excel':[2],'valor_original':['1200']});d.to_csv(tmp_path/'dispensadores.csv',index=False)
    r=cargar_consumo(tmp_path,'Dispensadores');g=serie_graficable(r,'Dispensadores');fig=figura_consumo(g,'Dispensadores')
    assert len(g)==1 and fig.data[0].y[0]==1.2 and 'Gestión Ambiental' in fig.layout.annotations[0].text
