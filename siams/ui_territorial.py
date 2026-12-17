"""Presentación compartida de SIAMS: no modifica datos, rutas ni cálculos."""
from html import escape


def cabecera_territorial(st, territorio, titulo, descripcion='', *, secundaria=False):
    if secundaria:
        # Bogotá local ya presenta su cabecera de ámbito OGA.
        st.subheader(titulo)
        if descripcion:
            st.caption(descripcion)
        return
    ruta = f'{territorio} / Observatorio hidroambiental'
    detalle = f'<p>{escape(descripcion)}</p>' if descripcion else ''
    st.markdown(
        f'<div class="siams-territorio-head"><div class="siams-territorio-eye">{escape(ruta)}</div>'
        f'<h1>{escape(titulo)}</h1>{detalle}</div>', unsafe_allow_html=True,
    )


def elegir_vista(st, etiqueta, opciones, *, key, estilo='radio'):
    """Retorna la opción original; solo el llamador decide qué bloque ejecutar."""
    opciones = tuple(opciones)
    if not opciones:
        raise ValueError('Se requiere al menos una vista.')
    if len(opciones) == 1:
        return opciones[0]
    if estilo == 'desplegable':
        return st.selectbox(etiqueta, opciones, index=0, key=key, width=340)
    if estilo == 'ambito' and len(opciones) == 2:
        return st.segmented_control(etiqueta, opciones, default=opciones[0],
                                    selection_mode='single', required=True, key=key,
                                    width='content', wrap=True)
    if estilo == 'grafica' and len(opciones) <= 3:
        return st.pills(etiqueta, opciones, default=opciones[0],
                        selection_mode='single', required=True, key=key,
                        width='content', wrap=True)
    return st.radio(etiqueta, opciones, index=0, horizontal=True, key=key,
                    width='content')
