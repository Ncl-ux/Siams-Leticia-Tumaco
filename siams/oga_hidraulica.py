"""Pruebas hidráulicas OGA Bogotá. Series originales y parámetros reportados."""
from .oga_ui import selector, subtitulo
import os
import numpy as np
import pandas as pd
from .oga_bogota import FUENTE_OGA, RAIZ, vista_habilitada

RESULTADOS = RAIZ / 'privado/oga_bogota/hidraulica/resultados'
COLUMNAS = {
    'bombeo': ['archivo','hoja','fila_excel','fecha','fase_original','profundidad_m_original',
               'presion_mbar_original','sonda_corregida_m_original'],
    'observacion': ['archivo','hoja','fila_excel','fecha','registro_original','profundidad_m_original',
                    'abatimiento_m_original','sonda_m_original'],
    'slug': ['archivo','equipo','fila_csv','fecha','temperatura_c_original','presion_m_original'],
    'parametros': ['pozo','metodo','T_m2_d','K_m_d','S','SD','SF','c_d','L_m','S_acuitardo',
                   'archivo','pagina','estado','fuente'],
}


def leer_tabla(carpeta, nombre):
    d = pd.read_csv(carpeta / f'{nombre}.csv', encoding='utf-8-sig', dtype=str, keep_default_na=False)
    if not set(COLUMNAS[nombre]).issubset(d.columns):
        raise ValueError('Esquema hidráulico incompleto')
    if 'fecha' in d:
        d['fecha'] = pd.to_datetime(d['fecha'], format='ISO8601', errors='coerce')
    return d


def serie_graficable(d, variable):
    """No interpola, corrige ni convierte registros. Excluye fechas ambiguas por archivo."""
    v = pd.to_numeric(d[variable], errors='coerce')
    repetido = d.duplicated(['archivo','fecha'], keep=False)
    ok = d.fecha.notna() & np.isfinite(v) & ~repetido
    r = d.loc[ok].copy()
    r['medicion'] = v.loc[ok]
    return r.sort_values('fecha')


def _figura(st, fig, clave):
    fig.update_layout(margin=dict(b=100))
    fig.add_annotation(text=FUENTE_OGA, xref='paper', yref='paper', x=0, y=-.24,
                       showarrow=False, xanchor='left', font=dict(size=10))
    st.plotly_chart(fig, width='stretch', key=clave)


def _descarga(st, d, nombre):
    d = d.assign(fuente_oga=FUENTE_OGA)
    st.download_button('Descargar selección OGA (CSV)', d.to_csv(index=False).encode('utf-8-sig'),
                       f'oga_bogota_{nombre}.csv', 'text/csv', key=f'oga_hid_csv_{nombre}')


def mostrar_hidraulica_oga(territorio):
    import streamlit as st
    import plotly.express as px
    if not vista_habilitada(territorio, os.getenv('SIAMS_OGA_LOCAL'), st.get_option('server.address')):
        return
    subtitulo(st, 'Ensayos hidráulicos')
    try:
        tablas = {n: leer_tabla(RESULTADOS, n) for n in COLUMNAS}
    except (OSError, ValueError, UnicodeError):
        st.info('Datos de pruebas hidráulicas OGA no disponibles en esta instalación.')
        return
    vista = selector(st, 'Consulta OGA', ['Bombeo y recuperación','Parámetros reportados','Slug test','Análisis hidráulico'], key='oga_hid_vista')
    if vista == 'Bombeo y recuperación':
        a,b,c = st.columns(3)
        a.metric('Registros de bombeo', len(tablas['bombeo']), border=True)
        b.metric('Registros de observación', len(tablas['observacion']), border=True)
        c.metric('Registros slug test', len(tablas['slug']), border=True)
    if vista == 'Análisis hidráulico':
        from .oga_analisis_hidraulica import mostrar_a04
        mostrar_a04(st, tablas)
        return
    if vista == 'Parámetros reportados':
        d = tablas['parametros']
        sel = st.selectbox('Parámetro hidráulico', ['T_m2_d','K_m_d'],
                           format_func=lambda x: {'T_m2_d':'Transmisividad (m²/d)','K_m_d':'Conductividad hidráulica (m/d)'}[x],key='oga_hid_param')
        v = pd.to_numeric(d[sel],errors='coerce')
        q = d.loc[np.isfinite(v) & v.gt(0)].assign(medicion=v)
        if not q.empty:
            fig = px.bar(q,x='metodo',y='medicion',color='pozo',barmode='group',
                         hover_data=['pagina','archivo'],labels={'medicion': 'T (m²/d)' if sel=='T_m2_d' else 'K (m/d)', 'metodo':'Método','pozo':'Punto'})
            _figura(st,fig,'oga_hid_param_fig')
        st.dataframe(d.drop(columns=['fuente']),hide_index=True,width='stretch')
        st.caption('Parámetros reportados en la tabla 4, página 28 del informe. No son un ajuste independiente ni se promedian entre métodos.')
        with st.expander('Metodología y control de calidad'):
            st.write('El informe considera más confiables los valores del piezómetro de observación PZ-13-0018. La recuperación no satisface completamente los supuestos teóricos. SD, SF y los demás símbolos se conservan según la tabla original.')
        _descarga(st,d,'parametros')
        return
    if vista == 'Slug test':
        nombre='slug'; d=tablas[nombre]
        variable=st.selectbox('Variable', ['presion_m_original','temperatura_c_original'],
                               format_func=lambda x: {'presion_m_original':'Presión reportada (M)','temperatura_c_original':'Temperatura (°C)'}[x],key='oga_hid_slug_var')
        grupo='equipo'
        st.caption('Registros de marzo de 2024. La cabecera del transductor identifica el pozo como 0PA50.')
        etiquetas={'presion_m_original':'Presión reportada (M)','temperatura_c_original':'Temperatura (°C)'}
    else:
        nombre=st.selectbox('Punto de monitoreo',['bombeo','observacion'],
                           format_func=lambda x: {'bombeo':'PZ-13-0015 · bombeo','observacion':'PZ-13-0018 · observación'}[x],key='oga_hid_pozo')
        d=tablas[nombre]
        etiquetas={'profundidad_m_original':'Profundidad corregida reportada (m)',
                   'presion_mbar_original':'Presión (mbar)', 'sonda_corregida_m_original':'Nivel de sonda corregido (m)',
                   'sonda_m_original':'Nivel medido con sonda (m)', 'abatimiento_m_original':'Abatimiento reportado (m)'}
        opciones=[v for v in etiquetas if v in d.columns]
        variable=st.selectbox('Variable',opciones,format_func=etiquetas.get,key=f'oga_hid_var_{nombre}')
        grupo='fase_original' if nombre=='bombeo' else 'registro_original'
    # La comprobación de duplicados ocurre antes de aplicar filtros de presentación.
    q=serie_graficable(d,variable)
    if not q.empty:
        grupos=sorted(q[grupo].unique())
        seleccion=st.multiselect('Equipo / fase registrada',grupos,default=grupos,key=f'oga_hid_grupos_{nombre}')
        q=q[q[grupo].isin(seleccion)]
    if not q.empty:
        fig=px.scatter(q,x='fecha',y='medicion',color=grupo,
                       labels={'fecha':'Fecha original','medicion':etiquetas[variable],grupo:'Registro'},
                       hover_data=['archivo'])
        if variable=='profundidad_m_original':
            fig.update_yaxes(autorange='reversed')
        _figura(st,fig,f'oga_hid_fig_{nombre}')
    else:
        st.caption('No hay observaciones graficables para la selección.')
    with st.expander('Datos y metodología'):
        st.caption(f'{len(d):,} filas de origen; {len(serie_graficable(d,variable)):,} graficables antes de filtros. Sin interpolación ni unión de vacíos.')
        if nombre=='slug':
            st.caption('Pressure(M) se conserva en su unidad original; no se resta presión barométrica ni se estima K. Faltan confirmar el instante de perturbación, la geometría y la compensación.')
        else:
            st.caption('Hojas 70 m Variable y Depurado, respectivamente. Se mantienen por separado las alternativas de procesamiento originales. Los códigos de registro se conservan sin reinterpretarlos como etapas. Los datos incluyen monitoreo anterior y posterior a la prueba.')
        st.dataframe(q.tail(200),hide_index=True,width='stretch')
        _descarga(st,q,nombre)
