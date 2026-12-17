"""Componentes visuales de la consulta local OGA; sin lógica de datos."""
from html import escape


# El alcance CSS es exclusivo de las cabeceras y los widgets con clave UX OGA.
ESTILOS = """
<style>
.siams-oga-head {
    border-left: 4px solid #218675;
    padding: .15rem 0 .2rem 1rem;
    margin: .2rem 0 .5rem;
}
.siams-oga-head .oga-eyebrow {
    font-size: .72rem; font-weight: 700; letter-spacing: .12em;
    text-transform: uppercase; color: var(--text-color); opacity: .72;
}
.siams-oga-head h2 {
    font-size: clamp(1.5rem, 2.8vw, 2rem); line-height: 1.15;
    margin: .35rem 0 .25rem; padding: 0; letter-spacing: -.025em;
    color: var(--text-color);
}
.siams-oga-head p {
    font-size: .91rem; margin: 0; color: var(--text-color); opacity: .82;
    line-height: 1.5;
}
.siams-oga-head.oga-propuesta { border-left-color: #bc9346; }
/* Los controles nativos toman el acento de .streamlit/config.toml.
   No depender de atributos internos del DOM para el color activo. */
@media (max-width: 640px) {
    .siams-oga-head {padding-left: .75rem;}
}
</style>
"""

DESCRIPCIONES = {
    'Clima': 'Observaciones meteorológicas y productos de precipitación.',
    'Niveles de agua subterránea': 'Series, fluctuaciones y respuesta del agua subterránea a la lluvia.',
    'Hidrogeoquímica': 'Composición del agua, diagramas e interpretación química.',
    'Isótopos': 'Firmas isotópicas y comparación entre muestras.',
    'Hidrogeología': 'Sondeos eléctricos, diseños de captación y estudios del subsuelo.',
    'Pruebas de bombeo': 'Comportamiento hidráulico de los pozos y parámetros de ensayo.',
    'Hidrología': 'Consumo de agua, aprovechamiento y contexto territorial.',
}

# Abreviaciones exclusivamente visuales: las rutas y valores originales no cambian.
ETIQUETAS = {
    'Estaciones del campus': 'Estaciones',
    'Clima regional': 'Clima regional',
    'Contraste meteorológico': 'Contraste',
    'Precipitación satelital': 'Satelital',
    'Geotecnia y geofísica del campus': 'Subsuelo del campus',
    'Contexto hidrogeológico territorial': 'Contexto territorial',
    'Base histórica SIAMS': 'Histórico SIAMS',
    'Coherencia entre puntos': 'Coherencia',
    'Respuesta a la lluvia': 'Lluvia y niveles',
    'Sondeos eléctricos verticales': 'Sondeos SEV',
    'Interpretación geofísica': 'Interpretación',
    'Diseños de piezómetros': 'Diseños',
    'Estudios de suelos': 'Estudios de suelos',
    'Parámetros reportados': 'Parámetros',
    'Bombeo y recuperación': 'Bombeo y recuperación',
    'Medidores ultrasónicos': 'Ultrasónicos',
    'Medidores mecánicos': 'Mecánicos',
    'Registros facturados': 'Facturación',
    'Demanda y aprovechamiento': 'Aprovechamiento',
    'Esquema hipotético': 'Esquema',
    'Evidencia integrada': 'Evidencia',
    'Hipótesis contrastables': 'Hipótesis',
    'Ruta a modelación': 'Modelación',
}


def aplicar_estilos_oga(st):
    st.markdown(ESTILOS, unsafe_allow_html=True)


def cabecera(st, titulo, descripcion='', propuesta=False):
    clase = 'siams-oga-head oga-propuesta' if propuesta else 'siams-oga-head'
    ruta = 'Bogotá / Investigación / Hipótesis de trabajo' if propuesta else 'Bogotá / Observatorio hidroambiental'
    st.markdown(
        f'<div class="{clase}"><div class="oga-eyebrow">{escape(ruta)}</div>'
        f'<h2>{escape(titulo)}</h2><p>{escape(descripcion)}</p></div>',
        unsafe_allow_html=True,
    )


def selector(st, etiqueta, opciones, *, key, nivel='vista'):
    """Navegación nativa con elección obligatoria y un solo contenido activo."""
    opciones = tuple(opciones)
    if not opciones:
        raise ValueError('El selector necesita al menos una opción.')
    if nivel == 'filtro':
        return st.selectbox(etiqueta, opciones, key='oga_ux_filter_'+key, width=340)
    formato = lambda v: ETIQUETAS.get(v, v)
    # Solo las dos grandes alternativas de ámbito usan un segmento compacto.
    # Los radios recuperan ligereza para las consultas y el clima (4 vistas).
    if (nivel == 'principal' and len(opciones) == 2) or nivel == 'chips':
        principal = nivel == 'principal'
        control = st.segmented_control if principal else st.pills
        return control(
            etiqueta, opciones, default=opciones[0], selection_mode='single', required=True,
            format_func=formato, key=('oga_ux_main_' if principal else 'oga_ux_chips_')+key,
            label_visibility='collapsed' if principal else 'visible',
            width='content', wrap=True,
        )
    return st.radio(
        etiqueta, opciones, index=0, horizontal=True, format_func=formato,
        key='oga_ux_radio_'+key, width='content',
        label_visibility='collapsed' if nivel == 'principal' else 'visible',
    )


def subtitulo(st, texto):
    st.markdown('#### '+texto)


def fuente(st, texto):
    # La atribución de las figuras y de los archivos exportados permanece intacta.
    st.caption(texto)
