"""Regresión del orden, las opciones territoriales y las claves de sesión."""
from unittest.mock import Mock

import pytest

from siams import navegacion


@pytest.mark.parametrize('territorio,esperado', [
    ('Bogotá', True), ('Leticia', True), ('Tumaco', False),
    ('Chingaza', False),
])
def test_menu_clima(territorio, esperado):
    opciones = navegacion.opciones_de_contenido(territorio, 'Clima y datos')
    base = ['Clima', 'Análisis de tendencias', 'Homogeneidad (A1)', 'Estaciones y datos']
    if esperado:
        base.insert(1, 'Precipitación IDEAM')
    assert opciones == base


def test_menu_leticia_no_modifica_catalogo():
    opciones = navegacion.opciones_de_contenido('Leticia', 'Territorio')
    assert opciones[3] == 'Río Amazonas (ANA / IDEAM)'
    opciones.clear()
    bogota = navegacion.opciones_de_contenido('Bogotá', 'Territorio')
    assert bogota == ['Resumen territorial', 'Mapa y territorio', 'Hidrología',
                      'Cobertura y relieve', 'Landsat', 'Origen de humedad atmosférica', 'Sentinel-2']
    assert 'Río Amazonas (ANA / IDEAM)' in navegacion.opciones_de_contenido('Leticia', 'Territorio')


def test_sidebar_inicio_sin_radio(monkeypatch):
    sidebar = Mock()
    sidebar.selectbox.side_effect = ['Bogotá', 'Inicio']
    monkeypatch.setattr(navegacion, 'st', Mock(sidebar=sidebar))
    assert navegacion.mostrar_navegacion(None, 'test') == ('Bogotá', 'Inicio', 'Inicio')
    sidebar.radio.assert_not_called()
    assert sidebar.selectbox.call_args_list[0].args[1] == [
        'Bogotá', 'Leticia', 'Tumaco', 'Medellín', 'San Andrés', 'Arauca', 'La Paz', 'Chingaza']
    assert sidebar.selectbox.call_args_list[0].kwargs['key'] == 'siams_nav_territorio'
    assert sidebar.selectbox.call_args_list[1].kwargs['key'] == 'siams_nav_grupo'
    assert sidebar.selectbox.call_args_list[1].args[1] == [
        'Inicio', 'Territorio', 'Clima y datos', 'Subsuelo y calidad del agua', 'Monitoreo', 'Proyecto']
    sidebar.success.assert_called_once_with('Versión activa: test')


def test_sidebar_contenido_y_logo(monkeypatch, tmp_path):
    icono = tmp_path / 'logo.png'
    icono.write_bytes(b'logo')
    sidebar = Mock()
    sidebar.selectbox.side_effect = ['Leticia', 'Clima y datos']
    sidebar.radio.return_value = 'Precipitación IDEAM'
    monkeypatch.setattr(navegacion, 'st', Mock(sidebar=sidebar))
    assert navegacion.mostrar_navegacion(icono, 'test') == ('Leticia', 'Clima y datos', 'Precipitación IDEAM')
    sidebar.radio.assert_called_once_with('Contenido', [
        'Clima', 'Precipitación IDEAM', 'Análisis de tendencias', 'Homogeneidad (A1)', 'Estaciones y datos'],
        key='siams_nav_contenido_clima_y_datos')
    assert 'data:image/png;base64,bG9nbw==' in sidebar.markdown.call_args_list[0].args[0]
