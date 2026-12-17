"""A06: demanda facturada y escenarios de captación; no balance de acuífero."""
import calendar
import numpy as np
import pandas as pd

CAMPUS = 'Campus Ciudad Universitaria de Bogotá'
SUBTOTAL = 'Campus Universitario (Campus-hemeroteca-610-ICONTEC)'


def periodos_facturados(datos, serie):
    """Conserva periodos nominales completos, excluye duplicados y solapes."""
    d = datos.loc[datos.serie.eq(serie)].copy()
    for c in ('inicio', 'fin'):
        d[c] = pd.to_datetime(d[c], format='%Y-%m-%d', errors='coerce')
    d['volumen_m3'] = pd.to_numeric(d.valor_m3, errors='coerce')
    ok = (d.control.eq('') & d.inicio.notna() & d.fin.notna()
          & np.isfinite(d.volumen_m3) & d.volumen_m3.ge(0)
          & d.inicio.dt.is_month_start & d.fin.dt.is_month_end
          & d.inicio.le(d.fin) & d.inicio.dt.year.eq(d.fin.dt.year))
    d = d.loc[ok].sort_values('inicio').reset_index(drop=True)
    # No contar ningún periodo que se superponga a otro registro válido.
    conflicto = np.zeros(len(d), dtype=bool)
    for i in range(len(d)):
        solape = (d.inicio.le(d.fin.iloc[i]) & d.fin.ge(d.inicio.iloc[i])).to_numpy()
        if solape.sum() > 1:
            conflicto |= solape
    d = d.loc[~conflicto].copy()
    d['dias_nominales'] = (d.fin-d.inicio).dt.days+1
    d['m3_dia_nominal'] = d.volumen_m3/d.dias_nominales
    d['caudal_equiv_ls'] = d.m3_dia_nominal/86.4
    return d


def resumen_periodos(periodos, mes_final=12):
    """Solo periodos enteros; volumen completo únicamente con todos los días nominales."""
    if not 1 <= mes_final <= 12: raise ValueError('Mes final inválido')
    columnas=['anio','dias_nominales','dias_esperados','cobertura_pct','volumen_observado_m3','volumen_completo_m3','m3_dia_nominal','caudal_equiv_ls','variacion_pct']
    if periodos.empty: return pd.DataFrame(columns=columnas)
    filas=[]
    for y in range(int(periodos.inicio.dt.year.min()),int(periodos.fin.dt.year.max())+1):
        fin=pd.Timestamp(y,mes_final,calendar.monthrange(y,mes_final)[1]); ini=pd.Timestamp(y,1,1)
        d=periodos.loc[periodos.inicio.ge(ini)&periodos.fin.le(fin)]
        dias=int(d.dias_nominales.sum()); esperados=(fin-ini).days+1
        vol=float(d.volumen_m3.sum()) if dias else np.nan
        completo=vol if dias==esperados else np.nan
        filas.append(dict(anio=y,dias_nominales=dias,dias_esperados=esperados,cobertura_pct=100*dias/esperados,volumen_observado_m3=vol,volumen_completo_m3=completo,m3_dia_nominal=vol/dias if dias else np.nan,caudal_equiv_ls=vol/dias/86.4 if dias else np.nan))
    r=pd.DataFrame(filas)
    anterior=r.volumen_completo_m3.shift().where(lambda s:s.gt(0))
    r['variacion_pct']=100*(r.volumen_completo_m3/anterior-1)
    return r[columnas]


def lluvia_anual(serie, anio):
    """Sin imputación: total anual únicamente si están todos los días válidos."""
    idx=pd.date_range(f'{anio}-01-01',f'{anio}-12-31')
    if not isinstance(serie.index,pd.DatetimeIndex) or serie.index.has_duplicates or serie.index.tz is not None:
        raise ValueError('Índice diario inválido')
    s=pd.to_numeric(serie.reindex(idx),errors='coerce');s=s.where(np.isfinite(s)&s.ge(0))
    n=int(s.notna().sum())
    return (float(s.sum()) if n==len(idx) else np.nan,n,len(idx))


def potencial_captacion(lluvia_mm, area_m2, coeficiente, demanda_m3, meta_pct=10):
    vals=np.array([lluvia_mm,area_m2,coeficiente,demanda_m3,meta_pct],dtype=float)
    if not np.isfinite(vals).all() or lluvia_mm<0 or area_m2<0 or not 0<=coeficiente<=1 or demanda_m3<=0 or not 0<=meta_pct<=100:
        raise ValueError('Parámetros de escenario inválidos')
    v=lluvia_mm*area_m2*coeficiente/1000
    rendimiento=lluvia_mm*coeficiente/1000
    return {'captable_m3':v,'equivalencia_pct':100*v/demanda_m3,
            'sustitucion_max_pct':min(100,100*v/demanda_m3),
            'area_meta_m2':demanda_m3*meta_pct/100/rendimiento if rendimiento>0 else np.nan}


def simular_tanque(lluvia, area_m2, coeficiente, demanda_diaria_m3, capacidad_m3):
    """Balance diario, tanque inicialmente vacío, captación antes del consumo; demanda constante."""
    p=pd.to_numeric(lluvia,errors='coerce')
    if (not isinstance(p.index,pd.DatetimeIndex) or p.index.tz is not None or p.index.has_duplicates
        or len(p)==0 or not p.index.equals(pd.date_range(p.index[0],p.index[-1],freq='D'))
        or not p.index.equals(p.index.normalize()) or not np.isfinite(p).all() or p.lt(0).any()):
        raise ValueError('Se requiere precipitación diaria continua, no negativa y completa')
    potencial_captacion(0,area_m2,coeficiente,demanda_diaria_m3)
    if not np.isfinite(capacidad_m3) or capacidad_m3<0: raise ValueError('Capacidad inválida')
    s=0.; filas=[]
    for fecha,mm in p.items():
        v=mm*area_m2*coeficiente/1000; disponible=s+v
        rebose=max(0.,disponible-capacidad_m3); disponible-=rebose
        uso=min(demanda_diaria_m3,disponible); s=disponible-uso
        filas.append((fecha,v,uso,demanda_diaria_m3-uso,rebose,s))
    return pd.DataFrame(filas,columns=['fecha','captacion_m3','uso_m3','deficit_m3','rebose_m3','almacenamiento_m3'])


def mostrar_analisis_consumo(datos):
    import streamlit as st
    import plotly.express as px
    from .oga_bogota import RAIZ,FUENTE_OGA
    from .oga_analisis_recarga import cargar_lluvias
    st.markdown('#### Demanda y aprovechamiento de agua lluvia')
    disponibles=[x for x in (CAMPUS,SUBTOTAL) if x in set(datos.serie)]
    if not disponibles: st.info('Sin series EAAB de campus disponibles.');return
    serie=st.selectbox('Ámbito del análisis',disponibles,key='oga_a06_serie')
    p=periodos_facturados(datos,serie)
    if p.empty: st.info('Sin periodos evaluables.');return
    mes=st.selectbox('Comparar desde enero hasta el mes',list(range(1,13)),index=8,key='oga_a06_mes')
    r=resumen_periodos(p,mes); completo=r.dropna(subset=['volumen_completo_m3'])
    st.caption('Días nominales según los meses rotulados en el Excel; no son días de lectura comprobados. No se combinan campus y subtotal. Los periodos bimestrales no se prorratean.')
    if not completo.empty:
        u=completo.iloc[-1];a,b,c=st.columns(3)
        a.metric(f'Volumen comparable {int(u.anio)}',f'{u.volumen_completo_m3:,.0f} m³')
        b.metric('Media diaria nominal',f'{u.m3_dia_nominal:,.1f} m³/d')
        c.metric('Cambio interanual',f'{u.variacion_pct:+.1f} %' if np.isfinite(u.variacion_pct) else 'No evaluable')
        fig=px.bar(completo,x='anio',y='volumen_completo_m3',labels={'anio':'Año','volumen_completo_m3':'Volumen facturado (m³)'})
        fig.update_xaxes(type='category');fig.update_traces(marker_color='#26886c');st.plotly_chart(fig,width='stretch',key='oga_a06_anual')
    fig=px.scatter(p,x='inicio',y='m3_dia_nominal',hover_data=['fin','volumen_m3','dias_nominales'],labels={'inicio':'Inicio nominal','m3_dia_nominal':'m³/día nominales'})
    fig.update_traces(marker_color='#26886c');st.plotly_chart(fig,width='stretch',key='oga_a06_tasa')
    with st.expander('Cobertura y comparación interanual'):
        st.dataframe(r.round(2),hide_index=True,width='stretch')
        st.caption('Sin imputación; solo se compara contra el año inmediatamente anterior con cobertura nominal completa. Octubre de 2026 requiere verificar fechas reales de lectura.')
    anual=resumen_periodos(p).dropna(subset=['volumen_completo_m3']);anual=anual.loc[anual.volumen_completo_m3.gt(0)]
    if anual.empty or serie!=CAMPUS:
        st.caption('Escenarios de captación disponibles solo para Ciudad Universitaria con un año nominal completo.');return
    st.markdown('**Escenario de captación de cubiertas**')
    y=st.selectbox('Año de demanda',anual.anio.tolist(),index=len(anual)-1,key='oga_a06_anio')
    demanda=float(anual.loc[anual.anio.eq(y),'volumen_completo_m3'].iloc[0]);dias=366 if calendar.isleap(y) else 365
    fuentes,notas=cargar_lluvias(RAIZ);fuentes={n:s for n,(s,t) in fuentes.items() if t=='mm'}
    fuente=st.selectbox('Precipitación', ['Escenario hipotético']+list(fuentes),key='oga_a06_lluvia')
    s=None
    if fuente=='Escenario hipotético':
        lluvia=st.number_input('Precipitación anual hipotética (mm)',min_value=0.,value=800.,step=100.,key='oga_a06_mm')
    else:
        s=fuentes[fuente];lluvia,n,esperados=lluvia_anual(s,y)
        if not np.isfinite(lluvia):
            st.info(f'Precipitación anual no evaluable: {n}/{esperados} días válidos.');return
        st.caption(f'{lluvia:,.1f} mm · {n}/{esperados} días. Fuente: {fuente}.')
    a,b,c=st.columns(3)
    area=a.number_input('Cubierta horizontal (m²)',min_value=0.,value=10000.,step=1000.,key='oga_a06_area')
    coef=b.number_input('Coeficiente efectivo',min_value=0.,max_value=1.,value=.8,step=.05,key='oga_a06_coef')
    meta=c.number_input('Meta de sustitución (%)',min_value=0.,max_value=100.,value=10.,step=1.,key='oga_a06_meta')
    v=potencial_captacion(lluvia,area,coef,demanda,meta)
    a,b,c=st.columns(3);a.metric('Volumen captable',f"{v['captable_m3']:,.0f} m³/año")
    b.metric('Límite de sustitución',f"{v['sustitucion_max_pct']:.2f} %")
    c.metric('Área mínima teórica para meta',f"{v['area_meta_m2']:,.0f} m²" if np.isfinite(v['area_meta_m2']) else 'No evaluable')
    st.caption('V = P·A·C/1000. Escenario: no es ahorro comprobado ni recarga. Área y coeficiente son supuestos editables; demanda no potable y capacidad real pendientes.')
    if s is not None:
        capacidad=st.number_input('Capacidad del tanque (m³)',min_value=0.,value=500.,step=50.,key='oga_a06_tanque')
        t=simular_tanque(s.reindex(pd.date_range(f'{y}-01-01',f'{y}-12-31')),area,coef,demanda/dias,capacidad)
        uso=t.uso_m3.sum();st.metric('Sustitución simulada',f'{100*uso/demanda:.2f} %')
        st.caption(f'Uso simulado: {uso:,.0f} m³ · rebose: {t.rebose_m3.sum():,.0f} m³. Tanque vacío al inicio, aporte antes de demanda diaria constante; no dimensionamiento definitivo.')
        fig=px.line(t,x='fecha',y='almacenamiento_m3',labels={'fecha':'Fecha','almacenamiento_m3':'Almacenamiento (m³)'})
        st.plotly_chart(fig,width='stretch',key='oga_a06_almacen')
    st.caption(FUENTE_OGA)
    with st.expander('Alcance hidrogeológico y metodología'):
        st.markdown('La facturación EAAB es una entrada de agua a la red, no recarga ni extracción de pozos. Para cerrar el balance del campus hacen falta precipitación espacial, evapotranspiración real, escorrentía, vertimientos, bombeo efectivo, flujos laterales y cambios de almacenamiento. No se suman medidores internos ni se calcula recarga por diferencia.')
        st.markdown('Referencia: [Texas Water Development Board · Rainwater harvesting](https://www.twdb.texas.gov/innovativewater/rainwater/roofrunoff.asp).')
        for n in notas: st.caption(n)
