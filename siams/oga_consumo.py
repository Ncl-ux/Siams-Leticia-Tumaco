"""Consulta local de consumo OGA; no combina redes ni estima balances."""
from .oga_ui import selector
import os
from pathlib import Path
import numpy as np
import pandas as pd
from .oga_bogota import FUENTE_OGA, RAIZ, vista_habilitada

RESULTADOS = RAIZ / 'privado/oga_bogota/consumo/resultados'
FUENTES = {
    'Facturación EAAB': ('facturacion','serie','inicio','valor_m3','m³ por periodo'),
    'Medidores ultrasónicos': ('ultrasonicos','serie','fecha','valor_m3_dia','m³/día'),
    'Medidores mecánicos': ('mecanicos','medidor','fecha','valor_m3','m³ por registro'),
    'Dispensadores': ('dispensadores','medidor','fecha','valor_m3','m³ por registro'),
}


def cargar_consumo(carpeta, fuente):
    nombre,idcol,fecha,valor,_=FUENTES[fuente]
    d=pd.read_csv(Path(carpeta)/f'{nombre}.csv',dtype=str,keep_default_na=False,encoding='utf-8-sig')
    req={idcol,fecha,valor,'control','archivo','fila_excel','valor_original'}
    if not req.issubset(d.columns):raise ValueError('Esquema de consumo incompleto')
    return d


def serie_graficable(d, fuente):
    _,idcol,fecha,valor,_=FUENTES[fuente]
    r=d.copy();r['fecha_grafica']=pd.to_datetime(r[fecha],format='%Y-%m-%d',errors='coerce')
    r['valor_grafica']=pd.to_numeric(r[valor],errors='coerce')
    ok=(r.control.eq('') & r[idcol].ne('') & r.fecha_grafica.notna() & np.isfinite(r.valor_grafica) & r.valor_grafica.ge(0))
    ok &= ~r.duplicated([idcol,'fecha_grafica'],keep=False)
    return r.loc[ok].sort_values('fecha_grafica')


def figura_consumo(d, fuente):
    import plotly.express as px
    _,_,_,_,unidad=FUENTES[fuente]
    extra=[x for x in ('periodo_original','fin','edificio','tipo','fecha_original','fila_excel') if x in d]
    fig=px.scatter(d,x='fecha_grafica',y='valor_grafica',hover_data=extra,labels={'fecha_grafica':'Fecha / inicio del periodo','valor_grafica':unidad})
    fig.update_traces(marker=dict(color='#26886c',size=6))
    fig.update_layout(margin=dict(b=100),height=420)
    fig.add_annotation(text=FUENTE_OGA,xref='paper',yref='paper',x=0,y=-.24,xanchor='left',showarrow=False,font=dict(size=10))
    return fig


def mostrar_consumo_oga(territorio):
    import streamlit as st
    if not vista_habilitada(territorio,os.getenv('SIAMS_OGA_LOCAL'),st.get_option('server.address')):return
    fuente=selector(st, 'Fuente de consumo',list(FUENTES), key='oga_consumo_fuente')
    try:d=cargar_consumo(RESULTADOS,fuente)
    except (OSError,ValueError,UnicodeError):
        st.info('Datos de consumo no disponibles en esta instalación.');return
    if fuente=='Facturación EAAB':
        vista=selector(st, 'Consulta de facturación',['Registros facturados','Demanda y aprovechamiento'], key='oga_consumo_vista', nivel='filtro')
        if vista=='Demanda y aprovechamiento':
            from .oga_analisis_consumo import mostrar_analisis_consumo
            mostrar_analisis_consumo(d)
            return
    _,idcol,_,_,unidad=FUENTES[fuente]
    opciones=sorted(d.loc[d[idcol].ne(''),idcol].unique())
    if not opciones:
        st.info('No hay series disponibles.');return
    preferida=next((i for i,v in enumerate(opciones) if v.startswith('Campus Universitario (')),0)
    ident=st.selectbox('Serie o medidor',opciones,index=preferida,key=f'oga_consumo_serie_{fuente}')
    r=d.loc[d[idcol].eq(ident)].copy();g=serie_graficable(r,fuente)
    if fuente=='Facturación EAAB':
        st.caption('Volumen reportado por periodo de facturación: mensual o bimestral. Las series de campus y componentes se superponen.')
    elif fuente=='Medidores ultrasónicos':
        st.caption('Consumo diario reportado; las fechas históricas ambiguas no se incluyen en la gráfica.')
    else:
        st.caption('Volumen reportado por registro de medidor; no se supone un intervalo mensual exacto ni se suman medidores.')
        if 'edificio' in r:st.caption(' · '.join(sorted(set(r.edificio)-{''})))
    a,b,c=st.columns(3)
    a.metric('Registros',len(r), border=True)
    b.metric('Graficables',len(g), border=True)
    c.metric('En revisión / sin valor',len(r)-len(g), border=True)
    if not g.empty:
        anos=sorted(g.fecha_grafica.dt.year.unique().tolist())
        seleccion=st.multiselect('Años',anos,default=anos,key=f'oga_consumo_anos_{fuente}_{ident}')
        g=g.loc[g.fecha_grafica.dt.year.isin(seleccion)]
        if not g.empty:st.plotly_chart(figura_consumo(g,fuente),width='stretch',key='oga_consumo_figura')
    else:st.caption('No hay valores con fecha y volumen evaluables en esta serie.')
    with st.expander('Datos originales y metodología'):
        st.caption('Se mantienen las fuentes por separado para evitar doble conteo. Los periodos EAAB no se prorratean; no se usa el subtotal cero cuando faltan todos los componentes. En ultrasónicos, fechas Excel ambiguas del bloque histórico hasta el 01/06/2024 se dejan sin asignación; fechas de texto se interpretan mes/día conforme a las fechas no ambiguas. Fechas mecánicas en texto se interpretan día/mes, sin reconciliación de calendarios. No se rellenan vacíos, ni se suman duplicados, ni se calculan balances en las tablas originales. El análisis A06 se presenta por separado. Litros de dispensadores se convierten a m³ dividiendo por 1000. Los periodos de facturación no implican cobertura completa.')
        st.dataframe(r,hide_index=True,width='stretch')
        st.caption(FUENTE_OGA)
