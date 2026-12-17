"""Regresiones de navegación OGA: aislamiento territorial y render condicional."""
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from siams import oga_navegacion as nav


@pytest.mark.parametrize('territorio,direccion,opcion',[
    ('Bogotá','0.0.0.0','1'),('Bogotá','127.0.0.1','0'),('Leticia','127.0.0.1','1'),
    ('Chingaza','127.0.0.1','1'),('Bogotá',None,'1'),
])
def test_fuera_modo_local_no_hay_vista_ni_modelo(monkeypatch,territorio,direccion,opcion):
    monkeypatch.setattr(nav.oga_publica,'disponible',lambda:False)
    monkeypatch.setenv('SIAMS_OGA_LOCAL',opcion)
    st=Mock();st.get_option.return_value=direccion
    assert nav.seleccionar_vista(st,territorio,'Hidrogeología') is None
    assert nav.mostrar_vista(st,territorio,nav.MODELO,None) is False
    assert nav.mostrar_vista(st,territorio,'Hidrogeología',nav.VISTAS['Hidrogeología'][0]) is False
    st.segmented_control.assert_not_called()
    st.pills.assert_not_called()
    st.radio.assert_not_called()
    st.markdown.assert_not_called()


@pytest.fixture
def local(monkeypatch):
    monkeypatch.setenv('SIAMS_OGA_LOCAL','1')
    st=Mock();st.get_option.return_value='127.0.0.1';return st


@pytest.mark.parametrize('seccion',list(nav.VISTAS))
def test_selectores_no_modifican_ambitos(local,seccion):
    opciones=nav.VISTAS[seccion]
    control=local.segmented_control if len(opciones)==2 else local.radio
    for vista in opciones:
        control.return_value=vista
        assert nav.seleccionar_vista(local,'Bogotá',seccion)==vista
        assert control.call_args.args[1]==opciones
        if len(opciones)==2:
            assert control.call_args.kwargs['required'] is True
            assert control.call_args.kwargs['default']==opciones[0]
        else:
            assert control.call_args.kwargs['index']==0
            assert control.call_args.kwargs['horizontal'] is True
        assert control.call_args.kwargs['width']=='content'


@pytest.mark.parametrize('seccion,vista,modulo,func,args',[
    ('Clima','Estaciones del campus','oga_clima','mostrar_clima_oga',('Bogotá',)),
    ('Clima','Contraste meteorológico','ideam_bogota_clima','mostrar_contraste_clima_bogota',()),
    ('Clima','Precipitación satelital','precipitacion_satelital','mostrar_precipitacion_satelital',('Bogotá',)),
    ('Hidrología','Consumo del campus','oga_consumo','mostrar_consumo_oga',('Bogotá',)),
    ('Hidrogeología','Geotecnia y geofísica del campus','oga_geofisica','mostrar_geofisica_oga',('Bogotá',)),
    ('Hidrogeoquímica','Laboratorio OGA','oga_fq','mostrar_fq_oga',('Bogotá',)),
    ('Isótopos','Campañas OGA','oga_fq','mostrar_isotopos_oga',('Bogotá',)),
    ('Pruebas de bombeo','Ensayos OGA','oga_hidraulica','mostrar_hidraulica_oga',('Bogotá',)),
    ('Niveles de agua subterránea','Monitoreo del campus','oga_bogota','mostrar_revision_oga',('Bogotá',)),
    (nav.MODELO,None,'oga_modelo_conceptual','mostrar_a07',('Bogotá',)),
])
def test_solo_se_invoca_vista_elegida(local,monkeypatch,seccion,vista,modulo,func,args):
    monkeypatch.setattr(nav, "modelo_disponible", lambda: True)
    llamada=Mock()
    monkeypatch.setitem(sys.modules,'siams.'+modulo,SimpleNamespace(**{func:llamada}))
    assert nav.mostrar_vista(local,'Bogotá',seccion,vista) is True
    llamada.assert_called_once_with(*args)
    if vista is not None:
        assert not nav.mostrar_vista(local,'Bogotá','Proyecto',vista)
        llamada.assert_called_once()


@pytest.mark.parametrize('seccion,vista',[(k,v) for k,vs in nav.VISTAS.items() for v in vs if v.startswith(('Base histórica','Clima regional','Hidrología territorial','Contexto hidrogeológico'))])
def test_base_previa_sigue_en_app(local,seccion,vista):
    assert not nav.mostrar_vista(local,'Bogotá',seccion,vista)


def test_modelo_solo_en_proyecto_local(monkeypatch):
    pytest.importorskip('streamlit')
    from siams import navegacion
    assert (nav.MODELO in navegacion.opciones_de_contenido('Bogotá','Proyecto',True)) == nav.modelo_disponible()
    assert nav.MODELO not in navegacion.opciones_de_contenido('Bogotá','Proyecto')
    assert nav.MODELO not in navegacion.opciones_de_contenido('Bogotá','Subsuelo y calidad del agua',True)
    assert nav.MODELO not in navegacion.opciones_de_contenido('Leticia','Proyecto',True)
