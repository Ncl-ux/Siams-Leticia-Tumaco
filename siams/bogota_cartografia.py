"""Cartografía distrital pública, separada de las bases privadas OGA."""
from pathlib import Path
import json
import math
import hashlib
from html import escape
from collections import Counter
from functools import lru_cache

PORTAL = 'https://datosabiertos.bogota.gov.co/dataset/'
RAIZ = Path(__file__).resolve().parents[1] / 'data/processed/cartografia_bogota'
# Identificadores del catálogo oficial suministrado; calidad corregido por título.
CAPAS = {
    'captaciones': ('Captaciones de agua subterránea', 'punto-de-captacion-de-agua-subterranea', 'SDA', 'Point'),
    'corrientes': ('Corrientes de agua', 'corriente-de-agua-bogota-d-c', 'EAAB', 'LineString'),
    'microcuencas': ('Microcuencas', 'microcuenca-bogota-d-c', 'EAAB', 'Polygon'),
    'subcuencas': ('Subcuencas', 'subcuenca-bogota-d-c', 'EAAB', 'Polygon'),
    'coberturas': ('Cobertura de la tierra · 2014', 'coberturatierra2014-de-bogota-d-c', 'Jardín Botánico de Bogotá', 'Polygon'),
    'disponibilidad': ('Vulnerabilidad por disponibilidad hídrica', 'vulnerabilidad-disponibilidad-hidrica', 'SDA', 'Polygon'),
    'calidad': ('Vulnerabilidad por calidad del agua', 'vulnerabilidad-calidad-del-agua-bogota-d-c', 'SDA', 'Polygon'),
    'suelo': ('Vulnerabilidad por degradación del suelo', 'vulnerabilidad-degradacion-del-suelo-bogota-d-c', 'SDA', 'Polygon'),
}
VULNERABILIDAD = ('disponibilidad', 'calidad', 'suelo')
CAMPO_VULN = {'disponibilidad':'vlnconsoli','calidad':'cls_cldagu','suelo':'vlnconsoli'}
# Solo atributos temáticos; no publicar nombres de propietarios, direcciones ni contactos.
CAMPOS = {
    'captaciones': ('tipo','tipopunto','tipo_punto','tipocaptacion','tipo_captacion','tipocapta','estado','estadopunto','uso','usoagua','usodelagua','localidad'),
    'corrientes': ('nombre','nomcorrien','nom_corriente','nombre_corriente','nomcorr','tipo','tipocorrie','clase','categoria','localidad'),
    'microcuencas': ('nombre','nommicrocu','nommicro','nombre_microcuenca','microcuenca','codigo','codmicrocu','localidad'),
    'subcuencas': ('nombre','nomsubcuen','nomsubcue','nombre_subcuenca','subcuenca','codigo','codsubcuen','localidad'),
    'coberturas': ('cobertura','coberturat','cobertura1','cobertura2','cobertura3','nivel1','nivel2','nivel3','nivel_1','nivel_2','nivel_3','clase','categoria','leyenda','codigo','cod_cobert','nomcobertu','nomcobert','descrpcion','descripcion'),
}
PALETA = ['#218675','#527ca1','#b88748','#9174a2','#789650','#477f8b','#ba776b','#677481','#a1a64d','#826b52']
COLORES_VULN = {'BAJA':'#e7d36b','MEDIA':'#8eb756','ALTA':'#d77c48','MUY BAJA':'#cce0a3','MUY ALTA':'#a34b46'}


def _posiciones(c):
    if not isinstance(c, list) or not c:
        raise ValueError('Coordenadas vacías o inválidas')
    if isinstance(c[0], (int,float)) and not isinstance(c[0], bool):
        if len(c)<2 or not all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) for x in c[:2]):
            raise ValueError('Coordenadas no finitas')
        x,y = c[:2]
        if not (-75.5 <= x <= -72.5 and 2.5 <= y <= 6.5):
            raise ValueError('Coordenadas fuera del entorno regional de Bogotá; revisar CRS y orden lon/lat')
        yield [x,y]
    else:
        for parte in c:
            yield from _posiciones(parte)


def preparar_geojson(data, clave):
    """Verifica geometría y conserva exclusivamente campos temáticos autorizados por diseño."""
    if data.get('type') != 'FeatureCollection' or not isinstance(data.get('features'),list) or not data['features']:
        raise ValueError('Se requiere una FeatureCollection GeoJSON no vacía')
    crs = data.get('crs')
    if crs:
        nombre = str(crs.get('properties',{}).get('name','')).upper()
        if not (nombre.endswith(':4326') or nombre.endswith(':4686') or nombre.endswith(':CRS84') or nombre.endswith('/4326') or nombre.endswith('/4686')):
            raise ValueError(f'CRS no admitido: {nombre}; exportar en EPSG:4326')
    tipo = CAPAS[clave][3]
    features=[]; limites=[180,90,-180,-90]; ncoords=0
    for i,f in enumerate(data['features']):
        g=f.get('geometry') or {}
        if g.get('type') not in (tipo,'Multi'+tipo):
            raise ValueError(f'Geometría incompatible en elemento {i}: {g.get("type")}')
        for x,y in _posiciones(g.get('coordinates')):
            limites=[min(limites[0],x),min(limites[1],y),max(limites[2],x),max(limites[3],y)]; ncoords+=1
        p={str(k).lower():v for k,v in (f.get('properties') or {}).items()}
        permitidos = (CAMPO_VULN[clave],'localidad') if clave in VULNERABILIDAD else CAMPOS[clave]
        props={k:p[k] for k in permitidos if k in p and isinstance(p[k],(str,int,float)) and not isinstance(p[k],bool) and (not isinstance(p[k],float) or math.isfinite(p[k]))}
        features.append({'type':'Feature','id':str(i+1),'geometry':{'type':g['type'],'coordinates':g['coordinates']},'properties':props})
    resultado={'type':'FeatureCollection','features':features}
    if crs: resultado['crs']=crs
    return resultado, {'elementos':len(features),'vertices':ncoords,'limites':limites,'crs_declarado':crs,'campos':sorted({k for f in features for k in f['properties']})}


def cargar_capa(clave, raiz=RAIZ):
    """Copia de lectura compartida: no modificar. Invalida al cambiar cualquier archivo."""
    ruta=raiz/f'{clave}.geojson'; meta=raiz/f'{clave}.json'
    try:
        firmas=tuple((x.stat().st_size,x.stat().st_mtime_ns,x.stat().st_ctime_ns) for x in (ruta,meta))
    except FileNotFoundError:
        return None,None
    return _cargar_verificada(str(ruta.resolve()),str(meta.resolve()),firmas)


@lru_cache(maxsize=2)
def _cargar_verificada(ruta, meta, firmas):
    ruta=Path(ruta); meta=Path(meta)
    registro=json.loads(meta.read_text(encoding='utf-8')); payload=ruta.read_bytes()
    if hashlib.sha256(payload).hexdigest()!=registro.get('sha256_procesado'):
        raise ValueError('La huella de la capa no coincide con su metadato')
    return json.loads(payload),registro



# Tolerancia angular exclusivamente para la representación en pantalla (~5–9 m).
TOLERANCIA_VISTA = {'LineString': 0.00008, 'Polygon': 0.00005}


def aligerar_vista(data, clave):
    """Simplificación por objeto, sin modificar el original ni eliminar elementos.

    Los límites compartidos no se simplifican conjuntamente. La vista completa
    sigue disponible; ninguna de las dos se usa para cálculos espaciales.
    """
    from shapely.geometry import shape, mapping
    tol=TOLERANCIA_VISTA.get(CAPAS[clave][3])
    if not tol: return data
    fs=[]
    from shapely.errors import GEOSException
    def estructura(x):
        if x.geom_type=='Polygon': return (len(x.interiors),)
        if x.geom_type=='MultiPolygon': return tuple(len(p.interiors) for p in x.geoms)
        if x.geom_type=='MultiLineString': return (len(x.geoms),)
        return ()
    def listas(x): return [listas(v) for v in x] if isinstance(x,(tuple,list)) else x
    for f in data['features']:
        original=f['geometry']
        try:
            g=shape(original)
            if not g.is_empty and g.is_valid:
                reducido=g.simplify(tol,preserve_topology=True)
                if (not reducido.is_empty and reducido.is_valid and reducido.geom_type==g.geom_type
                        and estructura(g)==estructura(reducido)):
                    gm=mapping(reducido)
                    original={'type':gm['type'],'coordinates':listas(gm['coordinates'])}
        except (GEOSException, ValueError, TypeError):
            # Mantener incluso una geometría no simplificable, sin repararla ni omitirla.
            pass
        fs.append({**f,'geometry':original})
    return {**data,'features':fs}


@lru_cache(maxsize=2)
def _vista_cache(ruta, meta, firmas, clave):
    data,_=_cargar_verificada(ruta,meta,firmas)
    return aligerar_vista(data,clave)


def cargar_vista(clave, raiz=RAIZ):
    ruta=raiz/f'{clave}.geojson'; meta=raiz/f'{clave}.json'
    firmas=tuple((x.stat().st_size,x.stat().st_mtime_ns,x.stat().st_ctime_ns) for x in (ruta,meta))
    return _vista_cache(str(ruta.resolve()),str(meta.resolve()),firmas,clave)


def _valor(f,campo):
    v=f['properties'].get(campo)
    return str(v).strip() if v is not None and str(v).strip() else 'Sin clasificación'


def mapa_capa(data, clave, campo=None, valores=None, fondo='carto-positron'):
    import plotly.graph_objects as go
    import numpy as np
    features=data['features']; grupos={}
    for f in features:
        v=_valor(f,campo) if campo else CAPAS[clave][0]
        if valores is None or v in valores: grupos.setdefault(v,[]).append(f)
    fig=go.Figure(); bounds=[180,90,-180,-90]
    for i,(nombre,fs) in enumerate(sorted(grupos.items())):
        color=COLORES_VULN.get(nombre.upper(),PALETA[i%len(PALETA)]) if clave in VULNERABILIDAD else PALETA[i%len(PALETA)]
        tipo=CAPAS[clave][3]
        for f in fs:
            for x,y in _posiciones(f['geometry']['coordinates']):
                bounds=[min(bounds[0],x),min(bounds[1],y),max(bounds[2],x),max(bounds[3],y)]
        if tipo=='Polygon':
            fig.add_trace(go.Choroplethmap(geojson={'type':'FeatureCollection','features':[{'type':'Feature','id':f['id'],'geometry':f['geometry'],'properties':{}} for f in fs]},locations=[f['id'] for f in fs],z=[1]*len(fs),zmin=0,zmax=1,colorscale=[[0,color],[1,color]],showscale=False,showlegend=True,name=escape(nombre),marker=dict(opacity=.62,line=dict(width=.4,color='#657872')),text=[escape(' · '.join(f'{k}: {v}' for k,v in f['properties'].items()) or f'Elemento {f["id"]}') for f in fs],hovertemplate='%{text}<extra></extra>'))
        else:
            xs=[]; ys=[]; textos=[]
            for f in fs:
                g=f['geometry']; c=g['coordinates']; partes=[c] if g['type']==tipo else c
                label=escape(' · '.join(f'{k}: {v}' for k,v in f['properties'].items()) or f'Elemento {f["id"]}')
                for parte in partes:
                    pts=[parte] if tipo=='Point' else parte
                    for x,y,*_ in pts: xs.append(x);ys.append(y);textos.append(label)
                    if tipo!='Point': xs.append(None);ys.append(None);textos.append('')
            fig.add_trace(go.Scattermap(lon=np.asarray(xs,dtype=float),lat=np.asarray(ys,dtype=float),text=textos,hovertemplate='%{text}<extra></extra>',mode='markers' if tipo=='Point' else 'lines',name=escape(nombre),marker=dict(size=7,color=color) if tipo=='Point' else None,line=dict(width=2,color=color) if tipo!='Point' else None))
    if grupos:
        x0,y0,x1,y1=bounds; span=max(x1-x0,y1-y0,.015); zoom=max(6,min(14,math.log2(180/span)-.2))
        center={'lon':(x0+x1)/2,'lat':(y0+y1)/2}
    else: center={'lon':-74.0841,'lat':4.6386};zoom=10
    fig.update_layout(map=dict(style=fondo,center=center,zoom=zoom),height=570,margin=dict(l=0,r=0,t=4,b=0),legend=dict(orientation='h',y=-.025),uirevision=f'bogota-{clave}')
    return fig


def mostrar_cartografia(st, claves, *, key):
    from .ui_territorial import elegir_vista
    nombres={CAPAS[k][0]:k for k in claves}
    seleccionado=elegir_vista(st,'Capa cartográfica',list(nombres),key=key+'_capa',estilo='radio')
    clave=nombres[seleccionado]; titulo,slug,entidad,_=CAPAS[clave]
    if clave in VULNERABILIDAD:
        st.caption('Escenario de vulnerabilidad con horizonte 2040 según el catálogo distrital; no representa una medición actual ni un pronóstico de SIAMS.')
    elif clave=='coberturas': st.caption('Inventario de cobertura de 2014; no equivale a la cobertura actual ni a MapBiomas.')
    elif clave=='captaciones': st.caption('Inventario distrital de captaciones; no representa niveles, caudales de explotación ni concesiones vigentes. Independiente de los piezómetros OGA.')
    try: data,meta=cargar_capa(clave)
    except (OSError,ValueError): data=meta=None
    if data is None:
        st.info('Capa pendiente de descarga y validación. No se muestra geometría de sustitución.')
        st.caption('Desde el repositorio: python scripts/descargar_cartografia_bogota.py')
        st.markdown(f'[Consultar datos originales]({PORTAL+slug})')
        return
    campos=meta.get('campos',[])
    campo=None
    if clave in VULNERABILIDAD:
        campo=CAMPO_VULN[clave] if CAMPO_VULN[clave] in campos else None
        if campo is None: st.caption('Sin el campo de clasificación del servicio oficial identificado; se muestra solo la extensión de los objetos.')
    else:
        elegibles=[c for c in campos if 1 < len({_valor(f,c) for f in data['features']}) <= 40]
        if elegibles: campo=st.selectbox('Clasificar por',['Sin clasificación']+elegibles,key=key+'_campo_'+clave)
        if campo=='Sin clasificación': campo=None
    valores=None
    if campo:
        conteo=Counter(_valor(f,campo) for f in data['features'])
        valores=st.multiselect('Categorías',sorted(conteo),default=sorted(conteo),key=key+'_valores_'+clave+'_'+campo)
    fondo=st.radio('Fondo',['Claro','Sin mapa base'],horizontal=True,key=key+'_fondo_'+clave)
    vista=data
    if CAPAS[clave][3] in TOLERANCIA_VISTA:
        detalle=st.checkbox('Mostrar geometría original (más lenta)',value=False,key=key+'_detalle_'+clave)
        if not detalle:
            try:
                vista=cargar_vista(clave)
                st.caption('Vista ligera para consulta territorial. La geometría original sigue disponible; los límites vecinos pueden presentar pequeñas diferencias visuales.')
            except (ImportError, OSError, ValueError):
                st.caption('Vista ligera no disponible; se muestra la geometría original.')
    cantidad=sum(1 for f in data['features'] if valores is None or _valor(f,campo) in valores)
    st.caption(f'{cantidad:,} de {len(data["features"]):,} elementos cartográficos'.replace(',','.'))
    if cantidad: st.plotly_chart(mapa_capa(vista,clave,campo,valores,'carto-positron' if fondo=='Claro' else 'white-bg'),width='stretch',key=key+'_mapa_'+clave)
    else: st.info('No hay elementos en las categorías seleccionadas.')
    st.caption(f'Fuente: {meta.get("entidad",entidad)} · Datos Abiertos Bogotá. Descarga: {meta.get("fecha_descarga","sin fecha")}.')
    with st.expander('Fuente y alcance',expanded=False):
        st.markdown(f'[Ficha oficial y licencia]({PORTAL+slug})')
        st.write('Licencia:',meta.get('licencia','Por confirmar'))
        st.write('Fecha del dato según catálogo:',meta.get('fecha_dato','No indicada'))
        st.write('Sistema de referencia declarado:',str(meta.get('crs_declarado') or 'GeoJSON lon/lat, sin CRS explícito'))
        st.caption('Visualización territorial; no usar para deslindes ni estimar áreas o distancias de diseño. No se transforman coordenadas planas ni se infiere la clasificación de campos desconocidos.')
