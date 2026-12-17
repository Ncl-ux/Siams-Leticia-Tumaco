"""A01: estadística de profundidades reportadas, no superficies de carga hidráulica."""
from calendar import isleap, monthrange
import numpy as np
import pandas as pd


def medianas_diarias(niv):
    """Una mediana por punto/día con observaciones que pasaron el filtro de fase 1."""
    datos = niv.loc[niv['graficable'] & niv['fecha'].notna() & np.isfinite(niv['profundidad_m']),
                    ['id', 'fecha', 'profundidad_m', 'metodo']].copy()
    datos['dia'] = datos['fecha'].dt.normalize()
    datos['sin_metodo'] = datos['metodo'].fillna('').str.strip().eq('').astype(int)
    return (datos.groupby(['id', 'dia'], as_index=False)
            .agg(profundidad_m=('profundidad_m', 'median'), registros=('profundidad_m', 'size'),
                 sin_metodo=('sin_metodo', 'sum')))


def resumen_anual(diarias):
    d = diarias.assign(anio=diarias['dia'].dt.year)
    r = d.groupby(['id', 'anio'], as_index=False).agg(
        dias=('dia', 'size'), registros=('registros', 'sum'),
        sin_metodo=('sin_metodo', 'sum'), mediana_m=('profundidad_m', 'median'),
        p10_m=('profundidad_m', lambda s: s.quantile(.10)),
        p90_m=('profundidad_m', lambda s: s.quantile(.90)))
    r['dias_calendario'] = r['anio'].map(lambda y: 366 if isleap(int(y)) else 365)
    r['cobertura_pct'] = 100 * r['dias'] / r['dias_calendario']
    r['amplitud_p90_p10_m'] = r['p90_m'] - r['p10_m']
    # Una distribución con menos de 10 días no se resume por percentiles.
    r.loc[r['dias'] < 10, ['p10_m', 'p90_m', 'amplitud_p90_p10_m']] = np.nan
    return r


def resumen_mensual(diarias):
    d = diarias.assign(anio=diarias['dia'].dt.year, mes=diarias['dia'].dt.month)
    r = d.groupby(['id', 'anio', 'mes'], as_index=False).agg(
        dias=('dia', 'size'), mediana_m=('profundidad_m', 'median'))
    r['dias_calendario'] = [monthrange(int(y), int(m))[1] for y, m in zip(r.anio, r.mes)]
    r['cobertura_pct'] = 100 * r['dias'] / r['dias_calendario']
    return r


def comparar_anios(diarias, ident, anterior, posterior, meses=(1, 12)):
    """Mismo mes/día, sin rellenar huecos; delta positivo = mayor profundidad."""
    if anterior >= posterior or not (1 <= meses[0] <= meses[1] <= 12):
        raise ValueError('Seleccionar años en orden e intervalo mensual válido.')
    d = diarias.loc[diarias['id'].eq(ident)].copy()
    d = d.loc[d['dia'].dt.month.between(*meses)]
    d['anio'] = d['dia'].dt.year
    d['mes_dia'] = d['dia'].dt.strftime('%m-%d')
    d = d.loc[d['anio'].isin([anterior, posterior])]
    r = d.pivot(index='mes_dia', columns='anio', values='profundidad_m').reindex(columns=[anterior, posterior]).dropna()
    r = r.rename(columns={anterior: 'anterior_m', posterior: 'posterior_m'}).reset_index()
    r['delta_m'] = r['posterior_m'] - r['anterior_m']
    return r


def similitud_puntos(diarias, ids, anio, umbral_m=.05):
    """Tamizaje por rango diario, no demuestra error, conexión ni simultaneidad."""
    ids = list(dict.fromkeys(ids))
    if len(ids) < 2 or not np.isfinite(umbral_m) or umbral_m < 0:
        raise ValueError('Se requieren dos puntos y un umbral no negativo.')
    d = diarias.loc[diarias['id'].isin(ids) & diarias['dia'].dt.year.eq(anio)]
    r = d.pivot(index='dia', columns='id', values='profundidad_m').reindex(columns=ids).dropna()
    r['rango_m'] = r[ids].max(axis=1) - r[ids].min(axis=1)
    r['similares'] = r['rango_m'].le(umbral_m)
    return r.reset_index()


def mostrar_analisis_piezometrico(inv, niv, ident, vista="Fluctuaciones"):
    import streamlit as st
    import plotly.express as px
    from .oga_bogota import FUENTE_OGA

    st.markdown('#### '+vista)
    st.caption('Profundidades reportadas, no alturas hidráulicas homologadas. Una mayor profundidad implica un nivel más bajo solo si la referencia se mantiene.')
    d = medianas_diarias(niv)
    punto = d.loc[d['id'].eq(ident)]
    if vista == 'Fluctuaciones' and not punto.empty:
        anual = resumen_anual(punto)
        mensual = resumen_mensual(punto)
        a, b = st.columns(2)
        a.metric('Días con observaciones', len(punto))
        b.metric('Registros sin método informado', f"{100*punto.sin_metodo.sum()/punto.registros.sum():.1f}%")
        st.caption('Una mediana por día evita que los registros de mayor frecuencia dominen la comparación. Un día observado no equivale a 24 horas completas.')
        with st.expander('Cobertura anual y percentiles'):
            st.dataframe(anual.drop(columns='id').round(3), hide_index=True)
        anos = sorted(anual.anio.tolist())
        elegidos = st.multiselect('Años de análisis mensual', anos, default=anos[-3:], key='oga_a01_meses')
        sel = mensual.loc[mensual.anio.isin(elegidos)].copy()
        if not sel.empty:
            sel['anio'] = sel['anio'].astype(str)
            fig = px.scatter(sel, x='mes', y='mediana_m', color='anio', hover_data=['dias','dias_calendario','cobertura_pct'],
                             labels={'mes':'Mes', 'mediana_m':'Mediana de profundidad (m)', 'anio':'Año', 'dias':'Días observados'})
            fig.update_xaxes(dtick=1, range=[.5, 12.5]); fig.update_yaxes(autorange='reversed')
            st.plotly_chart(fig, width='stretch', key='oga_a01_fig_mes')
            st.caption(FUENTE_OGA)
        if len(anos) >= 2:
            st.markdown('**Comparación interanual de fechas equivalentes**')
            ca, cb = st.columns(2)
            y0 = ca.selectbox('Año de referencia', anos[:-1], index=len(anos)-2, key='oga_a01_anio0')
            posibles = [y for y in anos if y > y0]
            y1 = cb.selectbox('Año de comparación', posibles, index=len(posibles)-1, key='oga_a01_anio1')
            meses = st.slider('Intervalo de meses', 1, 12, (1, 12), key='oga_a01_intervalo')
            pares = comparar_anios(punto, ident, y0, y1, meses)
            if not pares.empty:
                a, b = st.columns(2)
                a.metric('Días comparables', len(pares))
                b.metric('Mediana del cambio de profundidad', f"{pares.delta_m.median():+.3f} m")
                st.caption('Diferencias posterior − anterior sobre los mismos meses y días, sin imputación. No es una tasa de tendencia ni una estimación de recarga. Con pocos días, el resultado es únicamente descriptivo.')
                fig = px.scatter(pares, x='mes_dia', y='delta_m', labels={'mes_dia':'Mes-día','delta_m':'Cambio de profundidad (m)'})
                fig.add_hline(y=0, line_dash='dash')
                st.plotly_chart(fig, width='stretch', key='oga_a01_fig_delta')
                st.caption(FUENTE_OGA)
            else:
                st.info('No hay días equivalentes con datos para ambos años.')
    if vista == 'Coherencia entre puntos':
        st.markdown('**Coherencia entre series de diferentes puntos**')
        ids = sorted(d.id.unique().tolist())
        if len(ids) >= 2:
            sugeridos = [x for x in ('PA01','PA02','PA07','PA08') if x in ids]
            ids_sel = st.multiselect('Puntos para el tamizaje', ids, default=sugeridos if len(sugeridos)>=2 else ids[:2], key='oga_a01_sim_ids')
            anos = sorted(d.dia.dt.year.unique().tolist())
            anio = st.selectbox('Año de coincidencias', anos, index=anos.index(2023) if 2023 in anos else len(anos)-1, key='oga_a01_sim_anio')
            umbral = st.number_input('Umbral exploratorio de similitud (m)', min_value=0.0, value=.05, step=.01, format='%.2f', key='oga_a01_sim_umbral')
            if len(ids_sel)>=2:
                sim = similitud_puntos(d, ids_sel, anio, umbral)
                a,b = st.columns(2); a.metric('Días comunes', len(sim)); b.metric('Días con rango dentro del umbral', int(sim.similares.sum()))
                if not sim.empty:
                    st.dataframe(sim.round(5), hide_index=True)
                    st.caption(FUENTE_OGA)
                st.caption('Similitud de profundidades no equivale a igualdad de cargas. Las medianas de un mismo día no necesariamente son simultáneas. Contrastar origen, identificación e instrumentos antes de atribuir el patrón a un proceso físico.')
    with st.expander('Método y alcance de la interpretación'):
        st.markdown('Se conserva NIVELES como fuente única de esta fase. No se unen las hojas mensuales ni Anual2026. El filtro previo excluye claves repetidas, secos/no monitoreados y valores inválidos; la falta de método, cota o referencia vertical queda como limitación. Se mantiene la profundidad original, sin transformar a carga hidráulica. No se interpolan faltantes ni se calcula recarga, gradiente o dirección de flujo.')
        st.caption('Para estimar gradientes se requiere una referencia vertical común, coordenadas verificadas, intervalos captados comparables y niveles estáticos suficientemente simultáneos. Referencias: USGS Circular 1217 (Box A y Essential Components).')
        st.markdown('[USGS: carga hidráulica](https://pubs.usgs.gov/circ/circ1217/html/boxa.html) · [USGS: monitoreo](https://pubs.usgs.gov/circ/circ1217/html/essential.html)')
