"""Navegación lateral de SIAMS; conserva las claves de sesión existentes."""
from pathlib import Path
import base64

import streamlit as st

from .configuracion import SLUGS_TERRITORIOS
from .utilidades import normalizar_etiqueta


SUBMENUS = {
    "Inicio": [
        "Inicio",
    ],
    "Territorio": [
        "Resumen territorial",
        "Mapa y territorio",
        "Hidrología",
        "Cobertura y relieve",
        "Landsat",
        "Origen de humedad atmosférica",
        "Sentinel-2",
    ],
    "Clima y datos": [
        "Clima",
        "Análisis de tendencias",
        "Homogeneidad (A1)",
        "Estaciones y datos",
    ],
    "Subsuelo y calidad del agua": [
        "Geología",
        "Hidrogeología",
        "Agua subterránea (GRACE)",
        "Hidrogeoquímica",
        "Pruebas de bombeo",
        "Isótopos",
        "Calidad del agua e IRCA",
    ],
    "Monitoreo": [
        "Niveles de agua subterránea",
        "Cargar datos de campo",
        "Monitoreo y curvas",
        "Comparar territorios",
    ],
    "Proyecto": [
        "Metodología",
        "Fuentes y descargas",
        "Sobre SIAMS",
    ],
}


def opciones_de_contenido(territorio: str, grupo: str, oga_local: bool = False) -> list[str]:
    """Devuelve un menú independiente sin alterar las opciones base."""
    opciones_submenu = list(SUBMENUS[grupo])
    if grupo == 'Clima y datos' and territorio in ('Leticia', 'Bogotá'):
        opciones_submenu.insert(opciones_submenu.index('Clima') + 1, 'Precipitación IDEAM')
    # SIAMS_IDEAM_CLIMA_V2
    if grupo == 'Territorio' and territorio == 'Leticia':
        opciones_submenu.insert(opciones_submenu.index('Hidrología') + 1, 'Río Amazonas (ANA / IDEAM)')
    if territorio == "Bogotá" and grupo == "Proyecto" and oga_local:
        from .oga_navegacion import MODELO, modelo_disponible
        if modelo_disponible():
            opciones_submenu.insert(0, MODELO)
    return opciones_submenu


def mostrar_navegacion(icono: Path | None, version: str) -> tuple[str, str, str]:
    """Renderiza la barra lateral y devuelve territorio, grupo y contenido."""
    if icono is not None:
        tipo_logo = "image/png" if icono.suffix.casefold() == ".png" else "image/jpeg"
        logo_base64 = base64.b64encode(icono.read_bytes()).decode("ascii")
        logo_html = (
            f'<img src="data:{tipo_logo};base64,{logo_base64}" '
            'alt="Logotipo del Semillero SIAMS">'
        )
    else:
        logo_html = '<span class="siams-sidebar-brand__fallback" aria-hidden="true">💧</span>'

    st.sidebar.markdown(
        '<div class="siams-sidebar-brand">'
        f'<div class="siams-sidebar-brand__logo">{logo_html}</div>'
        '<div class="siams-sidebar-brand__label">'
        '<strong>SIAMS</strong>'
        '<small>Plataforma hidroambiental</small>'
        '</div></div>',
        unsafe_allow_html=True,
    )

    territorio = st.sidebar.selectbox(
        "Territorio",
        list(SLUGS_TERRITORIOS),
        key="siams_nav_territorio",
    )

    grupo = st.sidebar.selectbox(
        "Sección principal",
        list(SUBMENUS),
        key="siams_nav_grupo",
    )

    from .oga_navegacion import local_activo
    opciones_submenu = opciones_de_contenido(territorio, grupo, local_activo(territorio, st))
    if len(opciones_submenu) == 1:
        seccion = opciones_submenu[0]
    else:
        seccion = st.sidebar.radio(
            "Contenido",
            opciones_submenu,
            key=f"siams_nav_contenido_{normalizar_etiqueta(grupo)}",
        )

    st.sidebar.divider()

    st.sidebar.caption("Semillero de Investigación de Aguas y Modelación Subterránea")
    st.sidebar.caption("Prototipo académico. Información sujeta a revisión.")
    # Contacto del semillero: componentes nativos para respetar el CSS de SIAMS.
    # El nombre del desarrollador solo aparece en «Sobre SIAMS → Identidad y créditos».
    st.sidebar.markdown("**✉️ Contacto**")
    st.sidebar.caption("Semillero SIAMS")
    st.sidebar.markdown("siamsfi_bog@unal.edu.co")
    st.sidebar.caption("Contacto de la plataforma")
    st.sidebar.markdown("yomontoyaz@unal.edu.co")

    st.sidebar.success(f"Versión activa: {version}")
    return territorio, grupo, seccion
