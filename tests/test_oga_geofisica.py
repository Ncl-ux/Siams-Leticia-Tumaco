from pathlib import Path
import pandas as pd
import pytest
from siams.oga_geofisica import cargar, curva_graficable, puntos_con_curva, ruta_documento
from siams.oga_bogota import vista_habilitada
from scripts.preparar_oga_geofisica import id_sev, extraer_curvas


def test_id_sev():
    assert [id_sev(x) for x in ['SEV - 01','SEV_13','SEV19','otro']]==['SEV01','SEV13','SEV19','']


def test_curva_no_promedia_cambio_mn():
    d=pd.DataFrame({'ab2_m':['30','30','40','50','60','0'],'mn_m':['1','10','10','10','10','1'], 'resistividad_original':['41.8','24.3','ASFALTO','NA','inf','2']})
    r=curva_graficable(d)
    assert r.resistividad_original_num.tolist()==[41.8,24.3] and len(d)==6


def test_puntos_coincidencia_univoca():
    p=pd.DataFrame({'sev':['SEV01','SEV02','SEV02','SEV03','SEV04','SEV05'],'lat':[4,4,4,4,100,4],'lon':[-74]*6,'crs':['WGS 84']*5+['otro']})
    c=pd.DataFrame({'sev':['SEV01','SEV02','SEV04','SEV05']})
    assert puntos_con_curva(p,c).sev.tolist()==['SEV01']


def test_esquema(tmp_path):
    (tmp_path/'sev_curvas.csv').write_text('sev\nSEV01\n')
    with pytest.raises(ValueError): cargar(tmp_path,'sev_curvas')


def test_ruta_local(tmp_path):
    p=tmp_path/'vistas';p.mkdir();f=p/'a.png';f.touch()
    assert ruta_documento(tmp_path,'vistas/a.png')==f.resolve()
    with pytest.raises(ValueError): ruta_documento(tmp_path,'../secreto.pdf')
    with pytest.raises(ValueError): ruta_documento(tmp_path,'no.pdf')


def test_extraer_curva_excel():
    import io,openpyxl
    w=openpyxl.Workbook();s=w.active;s.title='SEV01';s.append(['titulo'])
    s.cell(10,2,1);s.cell(10,3,30);s.cell(10,4,10);s.cell(10,5,'ASFALTO')
    b=io.BytesIO();w.save(b);r=extraer_curvas(b.getvalue())
    assert r.resistividad_original.tolist()==['ASFALTO'] and r.fila_excel.tolist()==[10]


def test_acceso_bogota_local():
    assert vista_habilitada('Bogotá','1','127.0.0.1')
    assert not vista_habilitada('Leticia','1','127.0.0.1')
    assert not vista_habilitada('Bogotá','1','0.0.0.0')


def test_mapa_sev_centro_y_marcadores():
    from siams.oga_geofisica import figura_mapa_sev
    d=pd.DataFrame({'sev':['SEV01','SEV02'],'lat':[4.633,4.643],'lon':[-74.09,-74.08]})
    fig=figura_mapa_sev(d)
    assert fig.layout.map.style=='carto-positron'
    assert fig.layout.map.center.lat==pytest.approx(4.638)
    assert fig.layout.map.center.lon==pytest.approx(-74.085)
    assert list(fig.data[0].lat)==d.lat.tolist()
    assert list(fig.data[0].lon)==d.lon.tolist()
    assert list(fig.data[0].text)==d.sev.tolist()
    assert figura_mapa_sev(d,'OpenStreetMap').layout.map.style=='open-street-map'


def test_plano_sev_sin_teselas():
    from siams.oga_geofisica import figura_mapa_sev
    d=pd.DataFrame({'sev':['SEV01','SEV02'],'lat':[4.633,4.643],'lon':[-74.09,-74.08]})
    fig=figura_mapa_sev(d,'Plano sin mapa base')
    assert fig.data[0].type=='scatter'
    assert fig.layout.yaxis.scaleanchor=='x'
    assert list(fig.data[0].text)==d.sev.tolist()
    assert fig.data[0].y[1]-fig.data[0].y[0]==pytest.approx(1111.95)
    assert fig.data[0].x[1]>fig.data[0].x[0]
    with pytest.raises(ValueError): figura_mapa_sev(d.iloc[:0])
