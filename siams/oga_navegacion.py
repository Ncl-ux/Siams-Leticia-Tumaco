"""Selección de vistas OGA privadas y productos derivados públicos."""
import os
from pathlib import Path
from .oga_bogota import FUENTE_OGA, vista_habilitada
from . import oga_publica
from .oga_ui import aplicar_estilos_oga, cabecera, DESCRIPCIONES, selector, fuente

MODELO = 'Propuesta hidrogeológica (hipótesis)'
VISTAS = {
    'Clima': ('Estaciones del campus', 'Clima regional', 'Contraste meteorológico', 'Precipitación satelital'),
    'Hidrología': ('Consumo del campus', 'Hidrología territorial'),
    'Hidrogeología': ('Geotecnia y geofísica del campus', 'Contexto hidrogeológico territorial'),
    'Hidrogeoquímica': ('Laboratorio OGA', 'Base histórica SIAMS'),
    'Isótopos': ('Campañas OGA', 'Base histórica SIAMS'),
    'Pruebas de bombeo': ('Ensayos OGA', 'Base histórica SIAMS'),
    'Niveles de agua subterránea': ('Monitoreo del campus', 'Base histórica SIAMS'),
}


def local_activo(territorio, st):
    return vista_habilitada(territorio, os.getenv('SIAMS_OGA_LOCAL'), st.get_option('server.address'))


def modelo_disponible():
    return Path(__file__).with_name('oga_modelo_conceptual.py').is_file()

def seleccionar_vista(st, territorio, seccion):
    if seccion not in VISTAS or territorio != 'Bogotá' or not (local_activo(territorio, st) or oga_publica.disponible()):
        return None
    aplicar_estilos_oga(st)
    cabecera(st, seccion, DESCRIPCIONES[seccion])
    return selector(st, 'Ámbito de consulta', VISTAS[seccion],
                    key='oga_ambito_'+seccion, nivel='principal')


def mostrar_vista(st, territorio, seccion, vista):
    """True solo si se atendió la ruta local; las regionales siguen en app.py."""
    if territorio != 'Bogotá':
        return False
    if not local_activo(territorio, st):
        if seccion == MODELO or vista not in VISTAS.get(seccion, ()) or not oga_publica.disponible():
            return False
        if vista in oga_publica.VISTAS_PUBLICAS:
            return oga_publica.mostrar(st, vista)
        # Contraste y precipitación satelital son fuentes públicas preexistentes.
        if vista == 'Contraste meteorológico':
            from .ideam_bogota_clima import mostrar_contraste_clima_bogota
            mostrar_contraste_clima_bogota()
            return True
        if vista == 'Precipitación satelital':
            from .precipitacion_satelital import mostrar_precipitacion_satelital
            mostrar_precipitacion_satelital(territorio)
            return True
        return False
    if seccion == MODELO:
        if not modelo_disponible():
            return False
        from importlib import import_module
        mostrar_a07 = import_module('.oga_modelo_conceptual', __package__).mostrar_a07
        aplicar_estilos_oga(st)
        mostrar_a07(territorio)
        fuente(st, FUENTE_OGA + " Síntesis SIAMS; propuesta de investigación.")
        return True
    if vista not in VISTAS.get(seccion, ()):
        return False
    if vista == 'Estaciones del campus':
        from .oga_clima import mostrar_clima_oga
        mostrar_clima_oga(territorio)
    elif vista == 'Contraste meteorológico':
        from .ideam_bogota_clima import mostrar_contraste_clima_bogota
        mostrar_contraste_clima_bogota()
    elif vista == 'Precipitación satelital':
        from .precipitacion_satelital import mostrar_precipitacion_satelital
        mostrar_precipitacion_satelital(territorio)
    elif vista == 'Consumo del campus':
        from .oga_consumo import mostrar_consumo_oga
        mostrar_consumo_oga(territorio)
    elif vista == 'Geotecnia y geofísica del campus':
        from .oga_geofisica import mostrar_geofisica_oga
        mostrar_geofisica_oga(territorio)
    elif vista == 'Laboratorio OGA':
        from .oga_fq import mostrar_fq_oga
        mostrar_fq_oga(territorio)
    elif vista == 'Campañas OGA':
        from .oga_fq import mostrar_isotopos_oga
        mostrar_isotopos_oga(territorio)
    elif vista == 'Ensayos OGA':
        from .oga_hidraulica import mostrar_hidraulica_oga
        mostrar_hidraulica_oga(territorio)
    elif vista == 'Monitoreo del campus':
        from .oga_bogota import mostrar_revision_oga
        mostrar_revision_oga(territorio)
    else:
        return False
    if vista not in ('Contraste meteorológico', 'Precipitación satelital'):
        fuente(st, FUENTE_OGA)
    return True
