"""Pruebas del auditor R10, sin necesitar datos ni servidor Streamlit."""
from types import SimpleNamespace
from unittest.mock import Mock

from scripts.validar_siams_r10 import construir_plan, diagnosticar, evaluar_ruta, guardar_informe


def test_plan_completo_y_rapido():
    opciones = lambda t, g: ['a', 'b'] if t == 'X' else ['a']
    assert construir_plan(['X', 'Y'], ['G'], opciones) == [('X', 'G', ['a', 'b']), ('Y', 'G', ['a'])]
    assert construir_plan(['X', 'Y'], ['G'], opciones, True) == [('X', 'G', ['a']), ('Y', 'G', ['a'])]


def test_clasifica_resultados():
    assert diagnosticar(SimpleNamespace(exception=[], error=[], warning=[]))['estado'] == 'OK'
    assert diagnosticar(SimpleNamespace(exception=[], error=[], warning=[1]))['estado'] == 'REVISAR'
    assert diagnosticar(SimpleNamespace(exception=[], error=[1], warning=[]))['estado'] == 'ERROR'
    assert diagnosticar(SimpleNamespace(exception=[1], error=[], warning=[1]))['estado'] == 'ERROR'


def test_arranque_fallido_no_es_ruta_evaluada():
    at = Mock()
    at.run.return_value = SimpleNamespace(exception=[1])
    fila = evaluar_ruta(lambda: at, 'X', 'G', 'S', 'clave')
    assert fila['estado'] == 'NO_EVALUADA'
    assert fila['causa'] == 'excepcion_en_arranque'


def test_fallo_de_herramienta_no_es_exito():
    def factory():
        raise RuntimeError('dato que no debe guardarse')
    fila = evaluar_ruta(factory, 'X', 'G', 'S', 'clave')
    assert fila['estado'] == 'NO_EVALUADA'
    assert fila['tipo'] == 'RuntimeError'
    assert 'dato que no debe guardarse' not in str(fila)


def test_seleccion_real_del_destino_simulada():
    class Widget:
        def __init__(self, value, options=()):
            self.value, self.options = value, options
        def set_value(self, value):
            self.value = value
            return self
    territorio, grupo, radio = Widget('Bogotá'), Widget('Inicio'), Widget('a', ['a', 'b'])
    at = Mock(exception=[], error=[], warning=[])
    at.run.return_value = at
    at.sidebar.selectbox.side_effect = lambda key: {'siams_nav_territorio': territorio, 'siams_nav_grupo': grupo}[key]
    at.sidebar.radio.return_value = radio
    fila = evaluar_ruta(lambda: at, 'X', 'G', 'b', 'clave')
    assert fila['estado'] == 'OK'
    assert (territorio.value, grupo.value, radio.value) == ('X', 'G', 'b')


def test_informe_parcial_y_completo(tmp_path):
    ruta = tmp_path / 'informe.json'
    filas = [{'estado': 'OK'}]
    assert not guardar_informe(ruta, filas, 2, {}, {})['completo_en_alcance']
    filas.append({'estado': 'NO_EVALUADA'})
    informe = guardar_informe(ruta, filas, 2, {}, {})
    assert informe['completo_en_alcance']
    assert informe['resumen'] == {'OK': 1, 'REVISAR': 0, 'ERROR': 0, 'NO_EVALUADA': 1}
    assert ruta.is_file()
