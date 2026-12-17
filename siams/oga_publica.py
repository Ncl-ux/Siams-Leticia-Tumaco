"""Visor público: solo resultados derivados y escenarios; no acceso a privado/."""
import json
from pathlib import Path
from .oga_bogota import FUENTE_OGA, RAIZ
from .oga_ui import selector, subtitulo

RUTA = RAIZ/'data/processed/oga_publica_bogota/resumen.json'
VISTAS_PUBLICAS = {'Estaciones del campus', 'Consumo del campus', 'Geotecnia y geofísica del campus',
    'Laboratorio OGA', 'Campañas OGA', 'Ensayos OGA', 'Monitoreo del campus'}


def disponible():
    return RUTA.is_file()


def leer(ruta=None):
    d=json.loads(Path(ruta or RUTA).read_text(encoding='utf-8'))
    requeridas={'piezometria','clima','clima_lluvia','recarga','hidrogeoquimica','isotopia','hidraulica','geofisica','consumo','medidores'}
    if d.get('version')!=1 or d.get('fuente')!=FUENTE_OGA or not requeridas.issubset(d):
        raise ValueError('Producto estadístico OGA no válido.')
    return d


def mostrar(st, vista):
    import pandas as pd
    import plotly.express as px
    from .oga_analisis_consumo import potencial_captacion, CAMPUS
    if vista not in VISTAS_PUBLICAS: return False
    try: d=leer()
    except (OSError,ValueError,TypeError):
        st.info('Producto estadístico del campus no disponible en esta instalación.');return True
    def tabla(x):
        st.dataframe(x.round(4),hide_index=True,width='stretch')
    def fig(x,k):
        st.plotly_chart(x,width='stretch',key='oga_publica_'+k)
    def nota(t): st.caption(t)
    if vista=='Monitoreo del campus':
        p=d['piezometria'];a,b,c=st.columns(3);a.metric('Puntos inventariados',p['inventario']);b.metric('Puntos monitoreados',p['monitoreados']);c.metric('Observaciones evaluables',p['validos'])
        t=selector(st,'Consulta',['Serie mensual','Fluctuaciones','Respuesta a la lluvia','Coherencia'],key='pub_piezo')
        an=pd.DataFrame(p['anual']); me=pd.DataFrame(p['mensual']); ids=sorted(an.id.unique())
        ident=st.selectbox('Punto de monitoreo',ids,index=ids.index('PA08') if 'PA08' in ids else 0,key='pub_punto')
        if t=='Serie mensual':
            q=me[me.id.eq(ident)].copy();q['fecha']=pd.to_datetime(q.anio.astype(str)+'-'+q.mes.astype(str)+'-01');q=q.sort_values('fecha')
            f=px.scatter(q,x='fecha',y='mediana_m',hover_data=['dias','cobertura_pct'],labels={'mediana_m':'Profundidad mediana (m)','fecha':'Mes'});f.update_yaxes(autorange='reversed');fig(f,'piezo_mes')
            nota('Mediana mensual de medianas diarias; se omite el valor con menos de tres días. Sin homologación de cargas hidráulicas.')
        elif t=='Fluctuaciones':
            q=an[an.id.eq(ident)];tabla(q.drop(columns='id'));z=pd.DataFrame(p['cambios']);tabla(z[z.id.eq(ident)].drop(columns='id'))
            nota('P10 y P90 con al menos diez días. Comparación de fechas equivalentes entre años consecutivos, anual y marzo–junio.')
        elif t=='Coherencia':
            q=p['coherencia'];st.write(f"{q['anio']} · {', '.join(q['puntos'])}");st.metric('Días con rango ≤ 5 cm',f"{q['similares']}/{q['n']}");nota('Tamizaje de similitud, no prueba de conexión hidráulica ni confirmación de error.')
        else:
            q=pd.DataFrame(d['recarga']);q=q[q.id.eq(ident)] if not q.empty else q
            if q.empty: st.info('No hay 30 días comunes evaluables para este punto.')
            else:
                f=st.selectbox('Fuente de lluvia',sorted(q.fuente.unique()),key='pub_lluvia');q=q[q.fuente.eq(f)]
                v=st.selectbox('Ventana antecedente (días)',sorted(q.ventana.unique()),key='pub_vent');q=q[q.ventana.eq(v)]
                k=st.selectbox('Rezago máximo (días)',sorted(q.maxlag.unique()),key='pub_lag');q=q[q.maxlag.eq(k)]
                st.metric('Días comunes',int(q.n.iloc[0]));fig(px.line(q,x='rezago_d',y=['pearson','spearman'],markers=True,labels={'rezago_d':'Rezago (días)','value':'Correlación'}).update_yaxes(range=[-1,1]),'recarga');nota(f"Periodo {q.inicio.iloc[0]} a {q.fin.iloc[0]}. LIATER: indicador de lluvia registrada, no acumulados en mm. No demuestra causalidad ni cuantifica recarga.")
    elif vista=='Estaciones del campus':
        q=pd.DataFrame(d['clima']);est=st.selectbox('Estación',sorted(q.estacion.unique()),key='pub_est');q=q[q.estacion.eq(est)];var=st.selectbox('Variable',sorted(q.variable.unique()),key='pub_var');q=q[q.variable.eq(var)].sort_values('fecha')
        fig(px.scatter(q,x='fecha',y='valor',hover_data=['dias','dias_esperados'],labels={'valor':var,'fecha':'Mes'}),'clima');nota('Agregación mensual con controles de cobertura del módulo climático. No se publican registros instrumentales.')
        with st.expander('Lluvia registrada · LIATER'):
            r=pd.DataFrame(d['clima_lluvia']);fig(px.bar(r,x='fecha',y='dias_positivos',hover_data=['dias_validos'],labels={'dias_positivos':'Días con registro positivo','fecha':'Mes'}),'lluvia_mes');nota('Indicador positivo, no milímetros; 96 franjas de 15 minutos exigidas por día.')
    elif vista=='Laboratorio OGA':
        h=d['hidrogeoquimica'];v=selector(st,'Consulta',['Conductividad','Facies y balance','Composición iónica','Diagramas'],key='pub_fq')
        if v=='Conductividad':
            q=pd.DataFrame(h['conductividad']);fig(px.bar(q.dropna(subset=['mediana']),x='punto',y='mediana',color='tipo_revision',hover_data=['n'],labels={'mediana':'CE mediana (µS/cm a 25 °C)'}),'ce');tabla(pd.DataFrame(h['conductividad_tipo']));nota('No se divulgan valores individuales. Medianas por punto con al menos dos muestras; CE no determina edad ni contaminación.')
        elif v=='Facies y balance':
            tol=st.selectbox('Tolerancia del balance parcial (%)',[5,10,15,20],index=1,key='pub_tol');q=pd.DataFrame(h['facies']);q=q[q.tolerancia.eq(tol)];fig(px.bar(q,x='estado',y='n',color='tipo',labels={'n':'Informes','estado':'Control'}),'facies');r=pd.DataFrame(h['clasificacion']);tabla(r[r.tolerancia.eq(tol)]);nota('Sensibilidad a 0, LD/2 y LD; dominancia >50 %. Frecuencia de informes, no proporciones de acuífero.')
        elif v=='Diagramas':
            import plotly.graph_objects as go
            from .hidrogeoquimica_diagramas import coordenadas_piper, coordenadas_stiff
            regla=st.selectbox('Bajo límite de detección',['LD/2','0','LD'],key='pub_regla');tol=st.selectbox('Tolerancia (%)',[5,10,15,20],index=1,key='pub_diag_tol')
            tipo=selector(st,'Diagrama',['Piper','Stiff','Gibbs'],key='pub_diagrama',nivel='chips')
            q=pd.DataFrame(h['gibbs'] if tipo=='Gibbs' else h['diagramas'])
            q=q[q.regla.eq(regla)&q.tolerancia.eq(tol)] if not q.empty else q
            if q.empty: st.info('No hay grupos con al menos dos composiciones evaluables.')
            elif tipo=='Gibbs':
                f=go.Figure()
                for r in q.itertuples():
                    for k,et in [('cat','Catiónico'),('an','Aniónico')]: f.add_scatter(x=[getattr(r,k)],y=[r.sdt],mode='markers',name=f'{r.tipo} · {et} (n={r.n})')
                f.update_xaxes(title='Razón molar media',range=[0,1]);f.update_yaxes(title='SDT medio estimado (mg/L)',type='log');fig(f,'gibbs')
            elif tipo=='Stiff':
                r=q[q.tipo.eq(st.selectbox('Tipo de agua',q.tipo.tolist(),key='pub_stiff_tipo'))].iloc[0];x,y=coordenadas_stiff(*(r[k] for k in ('Ca','Mg','NaK','HCO3','Cl','SO4')));f=go.Figure(go.Scatter(x=x,y=y,fill='toself',mode='lines+markers'));f.add_vline(x=0,line_dash='dash');f.update_xaxes(title='Cationes ← meq/L → Aniones');f.update_yaxes(tickvals=[2,1,0],ticktext=['Na+K / Cl+NO3+F','Ca / HCO3+CO3','Mg / SO4']);fig(f,'stiff')
            else:
                from math import sqrt
                H=sqrt(3)/2;off=1.2;f=go.Figure()
                for poly in [[(0,0),(1,0),(.5,H),(0,0)],[(off,0),(off+1,0),(off+.5,H),(off,0)],[((1+off)/2,H*(off-1)),(off/2,H*off),((1+off)/2,H*(off+1)),(1+off/2,H*off),((1+off)/2,H*(off-1))]]:
                    f.add_scatter(x=[x for x,y in poly],y=[y for x,y in poly],mode='lines',line=dict(color='#888888'),showlegend=False,hoverinfo='skip')
                for r in q.itertuples():
                    pts=coordenadas_piper(r.Ca,r.Mg,r.NaK,r.HCO3,r.Cl,r.SO4);f.add_scatter(x=[x for x,y in pts],y=[y for x,y in pts],mode='markers',name=f'{r.tipo} (n={r.n})')
                for x,y,t in [(0,-.09,'Ca'),(1,-.09,'Na+K'),(.5,H+.05,'Mg'),(off,-.09,'HCO3+CO3'),(off+1,-.09,'Cl+NO3+F'),(off+.5,H+.05,'SO4')]: f.add_annotation(x=x,y=y,text=t,showarrow=False)
                f.update_xaxes(visible=False,range=[-.2,off+1.2],scaleanchor='y');f.update_yaxes(visible=False,range=[-.2,2*H+.35]);fig(f,'piper')
            nota('Diagramas de composición media por tipo de agua, con al menos dos informes y balance parcial dentro del umbral. No representan muestras originales ni proporciones del acuífero.')
        else:
            q=pd.DataFrame(h['composicion']);cat=['Ca','Mg','Na+K'];ani=['HCO3+CO3','Cl','SO4'];fig(px.bar(q,x='tipo',y=cat,barmode='stack',labels={'value':'Media de proporciones (%)'}),'cat');fig(px.bar(q,x='tipo',y=ani,barmode='stack',labels={'value':'Media de proporciones (%)'}),'ani');nota('Composiciones medias de informes estables, tolerancia 10 %. No son análisis químicos individuales ni diagramas de muestra.')
    elif vista=='Campañas OGA':
        q=d['isotopia'];st.metric('Pares isotópicos disponibles',q['pares']);r=pd.DataFrame(q['puntos']);v=selector(st,'Consulta',['Firmas isotópicas','Exceso de deuterio','Comparación'],key='pub_iso')
        if v=='Firmas isotópicas': fig(px.scatter(r,x='d18O_med',y='d2H_med',color='punto',hover_data=['n'],labels={'d18O_med':'Mediana δ¹⁸O (mUr)','d2H_med':'Mediana δ²H (mUr)'}),'iso')
        elif v=='Exceso de deuterio': fig(px.bar(r,x='punto',y='exceso_d_med',hover_data=['n'],labels={'exceso_d_med':'Mediana exceso d (mUr)'}),'exceso')
        else: st.write(q['comparacion'])
        nota('Medianas por punto con al menos dos pares; d = δ²H − 8δ¹⁸O. Sin línea meteórica local validada. No identifica por sí solo el origen del agua.')
    elif vista=='Ensayos OGA':
        h=d['hidraulica'];v=selector(st,'Consulta',['Pérdidas del pozo','Recuperación y transmisividad'],key='pub_hid')
        if v=='Pérdidas del pozo':
            p=h['ajuste'];a,b,c=st.columns(3);a.metric('B (d/m²)',f"{p['B']:.5f}");b.metric('C (d²/m⁵)',f"{p['C']:.7f}");c.metric('R²',f"{p['R2']:.3f}");q=pd.DataFrame(h['eficiencia']);fig(px.line(q,x='Q_L_s',y=['eficiencia_ajuste_pct','eficiencia_texto_OGA_pct','eficiencia_ecuacion_OGA_pct'],markers=True,labels={'Q_L_s':'Caudal (L/s)','value':'Eficiencia (%)'}),'efic');nota('s = BQ + CQ². Eficiencias de los tres juegos de coeficientes; no caudal sostenible.')
        else:
            q=pd.DataFrame(h['recuperacion']);q['intervalo']=q.inicio_h.astype(str)+'–'+q.fin_h.astype(str);fig(px.bar(q,x='intervalo',y='T_m2_d',hover_data=['R2','n'],labels={'T_m2_d':'Transmisividad (m²/d)','intervalo':'Horas tras cese inferido'}),'T');tabla(q);nota('Recuperación semilogarítmica de Theis; duración y caudal nominales. Sensibilidad a ventanas; no se replicó la corrección de tendencia natural.')
    elif vista=='Geotecnia y geofísica del campus':
        q=pd.DataFrame(d['geofisica']);st.metric('SEV evaluados',len(q));v=selector(st,'Consulta',['Ajuste eléctrico','Sensibilidad y calidad'],key='pub_geo')
        if v=='Ajuste eléctrico':
            fig(px.bar(q,x='sev',y=['rho1_ohm_m','rho2_ohm_m'],barmode='group',labels={'value':'Resistividad equivalente (Ω·m)'}),'rho');fig(px.bar(q,x='sev',y='h_m',color='estado',labels={'h_m':'Espesor equivalente (m)'}),'h')
        else: tabla(q)
        nota('Modelo exploratorio de dos capas eléctricas; no identifica acuíferos ni continuidad estratigráfica. Diseños, estudios y curvas de campo originales no se divulgan.')
        with st.expander('Interpretación estratigráfica local'):
            st.write('El sector LEH presenta evidencia de depósitos finos y una lente arenosa local. Puede favorecer agua retenida sobre materiales menos permeables; no extrapolar a todo el campus.')
    elif vista=='Consumo del campus':
        v=selector(st,'Consulta',['Facturación EAAB','Medidores internos','Aprovechamiento'],key='pub_cons');q=pd.DataFrame(d['consumo']);q=q[q.serie.eq(CAMPUS)]
        if v=='Facturación EAAB':
            m=st.radio('Periodo comparable',[12,9],format_func=lambda x:'Año completo' if x==12 else 'Enero–septiembre',horizontal=True,key='pub_periodo');r=q[q.mes_final.eq(m)];fig(px.bar(r,x='anio',y='volumen_completo_m3',labels={'volumen_completo_m3':'Volumen facturado (m³)','anio':'Año'}).update_xaxes(type='category'),'consumo');tabla(r.drop(columns=['serie','mes_final']));nota('Periodos nominales completos, no se prorratean bimestres ni se mezclan fuentes.')
        elif v=='Medidores internos':
            r=pd.DataFrame(d['medidores']);fig(px.bar(r,x='anio',y='registros',color='fuente',barmode='group'),'med');tabla(r);nota('Cobertura por fuente. No se divulgan lecturas por edificio ni medidor, ni se suman fuentes superpuestas.')
        else:
            r=q[q.mes_final.eq(12)&q.volumen_completo_m3.gt(0)];y=st.selectbox('Año de demanda',r.anio.tolist(),index=len(r)-1,key='pub_demanda');dem=float(r[r.anio.eq(y)].volumen_completo_m3.iloc[0]);p=st.number_input('Precipitación anual hipotética (mm)',min_value=0.,value=800.,key='pub_mm');a,b=st.columns(2);area=a.number_input('Cubiertas (m²)',min_value=0.,value=10000.,key='pub_area');coef=b.number_input('Coeficiente de captación',min_value=0.,max_value=1.,value=.8,key='pub_coef');res=potencial_captacion(p,area,coef,dem);st.metric('Volumen potencial (m³/año)',f"{res['captable_m3']:,.0f}");st.metric('Equivalencia de demanda',f"{res['equivalencia_pct']:.2f} %");nota('Escenario V=P·A·C/1000; no ahorro verificado ni recarga. Sin restricciones de almacenamiento.')
    with st.expander('Alcance de los productos públicos'):
        nota('Resultados derivados de los controles y métodos SIAMS. Se excluyen archivos originales, registros de laboratorio individuales, videos, diseños y documentos fuente. La reproducción de indicadores no equivale a validación científica independiente.')
    nota(FUENTE_OGA)
    return True
