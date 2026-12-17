"""Vista climática del campus, habilitada únicamente en modo OGA local."""
from .oga_ui import subtitulo
import os
import pandas as pd
from siams.oga_bogota import FUENTE_OGA, RAIZ, vista_habilitada

RESULTADOS = RAIZ / 'privado/oga_bogota/clima/resultados'


def cargar_productos(carpeta):
    productos = []
    for nombre in ('diario', 'mensual', 'lluvia_registrada'):
        d = pd.read_csv(carpeta / f'{nombre}.csv')
        d['fecha'] = pd.to_datetime(d['fecha'], format='mixed', errors='raise')
        if d['fecha'].isna().any():
            raise ValueError('Fecha faltante en producto climático.')
        productos.append(d)
    return productos


def mostrar_clima_oga(territorio):
    import streamlit as st
    import plotly.express as px

    if not vista_habilitada(territorio, os.getenv('SIAMS_OGA_LOCAL'), st.get_option('server.address')):
        return
    subtitulo(st, 'Estaciones de Ciudad Universitaria')
    try:
        diario, mensual, lluvia = cargar_productos(RESULTADOS)
    except (OSError, ValueError):
        st.info('Datos meteorológicos del campus no disponibles en esta instalación.')
        return
    if diario.empty:
        st.info('No hay observaciones meteorológicas disponibles.')
        return
    with st.container(border=True):
        col1, col2, col3 = st.columns(3)
        estacion = col1.selectbox('Estación', sorted(diario.estacion.unique()), key='oga_clima_estacion')
        modo = col2.selectbox('Resolución', ['Diaria', 'Mensual', 'Lluvia · registros originales'], key='oga_clima_modo')
        d = {'Diaria':diario, 'Mensual':mensual, 'Lluvia · registros originales':lluvia}[modo]
        d = d.loc[d.estacion.eq(estacion)].copy()
        if d.empty:
            st.info('No hay registros de este tipo para la estación.')
            return
        variable = col3.selectbox('Variable', sorted(d.variable.unique()), key='oga_clima_variable')
    d = d.loc[d.variable.eq(variable)].sort_values('fecha')
    if modo.startswith('Lluvia'):
        meses = sorted(d.fecha.dt.strftime('%Y-%m').unique(), reverse=True)
        mes = st.selectbox('Mes', meses, key='oga_clima_mes')
        d = d.loc[d.fecha.dt.strftime('%Y-%m').eq(mes)]
        st.caption('Valores de la exportación original; no equivalen a acumulados diarios o mensuales calculados.')
    else:
        # Hacer visibles los días o meses completamente ausentes sin unir los vacíos.
        freq = 'D' if modo == 'Diaria' else 'MS'
        d = d.set_index('fecha').reindex(pd.date_range(d.fecha.min(), d.fecha.max(), freq=freq)).rename_axis('fecha').reset_index()
        st.caption('Media de las 24 horas observadas, con bloques de 10 o 15 minutos según estación.' if modo == 'Diaria'
                   else 'Media de días evaluables; solo meses con todos los días evaluables.')
    a,b,c = st.columns(3)
    a.metric('Periodos / registros', len(d), border=True)
    b.metric('Valores disponibles', int(d.valor.notna().sum()), border=True)
    if modo.startswith('Lluvia'):
        c.metric('Días con registros', d.fecha.dt.normalize().nunique(), border=True)
    else:
        c.metric('Cobertura de la selección', f'{100*d.valor.notna().mean():.1f} %', border=True)
    fig = px.scatter(d, x='fecha', y='valor', labels={'fecha':'Fecha', 'valor':variable})
    fig.update_traces(marker=dict(color='#218675', size=6, opacity=.8))
    fig.update_layout(margin=dict(b=95))
    fig.add_annotation(text=FUENTE_OGA, xref='paper', yref='paper', x=0, y=-0.27,
                       xanchor='left', showarrow=False, font=dict(size=10))
    st.plotly_chart(fig, width='stretch', key='oga_clima_grafica')
    with st.expander('Datos y metodología'):
        columnas = [c for c in ['fecha','valor','horas','registros','dias','dias_esperados'] if c in d]
        st.dataframe(d[columnas], hide_index=True, width='stretch')
        st.caption('Se conservan fechas originales sin ajustar zona horaria. Duplicados iguales se consolidan; conflictos se excluyen por variable. Presión LIATER convertida de mm Hg a hPa. Promedios por bloques de 10 min en Enfermería y 15 min en LIATER, luego horas y días con igual peso. Las medias son exploratorias; presencia horaria no garantiza cobertura instrumental completa. La semántica de lluvia y de intervalos requiere confirmación antes de acumular o validar productos satelitales.')
