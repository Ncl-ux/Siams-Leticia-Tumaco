"""Vistas OGA separadas de las bases previas: activación local y citación visible."""
from .oga_ui import selector, subtitulo
import os
import pandas as pd
from .oga_bogota import FUENTE_OGA, RAIZ, vista_habilitada
from .oga_fq_datos import leer_laboratorio, leer_isotopos, calcular
from .oga_analisis_facies import mostrar_facies, mostrar_interpretacion_isotopica

RESULTADOS = RAIZ / 'privado/oga_bogota/hidrogeoquimica/resultados'


def _figura(st, fig, key):
    fig.update_layout(margin=dict(b=105))
    fig.add_annotation(text=FUENTE_OGA, xref='paper', yref='paper', x=0, y=-.24,
                       showarrow=False, xanchor='left', font=dict(size=10))
    st.plotly_chart(fig, width='stretch', key=key)


def mostrar_fq_oga(territorio):
    import streamlit as st
    import plotly.express as px
    import plotly.graph_objects as go
    from .hidrogeoquimica import _piper, _stiff
    if not vista_habilitada(territorio, os.getenv('SIAMS_OGA_LOCAL'), st.get_option('server.address')):
        return
    subtitulo(st, 'Resultados de laboratorio')
    try:
        d = leer_laboratorio(RESULTADOS/'laboratorio.csv')
    except (OSError, ValueError, KeyError):
        st.info('Datos de laboratorio OGA no disponibles en esta instalación.')
        return
    if d.empty:
        return
    vista=selector(st, 'Consulta hidroquímica',['Parámetros','Diagramas','Interpretación','Datos y método'], key='oga_fq_vista')
    if vista == 'Parámetros':
        a,b,c = st.columns(3)
        a.metric('Informes', d.informe.nunique(), border=True)
        b.metric('Resultados extraídos',len(d), border=True)
        c.metric('Periodo',f'{d.fecha.dt.year.min()}–{d.fecha.dt.year.max()}', border=True)
    if vista=='Interpretación':
        mostrar_facies(st,d,_figura)
        return
    tipos = sorted(d.tipo_revision.unique())
    sel = st.multiselect('Tipo de agua (según revisión de etiquetas)', tipos, default=tipos, key='oga_fq_tipo')
    d = d[d.tipo_revision.isin(sel)]
    puntos = sorted(d.punto.unique())
    pts = st.multiselect('Puntos de muestreo',puntos,default=puntos,key='oga_fq_puntos')
    d = d[d.punto.isin(pts)]
    if d.empty:
        return
    if vista=='Parámetros':
        opciones = d[['parametro','unidad']].drop_duplicates().sort_values(['parametro','unidad'])
        par,unidad = st.selectbox('Parámetro', list(opciones.itertuples(index=False,name=None)),format_func=lambda x:f'{x[0]} · {x[1]}',key='oga_fq_par')
        q=d[(d.parametro==par)&(d.unidad==unidad)].copy()
        q['valor'] = pd.to_numeric(q.resultado.str.strip().str.lstrip('<>').str.strip().str.replace(',','.',regex=False), errors='coerce')
        q['resultado_tipo']=q.resultado.str.strip().str[0].map({'<':'Bajo límite','>':'Sobre límite'}).fillna('Cuantificado')
        fig=px.scatter(q,x='fecha',y='valor',color='punto',symbol='resultado_tipo',hover_data=['informe','resultado','tipo'],labels={'valor':unidad,'fecha':'Fecha','punto':'Punto','resultado_tipo':'Resultado'})
        _figura(st,fig,'oga_fq_serie')
        st.caption('Los símbolos de límite representan el umbral reportado, no una concentración medida.')
        return
    st.caption('Balance iónico parcial, sin inferir Na/K. Se excluyen composiciones incompletas e identidades por conciliar; filtro exploratorio, no certificación.')
    regla=st.selectbox('Valores bajo límite', ['LD/2','0','LD'], key='oga_fq_ld')
    tol=st.selectbox('Máximo error absoluto del balance parcial (%)',[5,10,15,20],index=1,key='oga_fq_tol')
    filas=[]; gibbs=[]; revision=[]
    for ident,m in d.groupby('informe'):
        v=calcular(m,regla)
        if v is None:
            revision.append(dict(informe=ident,estado='Composición incompleta o inválida'));continue
        revision.append(dict(informe=ident,estado='Calculado',error_pct=v['error'],tipo=m.tipo_revision.iloc[0]))
        if abs(v['error'])>tol or m.tipo_revision.iloc[0]=='Por conciliar':
            continue
        g=v.pop('gibbs'); v.update(informe=str(ident),grupo=str(m.punto.iloc[0]));filas.append(v)
        if g is not None:gibbs.append(dict(informe=ident,cat=g[0],an=g[1],sdt=g[2]))
    if vista=='Diagramas' and filas:
        ions=pd.DataFrame(filas)
        ids=st.multiselect('Informes para diagramas',ions.informe.tolist(),default=ions.informe.head(6).tolist(),key='oga_fq_diagramas')
        ions=ions[ions.informe.isin(ids)]
        if not ions.empty:
            diagrama=selector(st, 'Diagrama',['Piper','Stiff','Gibbs'], key='oga_fq_tipo_diagrama', nivel='chips')
            if diagrama=='Piper':
                _figura(st,_piper(ions),'oga_fq_piper')
            elif diagrama=='Stiff':
                r=ions.loc[ions.informe.eq(st.selectbox('Informe Stiff',ions.informe.tolist(),key='oga_fq_stiff_id'))].iloc[0]
                _figura(st,_stiff(r),'oga_fq_stiff')
            else:
                g=pd.DataFrame(gibbs)
                if not g.empty:
                    g=g[g.informe.isin(ids)]
                    if not g.empty:
                        fig=go.Figure()
                        for k,n in [('cat','Catiónico'),('an','Aniónico')]:
                            fig.add_scatter(x=g[k],y=g.sdt,mode='markers',name=n,text=g.informe)
                        fig.update_xaxes(title='Razón molar',range=[0,1]);fig.update_yaxes(title='SDT estimado (ST−SST), mg/L',type='log')
                        _figura(st,fig,'oga_fq_gibbs')
                    else:
                        st.caption('Sin datos Gibbs para los informes seleccionados.')
                else:
                    st.caption('Sin datos Gibbs evaluables.')
    elif vista=='Diagramas':
        st.caption('No hay composiciones completas dentro del criterio seleccionado.')
    if vista=='Datos y método':
        st.caption('Balance parcial según el núcleo SIAMS: no incluye todos los iones minoritarios ni amonio. Umbral de visualización exploratorio, no certificación. No se infiere Na/K. Se excluyen del diagrama muestras con identidad o matriz por conciliar. No se fusionan con bases anteriores; cotejo individual pendiente.')
        st.dataframe(pd.DataFrame(revision),hide_index=True,width='stretch')
        st.dataframe(d[['informe','punto_original','procedencia','tipo','tipo_revision','fecha','parametro','unidad','resultado']],hide_index=True,width='stretch')
        st.download_button('Descargar selección OGA (CSV)',d.to_csv(index=False).encode('utf-8-sig'),'oga_bogota_laboratorio.csv','text/csv',key='oga_fq_csv')
        for archivo,nombre in [('historico_2017.csv','Histórico 2017'),('consolidado_2022_2023.csv','Consolidado 2022–2023')]:
            if (RESULTADOS/archivo).is_file():
                st.markdown('**'+nombre+' · transcripción separada**')
                st.dataframe(pd.read_csv(RESULTADOS/archivo,dtype=str,keep_default_na=False),hide_index=True,width='stretch')


def mostrar_isotopos_oga(territorio):
    import streamlit as st
    import plotly.express as px
    if not vista_habilitada(territorio, os.getenv('SIAMS_OGA_LOCAL'), st.get_option('server.address')):
        return
    subtitulo(st, 'Campañas de muestreo')
    try:
        d=leer_isotopos(RESULTADOS/'isotopos.csv')
    except (OSError, ValueError, KeyError):
        st.info('Datos isotópicos OGA no disponibles en esta instalación.');return
    vista=selector(st, 'Consulta isotópica',['Pares isotópicos','Exceso de deuterio','Comparación','Datos y método'], key='oga_iso_vista')
    if vista == 'Pares isotópicos':
        a,b=st.columns(2)
        a.metric('Filas de campaña',len(d), border=True)
        b.metric('Pares numéricos',int(d.par.sum()), border=True)
    if vista=='Comparación':
        mostrar_interpretacion_isotopica(st,d,_figura)
        return
    if vista in ('Pares isotópicos','Exceso de deuterio'):
        p=d[d.par].copy()
        sel=st.multiselect('Puntos OGA',sorted(p.punto.unique()),default=sorted(p.punto.unique()),key='oga_iso_pts')
        p=p[p.punto.isin(sel)]
        if not p.empty:
            if vista=='Pares isotópicos':
                fig=px.scatter(p,x='d18O',y='d2H',color='punto',hover_data=['fecha','muestra','exceso_d'],labels={'d18O':'δ¹⁸O (mUr)','d2H':'δ²H (mUr)','exceso_d':'Exceso d (mUr)','punto':'Punto'})
                _figura(st,fig,'oga_iso_pares')
            else:
                fig=px.scatter(p,x='fecha',y='exceso_d',color='punto',hover_data=['muestra'],labels={'fecha':'Fecha','exceso_d':'δ²H − 8δ¹⁸O (mUr)'})
                _figura(st,fig,'oga_iso_d')
    st.caption('Unidades según el Excel original. Escala de referencia isotópica por confirmar; no se ajusta línea meteórica local ni se combina con IDEAM.')
    if vista=='Datos y método':
        st.caption('Se mantienen los valores originales y las filas sin pares. El exceso de deuterio es descriptivo y no permite atribuir por sí solo un origen. Verificar el par de lluvia de noviembre de 2022 y conciliar con la base Campus existente.')
        st.dataframe(d[['muestra','punto_original','fecha','d18O_original','d2H_original','par','exceso_d']],hide_index=True,width='stretch')
        st.download_button('Descargar datos isotópicos OGA (CSV)',d.to_csv(index=False).encode('utf-8-sig'),'oga_bogota_isotopos.csv','text/csv',key='oga_iso_csv')
