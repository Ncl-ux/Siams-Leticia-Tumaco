"""A05: diagnóstico de SEV y modelo eléctrico 1D exploratorio de dos capas.
No convierte resistividad en litología ni AB/2 en profundidad.
"""
from .oga_ui import selector
import numpy as np
import pandas as pd

N_IMAGENES = 160
H_GRID = np.geomspace(.1, 150., 100)
K_GRID = np.linspace(-.9, .9, 121)
# Criterios descriptivos de revisión, no normas de aceptación instrumental.
UMBRAL_SALTO = 1.25
UMBRAL_ERROR = 15.
TOL_LOG = .03


def _geometria(ab2, mn):
    a, b = np.asarray(ab2, float), np.asarray(mn, float)/2
    if a.ndim != 1 or a.shape != b.shape or not np.isfinite(a).all() or not np.isfinite(b).all() or np.any(b <= 0) or np.any(a <= b):
        raise ValueError('Se requiere geometría simétrica válida: AB/2 > MN/2 > 0.')
    return a-b, a+b


def _kernel(ab2, mn, h):
    """Diferencia de potencial normalizada, serie de imágenes para MN finito."""
    r, s = _geometria(ab2,mn)
    h = np.atleast_1d(np.asarray(h,float))
    if not np.isfinite(h).all() or np.any(h <= 0):
        raise ValueError('Espesor positivo requerido.')
    z = 2*h[:,None,None]*np.arange(1,N_IMAGENES+1)[None,None,:]
    u = np.hypot(r[None,:,None],z)
    v = np.hypot(s[None,:,None],z)
    # (1/u-1/v)/(1/r-1/s), racionalizado para evitar cancelación.
    return (r*s*(r+s))[None,:,None]/(u*v*(u+v))


def respuesta(ab2,mn,rho1,rho2,h):
    if not np.isfinite([rho1,rho2,h]).all() or min(rho1,rho2,h)<=0:
        raise ValueError('Parámetros positivos y finitos requeridos.')
    k=(rho2-rho1)/(rho2+rho1)
    if abs(k)>.900000000001:
        raise ValueError('Contraste fuera del dominio de la serie implementada.')
    return rho1*(1+2*(_kernel(ab2,mn,[h])[0] @ (k**np.arange(1,N_IMAGENES+1))))


def observaciones(d):
    from .oga_geofisica import curva_graficable
    q=curva_graficable(d).copy()
    return q.loc[q.ab2_m_num.gt(q.mn_m_num/2)].copy()


def solapes(q):
    filas=[]
    for a,g in q.groupby('ab2_m_num'):
        if g.mn_m_num.nunique()<2:
            continue
        lo,hi=g.resistividad_original_num.min(),g.resistividad_original_num.max()
        filas.append({'AB2_m':a,'MN_m':', '.join(map(str,sorted(g.mn_m_num.unique()))),
                      'rho_min':lo,'rho_max':hi,'razon':hi/lo})
    return pd.DataFrame(filas,columns=['AB2_m','MN_m','rho_min','rho_max','razon'])


def ajustar(d):
    q=observaciones(d)
    if len(q)<6 or q.ab2_m_num.nunique()<5:
        raise ValueError('Registros insuficientes para comparar modelos.')
    a,b,r=[q[c].to_numpy(float) for c in ['ab2_m_num','mn_m_num','resistividad_original_num']]
    y=np.log(r)
    homog=float(np.sqrt(np.mean((y-y.mean())**2)))
    # Igual peso por observación. Mantener MN repetidos y no corregir saltos a priori.
    w=K_GRID[:,None]**np.arange(1,N_IMAGENES+1)[None,:]
    g=1+2*np.einsum('hon,kn->hko',_kernel(a,b,H_GRID),w,optimize=True)
    if np.any(g<=0): raise ValueError('Respuesta no positiva.')
    res=y[None,None,:]-np.log(g)
    escala=res.mean(axis=2)
    errores=np.sqrt(np.mean((res-escala[:,:,None])**2,axis=2))
    ih,ik=np.unravel_index(np.argmin(errores),errores.shape)
    error=float(errores[ih,ik]);h=float(H_GRID[ih]);k=float(K_GRID[ik]);rho1=float(np.exp(escala[ih,ik]));rho2=rho1*(1+k)/(1-k)
    candidatos=errores<=error+TOL_LOG
    hs,ks=np.where(candidatos)
    saltos=solapes(q);salto=float(saltos.razon.max()) if len(saltos) else np.nan
    err_pct=float(100*np.expm1(error)); mejora=100*(1-error/homog) if homog>1e-12 else 0.
    limite=ih in (0,len(H_GRID)-1) or ik in (0,len(K_GRID)-1)
    sensibilidad_limite=bool(np.any(hs==0) or np.any(hs==len(H_GRID)-1) or np.any(ks==0) or np.any(ks==len(K_GRID)-1))
    estado='Exploratorio; revisar' if (err_pct>UMBRAL_ERROR or (np.isfinite(salto) and salto>UMBRAL_SALTO) or mejora<20 or sensibilidad_limite) else 'Candidato eléctrico simple'
    p={'n':len(q),'AB2_max_m':float(a.max()),'rho1_ohm_m':rho1,'rho2_ohm_m':rho2,'h_m':h,
       'error_log':error,'error_factor_pct':err_pct,'homogeneo_factor_pct':float(100*np.expm1(homog)),
       'mejora_log_pct':float(mejora),'h_min_m':float(H_GRID[hs.min()]),'h_max_m':float(H_GRID[hs.max()]),
       'salto_max':salto,'n_solapes':len(saltos),'optimo_limite':limite,'sensibilidad_limite':sensibilidad_limite,'estado':estado}
    q['rho_modelo']=respuesta(a,b,rho1,rho2,h)
    q['rho_homogenea']=float(np.exp(y.mean()))
    q['residuo_pct']=100*(q.rho_modelo/r-1)
    return p,q,saltos


def resumen(curvas):
    filas=[]
    for sev,d in curvas.groupby('sev'):
        try:
            p,_,_=ajustar(d)
        except ValueError as e:
            p={'estado':str(e)}
        filas.append({'sev':sev,**p})
    return pd.DataFrame(filas)

# Transcripción de suelos1.pdf, pp. 10–12; rangos originales, no secciones interpoladas.
ESTRATOS_LEH = [
 ('0,0–0,1/0,7','Capa vegetal y rellenos de limos/arcillas','Variable'),
 ('0,1/0,7–2,0/2,3','Arcilla limosa café y gris (CH)','Media a firme'),
 ('2,3–3,45','Arena fina arcillosa, únicamente S1','Densidad media'),
 ('2,0/2,3–4,3/5,4','Arcilla limosa gris y café','Media a firme'),
 ('4,3/5,4–6,1/8,4','Arcilla algo limosa','Media'),
 ('6,1/8,4–15,0','Arcilla limosa café clara','Blanda'),
]


def mostrar_a05(st,curvas):
    import plotly.graph_objects as go
    from .oga_bogota import FUENTE_OGA
    from .oga_geofisica import _figura
    st.markdown('### Interpretación geofísica y estratigráfica')
    st.caption('Comparación de modelos eléctricos 1D; geometría Schlumberger simétrica supuesta, MN finito. No se asigna litología por resistividad.')
    vista=selector(st, "Tipo de análisis",['Ajuste eléctrico y calidad', 'Evidencia estratigráfica local'], key='oga_geo_analisis_vista', nivel="filtro")
    if vista=='Ajuste eléctrico y calidad':
        ids=sorted(curvas.sev.unique())
        if not ids: return
        sev=st.selectbox('SEV para interpretación',ids,key='oga_a05_sev')
        try: p,q,s=ajustar(curvas.loc[curvas.sev.eq(sev)])
        except ValueError as e: st.info(str(e));return
        a,b,c=st.columns(3)
        a.metric('Error multiplicativo',f"{p['error_factor_pct']:.1f} %")
        b.metric('Error medio homogéneo',f"{p['homogeneo_factor_pct']:.1f} %")
        c.metric('Razón máxima en solapes',f"{p['salto_max']:.2f}" if np.isfinite(p['salto_max']) else 'Sin solape')
        st.caption(p['estado'])
        fig=go.Figure()
        for mn,g in q.groupby('mn_m_num'):
            fig.add_scatter(x=g.ab2_m_num.tolist(),y=g.resistividad_original_num.tolist(),mode='markers',name=f'Observado MN={mn:g} m')
            fig.add_scatter(x=g.ab2_m_num.tolist(),y=g.rho_modelo.tolist(),mode='lines',name=f'Modelo MN={mn:g} m')
        fig.update_layout(xaxis=dict(type='log',title='AB/2 (m)'),yaxis=dict(type='log',title='Resistividad aparente (Ω·m)'))
        _figura(st,fig,'oga_a05_ajuste')
        st.dataframe(pd.DataFrame([p]),hide_index=True,width='stretch')
        st.caption('h es el espesor del modelo equivalente; el rango h_min–h_max es sensibilidad de la malla, no intervalo de confianza. No equivale a profundidad comprobada de acuífero.')
        fig2=go.Figure(go.Scatter(x=[p['rho1_ohm_m'],p['rho1_ohm_m'],p['rho2_ohm_m'],p['rho2_ohm_m']],y=[0,p['h_m'],p['h_m'],2*p['h_m']],mode='lines',name='Modelo equivalente'))
        fig2.update_layout(xaxis=dict(type='log',title='Resistividad de capa (Ω·m)'),yaxis=dict(autorange='reversed',title='Profundidad del modelo (m)'),title='Dos capas: segunda capa semiinfinita (truncada para visualizar)')
        _figura(st,fig2,'oga_a05_perfil')
        st.dataframe(s,hide_index=True,width='stretch')
        if st.checkbox('Comparar los 19 SEV',key='oga_a05_todos'):
            r=resumen(curvas)
            st.dataframe(r,hide_index=True,width='stretch')
            st.download_button('Descargar comparación (CSV)',r.assign(fuente=FUENTE_OGA).to_csv(index=False).encode('utf-8-sig'),'oga_a05_sev.csv','text/csv',key='oga_a05_csv')
        with st.expander('Metodología y sensibilidad'):
            st.markdown('Malla de h=0,1–150 m y coeficiente de reflexión k=−0,9 a 0,9. Se minimiza RMSE de ln(ρ calculada/ρ observada); error multiplicativo = 100·(exp(RMSE)−1). Se mantienen todos los MN positivos. Criterios exploratorios: error ≤15 %, solape ≤1,25, mejora ≥20 % respecto al homogéneo y rango de sensibilidad sin tocar los límites de la malla. No son criterios normativos ni prueban unicidad. Rango de sensibilidad: RMSE mínimo +0,03. [Método y limitaciones (EPA)](https://www.epa.gov/environmental-geophysics/electrical-resistivity).')
    elif vista=='Evidencia estratigráfica local':
        st.caption('Informe geotécnico AOM-12-07, edificio anexo LEH, suelos1.pdf, pp. 10–12. ' + FUENTE_OGA)
        st.dataframe(pd.DataFrame(ESTRATOS_LEH,columns=['Profundidad (m), original','Material','Consistencia/densidad']),hide_index=True,width='stretch')
        st.markdown('**S1:** agua libre a 2,7 m. **S2:** agua a 0,9 m, interpretada en el informe como colgada sobre arcillas menos permeables. **S3:** no se detectó nivel freático. El informe reporta variación posible de ±1 m por lluvias. Son observaciones locales durante perforación, no cargas hidráulicas comparables.')
        st.markdown('**Hipótesis para A07:** sedimentos finos podrían limitar la infiltración vertical y favorecer niveles colgados localmente; lentes de arena arcillosa podrían transmitir agua. No se ha medido K vertical ni continuidad lateral. No hay correlación estratigráfica comprobada entre el LEH y los SEV.')
        st.markdown('**Diseños OGA, 2025 (lectura gráfica aproximada):** PA05, profundidad perforada 4,5 m, filtro aproximadamente 3–4,4 m en arcilla arenosa; PA33, profundidad 4,5 m, tubería ranurada aproximadamente 2,5–4,5 m en arcillas y limos. Las composiciones de A03 pueden corresponder a medios de captación distintos; no se demuestra que sean acuíferos independientes.')
