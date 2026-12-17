"""Regresión de la presentación compartida y de sus vistas excluyentes."""
import ast
from pathlib import Path
from unittest.mock import Mock

import pytest

from siams.ui_territorial import cabecera_territorial, elegir_vista

RAIZ = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('estilo,opciones,control', [
    ('ambito', ['Campus', 'Territorio'], 'segmented_control'),
    ('ambito', ['A', 'B', 'C'], 'radio'),
    ('radio', ['A', 'B', 'C'], 'radio'),
    ('grafica', ['NDVI', 'MNDWI', 'SCL'], 'pills'),
    ('desplegable', ['A', 'B', 'C', 'D', 'E'], 'selectbox'),
])
def test_controles_devuelven_valor_original(estilo, opciones, control):
    st = Mock()
    widget = getattr(st, control)
    for opcion in opciones:
        widget.return_value = opcion
        assert elegir_vista(st, 'Consulta', opciones, key='test', estilo=estilo) == opcion
        assert widget.call_args.args == ('Consulta', tuple(opciones))
        kw = widget.call_args.kwargs
        assert kw['key'] == 'test'
        if control in ('pills', 'segmented_control'):
            assert kw['required'] and kw['selection_mode'] == 'single'
            assert kw['width'] == 'content'
        elif control == 'radio':
            assert kw['horizontal'] and kw['width'] == 'content'
    for otro in {'radio', 'pills', 'segmented_control', 'selectbox'} - {control}:
        getattr(st, otro).assert_not_called()


def test_sin_selector_innecesario():
    st = Mock()
    assert elegir_vista(st, 'Consulta', ['Única'], key='test') == 'Única'
    assert not st.mock_calls
    with pytest.raises(ValueError):
        elegir_vista(st, 'Consulta', [], key='test')


@pytest.mark.parametrize('territorio', ['Bogotá', 'Leticia', 'Tumaco', 'Medellín', 'San Andrés', 'Arauca', 'La Paz', 'Chingaza'])
def test_cabecera_todas_las_sedes(territorio):
    st = Mock()
    cabecera_territorial(st, territorio, 'Clima <regional>', 'P & T')
    html = st.markdown.call_args.args[0]
    assert territorio in html and 'siams-territorio-head' in html
    assert 'Clima &lt;regional&gt;' in html and 'P &amp; T' in html
    assert st.markdown.call_args.kwargs['unsafe_allow_html']


def test_cabecera_secundaria_no_duplica_la_principal_oga():
    st = Mock()
    cabecera_territorial(st, 'Bogotá', 'Clima regional', secundaria=True)
    st.subheader.assert_called_once_with('Clima regional')
    st.markdown.assert_not_called()


@pytest.mark.parametrize('archivo', [
    'app.py', 'siams/chingaza.py', 'siams/chingaza_relieve.py',
    'siams/hidrogeoquimica.py', 'siams/humedad_atmosferica.py',
    'siams/mapbiomas.py', 'siams/sentinel.py', 'siams/landsat.py',
])
def test_cada_vista_tiene_una_rama_exclusiva(archivo):
    """Comprueba las condiciones reales, sin necesitar las bases ni Streamlit."""
    tree = ast.parse((RAIZ / archivo).read_text(encoding='utf-8-sig'))
    asignaciones = [n for n in ast.walk(tree) if isinstance(n, ast.Assign)
                    and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Name)
                    and n.value.func.id == 'elegir_vista' and isinstance(n.targets[0], ast.Name)
                    and n.targets[0].id != 'vista_grace']
    assert asignaciones
    for a in asignaciones:
        variable = a.targets[0].id
        if isinstance(a.value.args[2], ast.Name):
            opciones = next(ast.literal_eval(n.value) for n in ast.walk(tree)
                           if isinstance(n, ast.Assign) and n.lineno < a.lineno
                           and any(isinstance(t, ast.Name) and t.id == a.value.args[2].id for t in n.targets)
                           and isinstance(n.value, ast.List))
        else:
            opciones = ast.literal_eval(a.value.args[2])
        ramas = [n for n in ast.walk(tree) if isinstance(n, ast.If) and isinstance(n.test, ast.Compare)
                 and isinstance(n.test.left, ast.Name) and n.test.left.id == variable]
        assert sorted(ast.literal_eval(n.test.comparators[0]) for n in ramas) == sorted(opciones)
        for opcion in opciones:
            activas = [n for n in ramas if eval(compile(ast.Expression(n.test), '<test>', 'eval'), {}, {variable: opcion})]
            assert len(activas) == 1


def test_controles_nativos_streamlit():
    pytest.importorskip('streamlit')
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_string('''
import streamlit as st
from siams.ui_territorial import cabecera_territorial, elegir_vista
cabecera_territorial(st, 'Leticia', 'Clima')
for estilo in ('radio', 'ambito', 'grafica', 'desplegable'):
    v = elegir_vista(st, 'Consulta', ['A','B'], key=estilo, estilo=estilo)
    assert v == 'A'
''').run()
    assert not at.exception
