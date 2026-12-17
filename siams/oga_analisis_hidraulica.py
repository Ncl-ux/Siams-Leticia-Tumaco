"""A04: contraste de pérdidas de pozo y recuperación semilogarítmica.
No sustituye la interpretación OGA; no estima parámetros de diseño.
"""
from .oga_ui import selector
import numpy as np
import pandas as pd

# Informe InterpretacionPruebasBombeoUNAL.pdf, pp. 20, 22, 27-28.
Q_ESCALONES = (41.04, 124.32, 189.12)  # m³/d
S_ESCALONES = (3.42, 12.90, 24.62)  # m, proyectados a 100 min por OGA
Q_L_S = 2.127  # promedio reportado, no caudal perfectamente constante
DURACION_H = 49.0  # duración nominal reportada
CESE = '2023-11-29 13:41:00'  # inferido del descenso de profundidad entre 13:40 y 13:42
VENTANAS = ((6, 24), (24, 72), (48, 120), (72, 168), (96, 168))


def _recta(x, y):
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    if len(x) != len(y) or len(x) < 3 or not np.isfinite(x).all() or not np.isfinite(y).all() or np.ptp(x) <= 0 or np.ptp(y) <= 0:
        raise ValueError('Datos insuficientes o sin variación para ajuste lineal.')
    m, b = np.polyfit(x, y, 1)
    pred = m*x+b
    return float(m), float(b), float(1-np.sum((y-pred)**2)/np.sum((y-y.mean())**2)), float(np.sqrt(np.mean((y-pred)**2)))


def eficiencia(q, b, c):
    q = np.asarray(q, dtype=float)
    if not np.isfinite(q).all() or np.any(q <= 0) or not np.isfinite([b,c]).all() or b <= 0 or c < 0:
        raise ValueError('Caudal y coeficientes fuera de dominio.')
    return 100*b/(b+c*q)


def ajustar_escalones(q=Q_ESCALONES, s=S_ESCALONES):
    q, s = np.asarray(q, dtype=float), np.asarray(s, dtype=float)
    if q.shape != s.shape or not np.isfinite(q).all() or not np.isfinite(s).all() or np.any(q <= 0) or np.any(s <= 0):
        raise ValueError('Caudales y abatimientos deben ser positivos y finitos.')
    c, b, r2, rmse = _recta(q, s/q)
    tabla = pd.DataFrame({'Q_m3_d':q,'Q_L_s':q/86.4,'s_OGA_m':s,'s_Q_d_m2':s/q,
        's_ajuste_m':b*q+c*q*q,'eficiencia_ajuste_pct':eficiencia(q,b,c),
        'eficiencia_texto_OGA_pct':eficiencia(q,.0385,.000452),
        'eficiencia_ecuacion_OGA_pct':eficiencia(q,.0678,.000313)})
    return {'B':b,'C':c,'R2':r2,'RMSE_s_Q':rmse}, tabla


def serie_recuperacion(d, cese=CESE, duracion_h=DURACION_H):
    """Profundidad original corregida del archivo, no la curva de tendencia OGA.
    El intercepto libre absorbe una referencia constante, no una tendencia temporal.
    """
    from .oga_hidraulica import serie_graficable
    if not np.isfinite(duracion_h) or duracion_h <= 0:
        raise ValueError('Duración debe ser positiva.')
    q = serie_graficable(d,'profundidad_m_original').copy()
    q['horas'] = (q.fecha-pd.Timestamp(cese)).dt.total_seconds()/3600
    q = q[q.horas.gt(0)].copy()
    q['log_t_tprima'] = np.log10(1+duracion_h/q.horas)
    return q


def ajustar_recuperacion(d, inicio_h, fin_h, q_l_s=Q_L_S):
    if not np.isfinite([inicio_h,fin_h,q_l_s]).all() or not 0 < inicio_h < fin_h or q_l_s <= 0:
        raise ValueError('Ventana o caudal inválido.')
    q = d.loc[d.horas.between(inicio_h,fin_h)].copy()
    m,b,r2,rmse = _recta(q.log_t_tprima,q.medicion)
    if m <= 0:
        raise ValueError('Pendiente no positiva; no se calcula T.')
    q['ajuste_m'] = m*q.log_t_tprima+b
    T = np.log(10)*q_l_s*86.4/(4*np.pi*m)
    return {'inicio_h':inicio_h,'fin_h':fin_h,'n':len(q),'pendiente_m':m,'intercepto_m':b,
            'T_m2_d':float(T),'R2':r2,'RMSE_m':rmse}, q


def sensibilidad(d, q_l_s=Q_L_S):
    filas=[]
    for a,b in VENTANAS:
        try:
            r,_=ajustar_recuperacion(d,a,b,q_l_s)
        except ValueError as exc:
            r={'inicio_h':a,'fin_h':b,'estado':str(exc)}
        else:
            r['estado']='Exploratorio'
        filas.append(r)
    return pd.DataFrame(filas)


def mostrar_a04(st, tablas):
    import plotly.express as px
    import plotly.graph_objects as go
    from .oga_hidraulica import _figura
    from .oga_bogota import FUENTE_OGA
    st.markdown('### Caracterización hidráulica')
    st.caption('Contraste independiente de los resultados reportados, sin modificar las bases originales.')
    vista=selector(st, "Tipo de análisis",['Pérdidas del pozo', 'Recuperación y transmisividad'], key='oga_hid_analisis_vista', nivel="filtro")
    if vista=='Pérdidas del pozo':
        p, d = ajustar_escalones()
        c1,c2,c3=st.columns(3)
        c1.metric('B (d/m²)',f"{p['B']:.5f}")
        c2.metric('C (d²/m⁵)',f"{p['C']:.7f}")
        c3.metric('R² (s/Q)',f"{p['R2']:.3f}")
        q=np.linspace(min(Q_ESCALONES),max(Q_ESCALONES),100)
        fig=go.Figure()
        fig.add_scatter(x=d.Q_m3_d,y=d.s_Q_d_m2,mode='markers',name='Tabla 2 OGA')
        fig.add_scatter(x=q,y=p['B']+p['C']*q,name='Recta recalculada')
        fig.update_layout(xaxis_title='Q (m³/d)',yaxis_title='s/Q (d/m²)')
        _figura(st,fig,'oga_a04_escalones')
        e=d.melt(id_vars='Q_L_s',value_vars=['eficiencia_ajuste_pct','eficiencia_texto_OGA_pct','eficiencia_ecuacion_OGA_pct'],var_name='Escenario',value_name='Eficiencia (%)')
        e['Escenario']=e.Escenario.map({'eficiencia_ajuste_pct':'Recalculada','eficiencia_texto_OGA_pct':'Texto OGA','eficiencia_ecuacion_OGA_pct':'Ecuación OGA'})
        _figura(st,px.line(e,x='Q_L_s',y='Eficiencia (%)',color='Escenario',markers=True,labels={'Q_L_s':'Q (L/s)'}),'oga_a04_eficiencia')
        st.dataframe(d.round(5),width='stretch',hide_index=True)
        st.write('La eficiencia disminuye al aumentar el caudal. Los coeficientes impresos en el texto y en la ecuación OGA no coinciden; el ajuste usa exclusivamente los tres pares de la tabla 2. No es una recomendación de caudal de explotación.')
    elif vista=='Recuperación y transmisividad':
        st.caption('PZ-13-0018 · recuperación posterior al bombeo del 27–29 de noviembre de 2023.')
        st.caption('Caudal promedio OGA: 2,127 L/s; duración nominal: 49 h. Cese inferido: 29/11/2023 13:41 (hora local).')
        r=serie_recuperacion(tablas['observacion'])
        sen=sensibilidad(r)
        st.dataframe(sen.round(5),width='stretch',hide_index=True)
        opciones=list(VENTANAS)
        v=st.selectbox('Ventana desde el cese (horas)',opciones,index=3,format_func=lambda x:f'{x[0]}–{x[1]} h',key='oga_a04_ventana')
        try:
            p,q=ajustar_recuperacion(r,*v)
        except ValueError as exc:
            st.info(str(exc))
        else:
            c1,c2,c3=st.columns(3)
            c1.metric('T exploratoria (m²/d)',f"{p['T_m2_d']:.2f}")
            c2.metric('T Theis OGA (m²/d)','7,10')
            c3.metric('R²',f"{p['R2']:.4f}")
            fig=go.Figure()
            fig.add_scatter(x=q.log_t_tprima,y=q.medicion,mode='markers',marker=dict(size=4),name='Profundidad observada')
            z=q.sort_values('log_t_tprima')
            fig.add_scatter(x=z.log_t_tprima,y=z.ajuste_m,mode='lines',name='Ajuste')
            fig.update_layout(xaxis_title="log₁₀(t/t′)",yaxis_title='Profundidad reportada (m)')
            fig.update_yaxes(autorange='reversed')
            _figura(st,fig,'oga_a04_recuperacion')
        st.write('La variación de T entre ventanas indica que la recuperación no sigue una única recta. Un R² alto no valida los supuestos físicos. No se ha reproducido la corrección por tendencia natural aplicada en el informe, ni se ha verificado el criterio de tiempo tardío para un acuífero confinado.')
        with st.expander('Metodología, supuestos y descarga'):
            st.markdown('Se ajusta profundidad contra log₁₀(1 + duración/t′), con intercepto libre. T = ln(10) Q / (4πm). Q se convierte a m³/d. No se estima S ni K. No se extrapola al caudal sostenible. Referencia: USGS OFR 02-197, método de recuperación.')
            st.download_button('Descargar sensibilidad (CSV)',sen.assign(fuente=FUENTE_OGA).to_csv(index=False).encode('utf-8-sig'),'oga_a04_sensibilidad.csv','text/csv',key='oga_a04_csv')
    st.caption(FUENTE_OGA)
