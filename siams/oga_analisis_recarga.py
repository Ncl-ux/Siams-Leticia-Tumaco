"""A02: respuesta temporal de niveles a lluvia; no estima recarga volumétrica."""
from .oga_ui import selector
from pathlib import Path
import numpy as np
import pandas as pd


def serie_diaria(fechas, valores, no_negativa=False):
    f = pd.DatetimeIndex(pd.to_datetime(fechas, format='mixed', errors='raise'))
    if f.hasnans or f.tz is not None or not f.equals(f.normalize()) or f.has_duplicates:
        raise ValueError('Fechas diarias no únicas, inválidas o con hora/zona.')
    v = pd.to_numeric(pd.Series(valores), errors='coerce').to_numpy(dtype=float)
    s = pd.Series(v, index=f).sort_index()
    s = s.where(np.isfinite(s))
    if no_negativa:
        s = s.where(s.ge(0))
    return s.asfreq('D') if len(s) else s


def ocurrencia_liater(datos):
    """Indicador positivo, no acumulado: exige presencia de las 96 franjas de 15 min."""
    d = datos.loc[datos.estacion.eq('LIATER Atmósfera') & datos.variable.eq('Lluvia reportada (mm)'), ['fecha','valor']].copy()
    d['fecha'] = pd.to_datetime(d.fecha, format='mixed', errors='raise')
    d['valor'] = pd.to_numeric(d.valor, errors='coerce')
    d = d.loc[d.fecha.notna() & np.isfinite(d.valor) & d.valor.ge(0)]
    if d.empty:
        return pd.Series(dtype=float, index=pd.DatetimeIndex([]))
    # Conflictos en un instante: ese instante no es usable.
    g = d.groupby('fecha').valor.agg(['first','nunique'])
    g = g.loc[g['nunique'].eq(1)]
    b = g['first'].groupby(g.index.floor('15min')).max()
    r = b.resample('D').agg(['count','max'])
    return r['max'].gt(0).astype(float).where(r['count'].eq(96))


def cargar_lluvias(raiz):
    """Fuentes separadas, sin sustitución de faltantes ni mezcla de estaciones."""
    raiz = Path(raiz); fuentes = {}; notas = []
    try:
        p = raiz/'privado/oga_bogota/clima/resultados/lluvia_registrada.csv'
        s = ocurrencia_liater(pd.read_csv(p))
        if s.notna().any(): fuentes['OGA · LIATER (indicador 0/1)'] = (s, 'indicador')
    except (OSError, ValueError, KeyError): notas.append('LIATER no disponible o formato inválido.')
    try:
        d = pd.read_csv(raiz/'data/processed/actualizacion/nasa_power_bogota.csv')
        s = serie_diaria(d.fecha, d.precipitacion_mm_dia, True)
        if s.notna().any(): fuentes['NASA POWER · Bogotá'] = (s, 'mm')
    except (OSError, ValueError, KeyError): notas.append('NASA POWER diario no disponible o formato inválido.')
    try:
        d = pd.read_csv(raiz/'data/processed/ideam_bogota/diario.csv', dtype={'CodigoEstacion':str})
        d = d.loc[d.Variable.eq('Precipitación') & d.Unidad.eq('mm')]
        for cod, g in d.groupby('CodigoEstacion'):
            try:
                s = serie_diaria(g.Fecha, g.Valor, True)
                if s.notna().any(): fuentes[f'IDEAM · {cod}'] = (s,'mm')
            except ValueError: notas.append(f'IDEAM {cod}: fechas inválidas o duplicadas.')
    except (OSError, ValueError, KeyError): notas.append('IDEAM diario no disponible o formato inválido.')
    return fuentes, notas


def pares_respuesta(profundidad, lluvia, inicio, fin, ventana=1, max_rezago=30):
    """Mismos días de respuesta para todos los rezagos; no cruza días ausentes."""
    if ventana not in (1, 3, 7, 14, 30) or not 0 <= max_rezago <= 60:
        raise ValueError('Ventana o rezago inválido.')
    inicio, fin = pd.Timestamp(inicio).normalize(), pd.Timestamp(fin).normalize()
    if inicio > fin: raise ValueError('Intervalo inválido.')
    idx = pd.date_range(inicio-pd.Timedelta(days=max_rezago+ventana),fin)
    d = profundidad.reindex(idx)
    p = lluvia.reindex(idx)
    # Cambio de nivel relativo: positivo indica menor profundidad respecto al día anterior.
    r = pd.DataFrame({'ascenso_m':-d.diff()},index=idx)
    acum = p.rolling(ventana,min_periods=ventana).sum()
    for k in range(max_rezago+1): r[f'lag_{k}'] = acum.shift(k)
    return r.loc[inicio:fin].dropna()


def correlaciones(pares, minimo=30):
    filas=[]
    for c in pares.columns:
        if not c.startswith('lag_'): continue
        x,y=pares[c],pares.ascenso_m
        ok=len(x)>=minimo and x.nunique()>1 and y.nunique()>1
        filas.append({'rezago_d':int(c[4:]),'n':len(x),
                      'pearson':x.corr(y) if ok else np.nan,
                      'spearman':x.rank().corr(y.rank()) if ok else np.nan})
    return pd.DataFrame(filas)


def mostrar_analisis_recarga(diarias, ident):
    import streamlit as st
    import plotly.express as px
    from .oga_bogota import RAIZ,FUENTE_OGA
    st.markdown('#### Respuesta del nivel a la lluvia')
    st.caption('Análisis exploratorio de cambios diarios de profundidad. No estima recarga ni demuestra causalidad.')
    fuentes, notas=cargar_lluvias(RAIZ)
    punto=diarias.loc[diarias.id.eq(ident)]
    if not fuentes or punto.empty:
        st.info('No hay series coincidentes disponibles para este punto.')
        return
    profundidad=serie_diaria(punto.dia,punto.profundidad_m)
    nombre=st.selectbox('Fuente de lluvia',list(fuentes),key='oga_a02_fuente')
    lluvia,tipo=fuentes[nombre]
    ini=max(profundidad.first_valid_index(),lluvia.first_valid_index(),pd.Timestamp('2024-01-01'))
    fin=min(profundidad.last_valid_index(),lluvia.last_valid_index())
    if ini>fin:
        st.info('No hay solape desde 2024 para esta selección.'); return
    f=st.date_input('Periodo de respuesta',value=(ini.date(),fin.date()),min_value=ini.date(),max_value=fin.date(),key='oga_a02_periodo_'+ident+'_'+nombre)
    if len(f)!=2: return
    a,b=st.columns(2)
    ventana=a.selectbox('Ventana antecedente (días)',[1,3,7,14,30],index=0,key='oga_a02_ventana')
    rezago=b.slider('Rezago máximo (días)',0,30,14,key='oga_a02_rezago')
    pares=pares_respuesta(profundidad,lluvia,*f,ventana,rezago)
    tabla=correlaciones(pares)
    st.metric('Días comunes a todos los rezagos',len(pares))
    st.caption('Respuesta positiva = ascenso relativo. Rezago 0 usa lluvia y cambio del mismo día, sin establecer su orden intradiario. Rezago 1 usa lluvia hasta el día anterior.')
    if tipo=='indicador': st.caption('LIATER: número de días con algún registro positivo en la ventana, no milímetros acumulados. Se exige presencia de 96 franjas de 15 minutos por día.')
    vista=selector(st, 'Gráfica',['Hidrograma','Correlaciones','Dispersión'], key='oga_a02_grafica', nivel='chips')
    if vista=='Hidrograma' and not pares.empty:
        import plotly.graph_objects as go
        from plotly.subplots import make_subplots
        periodo = pd.date_range(pd.Timestamp(f[0]), pd.Timestamp(f[1]))
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=.08)
        fig.add_trace(go.Bar(x=periodo, y=lluvia.reindex(periodo), name='Lluvia registrada'), row=1,col=1)
        fig.add_trace(go.Scatter(x=periodo,y=profundidad.reindex(periodo),name='Profundidad',mode='lines+markers',connectgaps=False,marker=dict(size=3)),row=2,col=1)
        fig.update_yaxes(title_text='mm/día' if tipo=='mm' else 'Indicador 0/1',row=1,col=1)
        fig.update_yaxes(title_text='Profundidad (m)',autorange='reversed',row=2,col=1)
        fig.update_layout(height=440,showlegend=False)
        st.plotly_chart(fig,width='stretch',key='oga_a02_hidrograma')
    if vista=='Correlaciones' and tabla.spearman.notna().any():
        fig=px.line(tabla,x='rezago_d',y=['pearson','spearman'],markers=True,labels={'rezago_d':'Rezago (días)','value':'Coeficiente descriptivo','variable':'Método'})
        fig.add_hline(y=0,line_dash='dash'); fig.update_yaxes(range=[-1,1]); st.plotly_chart(fig,width='stretch',key='oga_a02_corr')
    if vista=='Dispersión' and tabla.spearman.notna().any():
        k=st.selectbox('Rezago para examinar pares',tabla.rezago_d.tolist(),key='oga_a02_par')
        fig=px.scatter(pares,x=f'lag_{k}',y='ascenso_m',labels={f'lag_{k}':'Lluvia antecedente (mm)' if tipo=='mm' else 'Días con registro positivo','ascenso_m':'Ascenso relativo (m/día)'})
        st.plotly_chart(fig,width='stretch',key='oga_a02_disp')
    if not tabla.spearman.notna().any(): st.info('Menos de 30 pares comunes o serie constante: coeficientes no evaluables.')
    st.caption(FUENTE_OGA+' Niveles piezométricos; lluvia: '+nombre+'.')
    with st.expander('Metodología y controles de interpretación'):
        st.dataframe(tabla.round(3),hide_index=True)
        st.caption('Se exige cambio entre días consecutivos y ventana completa de lluvia para todos los rezagos. Sin imputar. Mínimo exploratorio: 30 pares; sin valores p ni selección automática del mejor rezago. Autocorrelación, estacionalidad, bombeo, presión y referencia de medición pueden confundir la asociación. La mediana diaria no garantiza medición estática. No se calcula recarga, que requiere información adicional como rendimiento específico y curva de recesión.')
        for n in notas: st.caption(n)
