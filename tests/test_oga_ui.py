"""Regresiones del diseño: las etiquetas no cambian las rutas científicas."""
from unittest.mock import Mock
from pathlib import Path

import pytest
from siams.oga_ui import cabecera, selector, ESTILOS
from siams.oga_navegacion import VISTAS


@pytest.mark.parametrize('nivel,opciones,widget', [
    ('principal', VISTAS['Hidrología'], 'segmented_control'),
    ('principal', VISTAS['Clima'], 'radio'),
    ('vista', VISTAS['Clima'], 'radio'),
    ('chips', ('Piper','Stiff','Gibbs'), 'pills'),
    ('filtro', VISTAS['Clima'], 'selectbox'),
])
def test_tipo_de_control_y_valor_original(nivel,opciones,widget):
    st=Mock()
    control=getattr(st,widget)
    for opcion in opciones:
        control.return_value=opcion
        assert selector(st,'Consulta',opciones,key='clima',nivel=nivel)==opcion
        args,kw=control.call_args
        assert args[1]==opciones
        if widget in ('segmented_control','pills'):
            assert kw['default']==opciones[0] and kw['required']
            assert kw['selection_mode']=='single' and kw['wrap'] is True
            assert kw['width']=='content'
        elif widget=='radio':
            assert kw['index']==0 and kw['horizontal'] is True
            assert kw['width']=='content'
        if widget!='selectbox':
            assert kw['format_func']('Precipitación satelital')=='Satelital'
    for otro in {'radio','pills','segmented_control','selectbox'}-{widget}:
        getattr(st,otro).assert_not_called()


def test_selector_no_admite_opciones_vacias():
    with pytest.raises(ValueError): selector(Mock(),'Consulta',[],key='vacio')


def test_cabecera_propuesta_se_distingue_y_escapa_html():
    st=Mock()
    cabecera(st,'<propuesta>','& evidencia',propuesta=True)
    html=st.markdown.call_args.args[0]
    assert 'oga-propuesta' in html and 'Hipótesis de trabajo' in html
    assert '&lt;propuesta&gt;' in html and '&amp; evidencia' in html


def test_tema_nativo_y_chips_reservados():
    import tomllib
    raiz=Path(__file__).resolve().parents[1]
    tema=tomllib.loads((raiz/'.streamlit/config.toml').read_text())['theme']
    assert tema['light']['primaryColor']=='#146c5c'
    assert tema['dark']['primaryColor']=='#70c9b4'
    assert 'redColor' not in tema and 'stSidebar' not in ESTILOS
    llamadas=[p.name for p in (raiz/'siams').glob('oga*.py') if "nivel='chips'" in p.read_text(encoding='utf-8')]
    assert set(llamadas)=={'oga_fq.py','oga_analisis_recarga.py','oga_publica.py'}


def test_widgets_nativos_con_streamlit_real():
    pytest.importorskip('streamlit')
    from streamlit.testing.v1 import AppTest
    at=AppTest.from_string('''
import streamlit as st
from siams.oga_ui import selector, cabecera, aplicar_estilos_oga
aplicar_estilos_oga(st)
cabecera(st, 'Clima', 'Estaciones y contexto regional')
for nivel in ('principal','vista','chips','filtro'):
    v=selector(st, 'Consulta', ('Primera','Segunda'), key=nivel, nivel=nivel)
    assert v == 'Primera'
''').run()
    assert not at.exception
