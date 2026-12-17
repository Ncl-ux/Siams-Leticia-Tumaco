"""Consulta de SEV y documentos geotécnicos de Ciudad Universitaria, sin inversión."""
from .oga_ui import selector, subtitulo
import os
from pathlib import Path
import numpy as np
import pandas as pd
from .oga_bogota import FUENTE_OGA, RAIZ, vista_habilitada

RESULTADOS = RAIZ / 'privado/oga_bogota/geofisica/resultados'
COLUMNAS = {
    'sev_curvas': {'sev','hoja','fila_excel','numero','ab2_m','mn_m','resistividad_original','archivo'},
    'sev_puntos': {'sev','nombre_original','lat','lon','fecha_original','elevacion_original','crs','archivo'},
    'documentos': {'grupo','archivo','ruta_original','paginas','ruta_local'},
}


def cargar(carpeta, nombre):
    d=pd.read_csv(Path(carpeta)/f'{nombre}.csv',dtype=str,keep_default_na=False,encoding='utf-8-sig')
    if not COLUMNAS[nombre].issubset(d.columns):
        raise ValueError('Esquema geofísico incompleto')
    return d


def curva_graficable(d):
    r=d.copy()
    for c in ['ab2_m','mn_m','resistividad_original']:
        r[c+'_num']=pd.to_numeric(r[c],errors='coerce')
    ok=np.ones(len(r),dtype=bool)
    for c in ['ab2_m','mn_m','resistividad_original']:
        v=r[c+'_num'];ok &= np.isfinite(v)&v.gt(0)
    # Conservar AB/2 repetidos con diferentes MN, sin promediarlos.
    return r.loc[ok].sort_values(['ab2_m_num','mn_m_num'])


def puntos_con_curva(puntos, curvas):
    d=puntos.copy()
    for c in ['lat','lon']:
        d[c]=pd.to_numeric(d[c],errors='coerce')
    ok=(d.sev.ne('') & d.sev.isin(curvas.sev) & ~d.sev.duplicated(keep=False)
        & d.crs.eq('WGS 84') & d.lat.between(-90,90) & d.lon.between(-180,180))
    return d.loc[ok].copy()


def figura_mapa_sev(ubicados, fondo='Mapa claro'):
    """Centro explícito y alternativa cartesiana sin teselas ni MapLibre."""
    import plotly.graph_objects as go
    if ubicados.empty:
        raise ValueError('No hay SEV con ubicación válida')
    lat=ubicados.lat.astype(float).tolist()
    lon=ubicados.lon.astype(float).tolist()
    ids=ubicados.sev.astype(str).tolist()
    centro={'lat':(min(lat)+max(lat))/2, 'lon':(min(lon)+max(lon))/2}
    marcador=dict(size=11,color='#168773',opacity=.95)
    hover='%{text}<br>Lat: %{customdata[0]:.6f}<br>Lon: %{customdata[1]:.6f}<extra></extra>'
    coordenadas=[[a,b] for a,b in zip(lat,lon)]
    if fondo=='Plano sin mapa base':
        # Distancias locales aproximadas en metros (no reemplazan un CRS proyectado).
        mlat=111195.0
        mlon=mlat*np.cos(np.deg2rad(centro['lat']))
        x=[float((v-centro['lon'])*mlon) for v in lon]
        y=[float((v-centro['lat'])*mlat) for v in lat]
        fig=go.Figure(go.Scatter(x=x,y=y,mode='markers+text',text=ids,
            textposition='top center',marker=marcador,customdata=coordenadas,hovertemplate=hover))
        fig.update_layout(xaxis_title='Este relativo (m)',yaxis_title='Norte relativo (m)',
            yaxis=dict(scaleanchor='x',scaleratio=1),height=460,
            margin=dict(l=55,r=30,t=25,b=55))
    else:
        estilos={'Mapa claro':'carto-positron','OpenStreetMap':'open-street-map'}
        if fondo not in estilos:
            raise ValueError('Fondo cartográfico no reconocido')
        # Listas explícitas y valores escalares nativos para el mapa en Streamlit.
        fig=go.Figure(go.Scattermap(lat=lat,lon=lon,text=ids,mode='markers',
            marker=marcador,customdata=coordenadas,hovertemplate=hover))
        fig.update_layout(map=dict(style=estilos[fondo],center=centro,zoom=14.3),
            height=460,margin=dict(l=0,r=0,t=0,b=0))
    return fig


def ruta_documento(carpeta, ruta):
    raiz=Path(carpeta).resolve(); p=(raiz/ruta).resolve()
    if not p.is_relative_to(raiz) or p.suffix.lower() not in {'.png','.pdf'} or not p.is_file():
        raise ValueError('Documento no disponible en el catálogo local')
    return p


def _figura(st,fig,clave):
    fig.update_layout(margin=dict(b=95))
    fig.add_annotation(text=FUENTE_OGA,xref='paper',yref='paper',x=0,y=-.22,xanchor='left',showarrow=False,font=dict(size=10))
    st.plotly_chart(fig,width='stretch',key=clave)


def mostrar_geofisica_oga(territorio):
    import streamlit as st
    import plotly.express as px
    if not vista_habilitada(territorio,os.getenv('SIAMS_OGA_LOCAL'),st.get_option('server.address')):
        return
    subtitulo(st, 'Caracterización del subsuelo')
    try:
        curvas,puntos,docs=[cargar(RESULTADOS,n) for n in COLUMNAS]
    except (OSError,ValueError,UnicodeError):
        st.info('Información geotécnica y geofísica no disponible en esta instalación.')
        return
    ubicados=puntos_con_curva(puntos,curvas)
    vista=selector(st, 'Consulta del subsuelo',['Sondeos eléctricos verticales','Interpretación geofísica','Diseños de piezómetros','Estudios de suelos'], key='oga_geo_vista')
    if vista == 'Sondeos eléctricos verticales':
        a,b,c=st.columns(3)
        a.metric('SEV con registros',curvas.sev.nunique(), border=True)
        b.metric('SEV ubicados',len(ubicados), border=True)
        c.metric('Documentos',len(docs), border=True)
    if vista=='Sondeos eléctricos verticales':
        if not ubicados.empty:
            fondo=selector(st, 'Fondo cartográfico',['Mapa claro','OpenStreetMap','Plano sin mapa base'], key='oga_sev_fondo', nivel="filtro")
            fig=figura_mapa_sev(ubicados,fondo)
            st.plotly_chart(fig,width='stretch',key='oga_sev_mapa',
                config={'displayModeBar':False,'scrollZoom':True})
            st.caption(FUENTE_OGA)
        ids=sorted(curvas.sev.unique())
        sel=st.multiselect('Sondeos',ids,default=ids[:1],key='oga_sev_sel')
        d=curvas.loc[curvas.sev.isin(sel)]
        r=curva_graficable(d)
        if not r.empty:
            fig=px.scatter(r,x='ab2_m_num',y='resistividad_original_num',color='sev',symbol='mn_m',log_x=True,log_y=True,
                           hover_data=['mn_m','fila_excel'],labels={'ab2_m_num':'AB/2 (m)','resistividad_original_num':'Resistividad observada (Ω·m)','sev':'Sondeo','mn_m':'MN (m)'})
            _figura(st,fig,'oga_sev_curva')
        with st.expander('Registros y descarga'):
            st.dataframe(d.drop(columns=['fuente'],errors='ignore'),hide_index=True,width='stretch')
            st.download_button('Descargar selección OGA (CSV)',d.assign(fuente=FUENTE_OGA).to_csv(index=False).encode('utf-8-sig'),'oga_sev.csv','text/csv',key='oga_sev_csv')
        with st.expander('Metodología y control de calidad'):
            st.caption(f'{len(puntos)} puntos en la capa original; {len(ubicados)} coincidencias unívocas con el Excel. Los restantes no se cartografían como SEV con curva. Se conservan registros no numéricos y cambios de MN. AB/2 no es profundidad de capa; no se realiza inversión ni se interpreta litología.')
    elif vista=='Interpretación geofísica':
        from .oga_analisis_geofisica import mostrar_a05
        mostrar_a05(st,curvas)
    for nombre,grupo,clave in [('Diseños de piezómetros','Diseño de piezómetro','diseno'),('Estudios de suelos','Estudio de suelos','suelo')]:
        if vista==nombre:
            d=docs.loc[docs.grupo.eq(grupo)]
            if d.empty:
                st.info('Sin documentos en el catálogo.');continue
            archivo=st.selectbox('Documento OGA',d.archivo.tolist(),key=f'oga_geo_{clave}')
            fila=d.loc[d.archivo.eq(archivo)].iloc[0]
            st.caption(f'{fila.archivo} · {fila.paginas} página(s) · {FUENTE_OGA}')
            try:
                p=ruta_documento(RESULTADOS,fila.ruta_local)
            except ValueError:
                st.info('Documento local no disponible.');continue
            if p.suffix.lower()=='.png':
                st.image(str(p),caption=FUENTE_OGA)
            else:
                st.download_button('Consultar PDF original',p.read_bytes(),fila.archivo,'application/pdf',key=f'oga_geo_pdf_{clave}')
            st.dataframe(d[['archivo','paginas','ruta_original']],hide_index=True,width='stretch')
