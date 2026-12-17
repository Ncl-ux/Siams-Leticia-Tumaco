"""Pruebas de geometrías sintéticas, sin internet ni datos privados."""
import json
from pathlib import Path
import pytest
from siams.bogota_cartografia import CAPAS, CAMPO_VULN, preparar_geojson, mapa_capa, cargar_capa
from scripts import descargar_cartografia_bogota as descarga

POLY=[[[-74.1,4.6],[-74,4.6],[-74,4.7],[-74.1,4.6]]]
def fc(tipo, coords, props=None):
    return {'type':'FeatureCollection','features':[{'type':'Feature','geometry':{'type':tipo,'coordinates':coords},'properties':props or {}}]}

@pytest.mark.parametrize('clave,tipo,coords',[('captaciones','Point',[-74.1,4.6]),('corrientes','MultiLineString',[[[-74.1,4.6],[-74,4.7]]]),('microcuencas','Polygon',POLY),('subcuencas','MultiPolygon',[POLY]),('coberturas','Polygon',POLY),('disponibilidad','Polygon',POLY),('calidad','Polygon',POLY),('suelo','Polygon',POLY)])
def test_capas(clave,tipo,coords):
    d,m=preparar_geojson(fc(tipo,coords,{'propietario':'No publicar','telefono':'No publicar','vlnconsoli':'ALTA','cls_cldagu':'BAJA'}),clave)
    assert m['elementos']==1 and m['vertices']>0
    assert 'propietario' not in d['features'][0]['properties']
    assert 'telefono' not in d['features'][0]['properties']
    campo=CAMPO_VULN.get(clave)
    if campo: assert list(d['features'][0]['properties'])==[campo]
    fig=mapa_capa(d,clave,campo)
    assert len(fig.data)==1 and -75<fig.layout.map.center.lon<-73
    assert 3<fig.layout.map.center.lat<6

@pytest.mark.parametrize('coord',[[4.6,-74.1],[0,0],[1000000,1000000],[float('nan'),4.6]])
def test_rechaza_coordenadas(coord):
    with pytest.raises(ValueError):preparar_geojson(fc('Point',coord),'captaciones')

def test_rechaza_crs_y_tipo():
    d=fc('Point',[-74.1,4.6]);d['crs']={'properties':{'name':'EPSG:3116'}}
    with pytest.raises(ValueError):preparar_geojson(d,'captaciones')
    with pytest.raises(ValueError):preparar_geojson(fc('Point',[-74.1,4.6]),'calidad')


def test_filtro():
    d,_=preparar_geojson(fc('Polygon',POLY,{'cls_cldagu':'BAJA'}),'calidad')
    assert len(mapa_capa(d,'calidad','cls_cldagu',[]).data)==0
    assert len(mapa_capa(d,'calidad','cls_cldagu',['BAJA']).data)==1


def test_descarga_catalogo_y_huella(monkeypatch,tmp_path):
    url='https://datosabiertos.bogota.gov.co/prueba.geojson'
    def get(u):
        if 'package_show' in u:return json.dumps({'success':True,'result':{'name':CAPAS['captaciones'][1],'resources':[{'url':url,'format':'GeoJSON'}],'license_title':'CC BY 4.0'}}).encode()
        assert u==url
        return json.dumps(fc('Point',[-74.1,4.6],{'uso':'Industrial'})).encode()
    monkeypatch.setattr(descarga,'obtener',get)
    m=descarga.instalar('captaciones',tmp_path)
    d,meta=cargar_capa('captaciones',tmp_path)
    assert m['sha256_procesado']==meta['sha256_procesado'] and d['features'][0]['properties']['uso']=='Industrial'
    (tmp_path/'captaciones.geojson').write_text('{}')
    with pytest.raises(ValueError):cargar_capa('captaciones',tmp_path)


def test_rest_no_truncado(monkeypatch):
    def get(url):
        if 'returnIdsOnly' in url:return b'{"objectIds":[1,2]}'
        return json.dumps(fc('Polygon',POLY)).encode()
    monkeypatch.setattr(descarga,'obtener',get)
    with pytest.raises(ValueError,match='incompleta'):descarga.consultar_rest('https://ejemplo.invalid/MapServer/0')


def test_rutas_sin_menu_nuevo():
    app=(Path(__file__).resolve().parents[1]/'app.py').read_text(encoding='utf-8')
    assert 'key="bogota_captaciones"' in app and 'key="bogota_cobertura"' in app
    assert '("corrientes", "microcuencas", "subcuencas")' in app
    assert '("disponibilidad", "calidad", "suelo")' in app


def test_vista_ligera_conserva_linea_id_atributos():
    from siams.bogota_cartografia import aligerar_vista
    import copy
    coords=[[-74.1+i*.00001,4.6] for i in range(101)]
    original,_=preparar_geojson(fc('LineString',coords,{'nombre':'Río de prueba'}),'corrientes')
    antes=copy.deepcopy(original)
    vista=aligerar_vista(original,'corrientes')
    a,b=original['features'][0],vista['features'][0]
    assert original==antes
    assert a['id']==b['id'] and a['properties']==b['properties']
    assert b['geometry']['coordinates']==[coords[0],coords[-1]]
    assert len(mapa_capa(vista,'corrientes').data)==1


def test_vista_ligera_poligono_con_hueco():
    from shapely.geometry import shape
    from siams.bogota_cartografia import aligerar_vista
    exterior=[[-74.1,4.6],[-74.09,4.6],[-74.08,4.6],[-74.08,4.62],[-74.1,4.62],[-74.1,4.6]]
    interior=[[-74.095,4.605],[-74.085,4.605],[-74.085,4.615],[-74.095,4.615],[-74.095,4.605]]
    d,_=preparar_geojson(fc('Polygon',[exterior,interior],{'cobertura':'prueba'}),'coberturas')
    v=aligerar_vista(d,'coberturas')
    g=shape(v['features'][0]['geometry'])
    assert g.is_valid and len(g.interiors)==1
    assert len(v['features'])==len(d['features'])
    assert v['features'][0]['properties']==d['features'][0]['properties']
    assert len(v['features'][0]['geometry']['coordinates'][0])<len(exterior)


def test_cache_invalida_y_verifica(tmp_path):
    from hashlib import sha256
    from siams.bogota_cartografia import cargar_vista
    d,_=preparar_geojson(fc('LineString',[[-74.1,4.6],[-74.09,4.6],[-74.08,4.6]]),'corrientes')
    p=tmp_path/'corrientes.geojson'; m=tmp_path/'corrientes.json'
    def escribir(datos):
        raw=json.dumps(datos).encode();p.write_bytes(raw);m.write_text(json.dumps({'sha256_procesado':sha256(raw).hexdigest()}),encoding='utf-8')
    escribir(d)
    a,_=cargar_capa('corrientes',tmp_path)
    assert cargar_capa('corrientes',tmp_path)[0] is a
    v=cargar_vista('corrientes',tmp_path)
    assert cargar_vista('corrientes',tmp_path) is v
    d['features'][0]['properties']['nombre']='otro'
    escribir(d)
    assert cargar_vista('corrientes',tmp_path)['features'][0]['properties']['nombre']=='otro'
    p.write_bytes(b'{}')
    with pytest.raises(ValueError,match='huella'): cargar_capa('corrientes',tmp_path)
    with pytest.raises(ValueError,match='huella'): cargar_vista('corrientes',tmp_path)


def test_hover_y_filtro_se_conservan():
    from siams.bogota_cartografia import aligerar_vista
    d,_=preparar_geojson(fc('Polygon',POLY,{'cls_cldagu':'BAJA'}),'calidad')
    v=aligerar_vista(d,'calidad')
    fig=mapa_capa(v,'calidad','cls_cldagu',['BAJA'])
    assert fig.data[0].locations[0]=='1'
    assert 'BAJA' in fig.data[0].text[0]
    assert len(mapa_capa(v,'calidad','cls_cldagu',[]).data)==0
