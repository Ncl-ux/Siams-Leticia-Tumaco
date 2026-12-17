"""Vista de diagnóstico OGA: solo local, sin sustituir datos públicos."""
from .oga_ui import selector, subtitulo
from pathlib import Path
import os

import numpy as np
import pandas as pd

FUENTE_OGA = 'Fuente: Oficina de Gestión Ambiental de la Sede Bogotá, Universidad Nacional de Colombia.'
RAIZ = Path(__file__).resolve().parents[1]
RESULTADOS = RAIZ / 'privado' / 'oga_bogota' / 'piezometria' / 'resultados'
COL_INV = ['id', 'tipo', 'estado', 'profundidad_reportada_m', 'unidad_captada']
COL_NIV = ['fila_excel', 'id', 'fecha_original_iso', 'profundidad_original', 'metodo', 'alertas']
BLOQUEOS = {'SIN_ID', 'ID_NO_INVENTARIADO', 'FECHA_NO_INTERPRETABLE',
             'ID_FECHA_REPETIDOS', 'SECO_O_NO_MONITOREADO', 'PROFUNDIDAD_NO_NUMERICA'}


def vista_habilitada(territorio, opcion, direccion):
    """Control defensivo, no autenticación; requiere activación y escucha loopback."""
    return territorio == 'Bogotá' and opcion == '1' and direccion in ('127.0.0.1', '::1')


def cargar_revision(carpeta):
    carpeta = Path(carpeta)
    inv = pd.read_csv(carpeta / 'inventario_puntos.csv', usecols=COL_INV,
                      dtype=str, keep_default_na=False, encoding='utf-8-sig')
    niv = pd.read_csv(carpeta / 'niveles_revision.csv', usecols=COL_NIV,
                      dtype=str, keep_default_na=False, encoding='utf-8-sig')
    if inv.empty or inv['id'].eq('').any() or inv['id'].duplicated().any():
        raise ValueError('Inventario vacío o con identificadores inválidos.')
    niv['fecha'] = pd.to_datetime(niv['fecha_original_iso'], format='ISO8601', errors='coerce')
    niv['profundidad_m'] = pd.to_numeric(niv['profundidad_original'], errors='coerce')
    bloqueo = niv['alertas'].map(lambda texto: bool(BLOQUEOS.intersection(texto.split(';'))))
    claves_repetidas = niv.duplicated(['id', 'fecha'], keep=False)
    niv['graficable'] = (niv['id'].isin(inv['id']) & niv['fecha'].notna()
                         & np.isfinite(niv['profundidad_m']) & ~bloqueo & ~claves_repetidas)
    return inv, niv


def mostrar_revision_oga(territorio):
    import streamlit as st

    if not vista_habilitada(territorio, os.getenv('SIAMS_OGA_LOCAL'), st.get_option('server.address')):
        return
    subtitulo(st, 'Monitoreo del campus')
    try:
        inv, niv = cargar_revision(RESULTADOS)
    except (OSError, ValueError, UnicodeError):
        st.info('Información piezométrica no disponible en esta instalación.')
        return
    vista = selector(st, 'Consulta del punto', ['Serie histórica', 'Fluctuaciones', 'Respuesta a la lluvia', 'Coherencia entre puntos', 'Datos y calidad'], key='oga_piezo_vista')
    if vista == 'Serie histórica':
        a, b, c = st.columns(3)
        a.metric('Puntos inventariados', len(inv), border=True)
        b.metric('Registros históricos', len(niv), border=True)
        c.metric('Observaciones graficables', int(niv['graficable'].sum()), border=True)
    ident = st.selectbox('Punto de monitoreo', inv['id'].tolist(), key='oga_bogota_punto')
    if vista in ('Fluctuaciones', 'Coherencia entre puntos'):
        from .oga_analisis_piezometria import mostrar_analisis_piezometrico
        mostrar_analisis_piezometrico(inv, niv, ident, vista)
        return
    if vista == 'Respuesta a la lluvia':
        from .oga_analisis_piezometria import medianas_diarias
        from .oga_analisis_recarga import mostrar_analisis_recarga
        mostrar_analisis_recarga(medianas_diarias(niv), ident)
        return
    punto = niv.loc[niv['id'].eq(ident)].copy()
    serie = punto.loc[punto['graficable']].sort_values('fecha')
    if vista == 'Serie histórica':
        st.caption('Profundidad del agua reportada (m), según la referencia original de medición.')
        if not serie.empty:
            import plotly.express as px

            serie = serie.assign(control=np.where(serie['alertas'].eq(''),
                                 'Sin alerta automática', 'Metadatos / control pendiente'))
            fig = px.scatter(serie, x='fecha', y='profundidad_m',
                             labels={'fecha': 'Fecha', 'profundidad_m': 'Profundidad (m)',
                                     'control': 'Control de calidad'}, hover_data=['fila_excel', 'control'])
            fig.update_yaxes(autorange='reversed')
            fig.update_layout(margin=dict(b=95))
            fig.add_annotation(text=FUENTE_OGA, xref='paper', yref='paper',
                               x=0, y=-0.27, xanchor='left', showarrow=False, font=dict(size=10))
            st.plotly_chart(fig, width='stretch', key='oga_bogota_profundidad')
        else:
            st.info('No hay observaciones graficables para este punto con los controles actuales.')
        with st.expander('Ficha del punto'):
            st.dataframe(inv.loc[inv['id'].eq(ident), COL_INV], hide_index=True)
        return
    st.dataframe(inv.loc[inv['id'].eq(ident), COL_INV], hide_index=True)
    with st.expander('Metodología y control de calidad'):
        st.caption(f'{len(punto)} filas de origen; {len(serie)} graficables; '
                   f'{len(punto)-len(serie)} no graficadas. Se mantienen todas en el archivo local.')
        st.caption('Profundidad original, sin homologar referencia de medición. '
                   'No se grafica altura piezométrica ni se unen vacíos temporales.')
        st.metric('Filas con alertas en el punto', int(punto['alertas'].ne('').sum()))
        if st.checkbox('Mostrar últimas 200 filas del punto', key='oga_bogota_filas'):
            st.dataframe(punto.sort_values('fecha', na_position='first').tail(200)[COL_NIV + ['graficable']],
                         hide_index=True)
        st.caption('Sin alerta automática no significa validado. Anual2026 y hojas mensuales '
                   'siguen pendientes de conciliación.')
