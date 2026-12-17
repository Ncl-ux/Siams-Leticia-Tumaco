"""Descarga explícita de GeoJSON públicos; no usa ni publica la OGA."""
import argparse
import hashlib
import io
import json
import sys
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from siams.bogota_cartografia import CAPAS, PORTAL, RAIZ, preparar_geojson

API='https://datosabiertos.bogota.gov.co/api/3/action/package_show?'
LIMITE=120*1024*1024
REST_BASE='https://mapas.ambientebogota.gov.co/server/rest/services/cambio_climatico/Vulnerabilidad_climatica/MapServer/'
REST_VERIFICADO={'calidad':REST_BASE+'0','suelo':REST_BASE+'1','disponibilidad':REST_BASE+'2'}
FALLBACK={'disponibilidad':'https://datosabiertos.bogota.gov.co/dataset/fb20fbcb-659f-4263-ac5b-11edba7e6b50/resource/3c186c9b-c5f0-441a-84e9-45f75cb8d505/download/vulnerabilidad_disponibilidad_hidrica.geojson'}

def obtener(url):
    if urlparse(url).scheme!='https': raise ValueError('Se requiere URL HTTPS')
    with urlopen(Request(url,headers={'User-Agent':'SIAMS-UNAL/1.0 (cartografia publica)','Accept':'*/*'}),timeout=60) as r:
        if urlparse(r.geturl()).scheme!='https': raise ValueError('Redirección no segura')
        b=r.read(LIMITE+1)
    if len(b)>LIMITE: raise ValueError('Recurso superior al límite de descarga')
    return b

def leer_geojson(b):
    if zipfile.is_zipfile(io.BytesIO(b)):
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            ns=[x for x in z.infolist() if x.filename.lower().endswith(('.geojson','.json')) and not x.is_dir()]
            if len(ns)!=1 or ns[0].file_size>LIMITE: raise ValueError('ZIP sin un GeoJSON único de tamaño admisible')
            b=z.read(ns[0])
    return json.loads(b.decode('utf-8-sig'))

def recursos(meta, clave):
    urls=[]
    for r in meta.get('resources',[]):
        u=r.get('url','');fmt=str(r.get('format','')).lower().replace(' ','')
        if u.startswith('https://') and ('geojson' in fmt or urlparse(u).path.lower().endswith('.geojson')):
            urls.append(u)
    if clave in FALLBACK: urls.append(FALLBACK[clave])
    return list(dict.fromkeys(urls))

def recursos_rest(meta,clave):
    urls=[]
    for r in meta.get('resources',[]):
        u=r.get('url','').rstrip('/')
        if u.startswith('https://') and re.search(r'/(?:MapServer|FeatureServer)/[0-9]+$',u): urls.append(u)
    if clave in REST_VERIFICADO: urls.append(REST_VERIFICADO[clave])
    return list(dict.fromkeys(urls))

def consultar_rest(url):
    def consulta(**params):
        j=json.loads(obtener(url+'/query?'+urlencode(params)))
        if 'error' in j: raise ValueError(str(j['error']))
        return j
    ids=consulta(where='1=1',returnIdsOnly='true',f='json').get('objectIds')
    if not ids or len(ids)!=len(set(ids)) or len(ids)>100000: raise ValueError('Inventario REST vacío, duplicado o superior al límite')
    features=[]
    for i in range(0,len(ids),100):
        lote=ids[i:i+100]
        j=consulta(objectIds=','.join(map(str,lote)),outFields='*',returnGeometry='true',outSR=4326,f='geojson')
        if j.get('type')!='FeatureCollection' or len(j.get('features',[]))!=len(lote) or j.get('exceededTransferLimit'): raise ValueError('Respuesta REST incompleta')
        features.extend(j['features'])
    return json.dumps({'type':'FeatureCollection','features':features},ensure_ascii=False,allow_nan=False).encode('utf-8')

def atomico(p, contenido):
    tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_bytes(contenido);tmp.replace(p)

def instalar(clave, raiz, archivo=None):
    titulo,slug,entidad,_=CAPAS[clave];meta={}; error_catalogo=None
    try:
        j=json.loads(obtener(API+urlencode({'id':slug})))
        if not j.get('success'): raise ValueError('Respuesta CKAN no satisfactoria')
        meta=j['result']
        if meta.get('name')!=slug: raise ValueError('Identificador del catálogo no coincide')
    except Exception as e:
        error_catalogo=str(e);meta={}
    if archivo:
        b=archivo.read_bytes()
        if len(b)>LIMITE: raise ValueError('Archivo local superior al límite')
        datos,diag=preparar_geojson(leer_geojson(b),clave);url='Archivo local aportado por el operador; cotejar con la ficha oficial'
    else:
        errores=[]
        for url in recursos(meta,clave):
            try:
                b=obtener(url);datos,diag=preparar_geojson(leer_geojson(b),clave);break
            except Exception as e: errores.append(str(e))
        else:
            for url in recursos_rest(meta,clave):
                try:
                    b=consultar_rest(url);datos,diag=preparar_geojson(leer_geojson(b),clave);break
                except Exception as e: errores.append(str(e))
            else: raise ValueError('No se pudo obtener GeoJSON oficial. '+str(error_catalogo or '')+' '+('; '.join(errores)))
    extras={str(x.get('key','')).lower():x.get('value') for x in meta.get('extras',[])}
    fecha=next((v for k,v in extras.items() if 'fecha del dato' in k or k=='fecha_dato'),None)
    registro=dict(diag,clave=clave,titulo=titulo,entidad=(meta.get('organization') or {}).get('title') or entidad,portal=PORTAL+slug,recurso=url,licencia=meta.get('license_title') or ('CC BY 4.0' if not archivo and url in REST_VERIFICADO.values() else 'Por confirmar'),fecha_dato=fecha or 'No indicada',fecha_descarga=datetime.now(timezone.utc).isoformat(timespec='seconds'),sha256_original=hashlib.sha256(b).hexdigest(),catalogo_verificado=bool(meta),archivo_manual=bool(archivo))
    payload=json.dumps(datos,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf-8');registro['sha256_procesado']=hashlib.sha256(payload).hexdigest()
    raiz.mkdir(parents=True,exist_ok=True)
    atomico(raiz/f'{clave}.geojson',payload);atomico(raiz/f'{clave}.json',json.dumps(registro,ensure_ascii=False,indent=2).encode('utf-8'))
    return registro

def main():
    p=argparse.ArgumentParser();p.add_argument('--capa',choices=CAPAS);p.add_argument('--archivo',type=Path,help='GeoJSON oficial descargado manualmente (requiere --capa)');p.add_argument('--raiz',type=Path,default=RAIZ);a=p.parse_args()
    if a.archivo and not a.capa:p.error('--archivo requiere --capa')
    errores=0; resumen={}
    for clave in ([a.capa] if a.capa else CAPAS):
        try:
            m=instalar(clave,a.raiz,a.archivo);resumen[clave]=m;print(f'OK {clave}: {m["elementos"]} elementos; campos: {m["campos"]}')
        except Exception as e:
            errores+=1;resumen[clave]={'error':str(e)};print(f'PENDIENTE {clave}: {e}\n  {PORTAL+CAPAS[clave][1]}',file=sys.stderr)
    a.raiz.mkdir(parents=True,exist_ok=True)
    atomico(a.raiz/'resumen_descarga.json',json.dumps(resumen,ensure_ascii=False,indent=2).encode('utf-8'))
    return int(errores>0)
if __name__=='__main__':raise SystemExit(main())
