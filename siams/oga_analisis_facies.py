"""A03: descripción de facies y señales isotópicas, sin inferir procesos causales."""
from .oga_ui import selector
import math
import pandas as pd
from .oga_fq_datos import parametros, REQUERIDOS
from . import hidrogeoquimica_nucleo as hq

REGLAS = ('0', 'LD/2', 'LD')
CATIONES = ('Ca', 'Mg', 'Na+K')
ANIONES = ('HCO3+CO3', 'Cl', 'SO4')


def porcentajes(grupos):
    total = sum(grupos.values())
    if total <= 0 or any(not math.isfinite(x) or x < 0 for x in grupos.values()):
        raise ValueError('Composición inválida')
    return {k: 100*v/total for k, v in grupos.items()}


def dominante(p):
    return next((k for k, v in p.items() if v > 50), 'Mixta')


def _composicion(p, regla):
    b = hq.balance(p, regla)
    m = b['meq']
    if b['cationes'] <= 0 or b['aniones'] <= 0 or not math.isfinite(b['error_pct']):
        raise ValueError('Balance no calculable')
    c = porcentajes({'Ca':m['Ca'], 'Mg':m['Mg'], 'Na+K':m['Na']+m['K']})
    a = porcentajes({'HCO3+CO3':m['HCO3']+m['CO3'], 'Cl':m['Cl'], 'SO4':m['SO4']})
    return dict(**c, **a, facies=f'{dominante(c)} / {dominante(a)}',
                error=b['error_pct'], minoritarios_pct=100*(m['NO3']+m['F'])/b['aniones'],
                alcalinoterreos_pct=c['Ca']+c['Mg'])


def facies_informes(d, tolerancia=10):
    """Una fila por informe. Sensibilidad de tres escenarios; no son intervalos de confianza."""
    if not 0 < tolerancia <= 100:
        raise ValueError('Tolerancia inválida')
    filas = []
    for ident, m in d.groupby('informe', sort=True):
        r = dict(informe=str(ident), punto=m.punto.iloc[0], fecha=m.fecha.iloc[0], tipo=m.tipo_revision.iloc[0], estado='Composición incompleta o inválida')
        filas.append(r)
        try:
            p = parametros(m)
            if not REQUERIDOS.issubset(p):
                continue
            v = [_composicion(p, regla) for regla in REGLAS]
        except (ValueError, TypeError, KeyError, OverflowError, ZeroDivisionError):
            continue
        central = v[1]
        r.update(central)
        r.update(error_abs_max=max(abs(x['error']) for x in v), error_abs_min=min(abs(x['error']) for x in v),
                 facies_0=v[0]['facies'], facies_LD=v[2]['facies'], censurados=sum(s=='<' for s,_ in p.values()))
        if r['tipo']=='Por conciliar':
            r['estado']='Identidad por conciliar'
        elif r['error_abs_min']>tolerancia:
            r['estado']='Fuera del balance en tres escenarios'
        elif r['error_abs_max']>tolerancia or len({x['facies'] for x in v})!=1:
            r['estado']='Sensible al tratamiento de LD'
        else:
            r['estado']='Estable en tres escenarios'
    return pd.DataFrame(filas, columns=['informe','punto','fecha','tipo','estado',*CATIONES,*ANIONES,'facies','error','minoritarios_pct','alcalinoterreos_pct','error_abs_max','error_abs_min','facies_0','facies_LD','censurados'])


def conductividad(d):
    """Solo CE cuantificada con unidad explícita a 25 °C, sin exigir balance iónico."""
    q=d[(d.parametro=='Conductividad Específica') & (d.unidad=='µS/cm 25oC')].copy()
    q['ce']=pd.to_numeric(q.resultado.str.strip().str.replace(',','.',regex=False),errors='coerce')
    return q[q.ce.map(math.isfinite) & (q.ce>0) & q.tipo_revision.ne('Por conciliar')][['informe','punto','fecha','tipo_revision','ce']]


def isotopos_por_punto(d):
    """Resumen de pares de puntos PA; etiquetas no equivalen a acuíferos homologados."""
    p=d[d.par & d.punto.str.fullmatch(r'PA\d+',na=False)].copy()
    return p.groupby('punto').agg(n=('muestra','size'), d18O_med=('d18O','median'), d18O_min=('d18O','min'), d18O_max=('d18O','max'), d2H_med=('d2H','median'), exceso_d_med=('exceso_d','median')).reset_index()


def diferencias_misma_fecha(d, a, b):
    """Comparaciones sin interpolar ni resolver duplicados automáticamente."""
    q=d[d.par & d.punto.isin([a,b])].copy()
    q=q[~q.duplicated(['punto','fecha'],keep=False)]
    x=q[q.punto.eq(a)].merge(q[q.punto.eq(b)],on='fecha',suffixes=('_a','_b'),validate='one_to_one')
    return pd.DataFrame({'fecha':x.fecha,'d18O_a':x.d18O_a,'d18O_b':x.d18O_b,'delta_d18O':x.d18O_a-x.d18O_b,'d2H_a':x.d2H_a,'d2H_b':x.d2H_b,'delta_d2H':x.d2H_a-x.d2H_b})


def mostrar_facies(st, d, figura):
    import plotly.express as px
    with st.expander('Interpretación hidroquímica', expanded=True):
        st.caption('Evaluación por informe; no representa proporciones del acuífero. Fuente: OGA, Universidad Nacional de Colombia.')
        tol=st.selectbox('Tolerancia del balance parcial (%)',[5,10,15,20],index=1,key='a03_tol')
        f=facies_informes(d,tol)
        ce=conductividad(d)
        est=f[f.estado.eq('Estable en tres escenarios')]
        sub=est[est.tipo.eq('SUBTERRÁNEA')]
        a,b,c=st.columns(3)
        a.metric('Informes',len(f));b.metric('Facies estables',len(est));c.metric('Subterráneas estables',len(sub))
        st.dataframe(f.estado.value_counts().rename_axis('Estado').reset_index(name='Informes'),hide_index=True,width='stretch')
        vista=selector(st, 'Resultado',['Conductividad','Composición catiónica','Composición aniónica','Diagnóstico por informe'], key='oga_facies_vista', nivel="filtro")
        if vista=='Conductividad' and not ce.empty:
            resumen=ce.groupby(['tipo_revision','punto']).ce.agg(n='size',mediana='median',minimo='min',maximo='max').reset_index()
            figura(st,px.scatter(ce,x='fecha',y='ce',color='punto',symbol='tipo_revision',hover_data=['informe'],labels={'ce':'CE (µS/cm a 25 °C)','fecha':'Fecha'}),'a03_ce')
            with st.expander('Resumen por punto'):
                st.dataframe(resumen,hide_index=True,width='stretch')
            st.caption('CE cuantificada: se analiza independientemente del balance. Comparar fechas y número de muestras; una CE mayor no determina edad ni contaminación.')
        if not sub.empty:
            n=int(sub.facies.str.endswith('/ HCO3+CO3').sum())
            st.markdown(f'**Resultado de la selección:** {n} de {len(sub)} informes subterráneos estables presentan predominio de bicarbonato + carbonato. Es compatible con interacción agua–roca; no identifica el mineral ni demuestra el origen.')
            if vista=='Composición catiónica':
                figura(st,px.bar(sub.sort_values('fecha'),x='informe',y=list(CATIONES),hover_data=['punto','fecha'],labels={'value':'Equivalentes (%)','informe':'Informe','variable':'Grupo catiónico'}),'a03_cat')
            elif vista=='Composición aniónica':
                figura(st,px.bar(sub.sort_values('fecha'),x='informe',y=list(ANIONES),hover_data=['punto','fecha'],labels={'value':'Equivalentes (%)','informe':'Informe','variable':'Grupo aniónico'}),'a03_an')
        if vista=='Diagnóstico por informe':
            st.dataframe(f,hide_index=True,width='stretch')
        st.download_button('Descargar diagnóstico de facies (CSV)',f.to_csv(index=False).encode('utf-8-sig'),'oga_a03_facies.csv','text/csv',key='a03_facies_csv')
        st.caption('Dominancia >50%; Cl excluye NO3 y F en la facies, aunque ambos entran al balance. Los tres escenarios 0, LD/2 y LD son pruebas discretas, no garantizan estabilidad para todas las combinaciones. Balance parcial sin amonio, nitrito u otros iones. No se infiere Na/K. Referencia: https://pubs.usgs.gov/wri/wri024045/htms/report2.htm')


def mostrar_interpretacion_isotopica(st, d, figura):
    import plotly.express as px
    with st.expander('Comparación isotópica',expanded=True):
        p=d[d.par].copy()
        if p.empty:
            st.caption('Sin pares isotópicos.');return
        p['grupo']=p.punto.where(p.punto.str.fullmatch(r'PA\d+',na=False).eq(False),'Puntos PA')
        fig=px.scatter(p,x='d18O',y='d2H',color='grupo',hover_data=['punto','fecha','muestra','exceso_d'],labels={'d18O':'δ¹⁸O (mUr)','d2H':'δ²H (mUr)'})
        # Referencia global opcional y condicional a la escala VSMOW.
        if st.checkbox('Mostrar línea meteórica global (referencia condicional VSMOW)',value=False,key='a03_gmwl'):
            x=[float(p.d18O.min())-.5,float(p.d18O.max())+.5]
            fig.add_scatter(x=x,y=[8*v+10 for v in x],name='GMWL · Craig',mode='lines',line=dict(dash='dash'))
        figura(st,fig,'a03_iso')
        r=isotopos_por_punto(d)
        st.dataframe(r,hide_index=True,width='stretch')
        pts=r.punto.tolist()
        if len(pts)>1:
            a,b=st.columns(2)
            pa=a.selectbox('Punto A',pts,key='a03_iso_a');pb=b.selectbox('Punto B',[x for x in pts if x!=pa],key='a03_iso_b')
            q=diferencias_misma_fecha(d,pa,pb)
            if not q.empty:
                st.dataframe(q,hide_index=True,width='stretch')
                st.caption(f'{len(q)} fechas comunes. Mediana A−B: δ¹⁸O {q.delta_d18O.median():.2f} mUr; δ²H {q.delta_d2H.median():.2f} mUr. No se conoce la incertidumbre analítica.')
            else: st.caption('No hay fechas comunes con un par único por punto.')
        st.caption('Pares PA agrupados por etiqueta, no por unidad acuífera. No se excluyen atípicos de los datos originales. No se ajusta línea local, edad, altitud ni porcentaje de mezcla; escala isotópica y representatividad de lluvia pendientes. Referencia: https://wwwrcamnl.wr.usgs.gov/isoig/period/h_iig.html')
