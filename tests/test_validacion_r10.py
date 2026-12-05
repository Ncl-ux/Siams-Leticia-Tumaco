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


def test_detalle_avisos_solo_con_opcion_explicita():
    at = SimpleNamespace(exception=[], error=[], warning=[SimpleNamespace(value='Falta archivo')])
    assert 'texto_avisos' not in diagnosticar(at)
    assert diagnosticar(at, True)['texto_avisos'] == ['Falta archivo']
    assert diagnosticar(at, True)['estado'] == 'REVISAR'


def test_revision_selectiva():
    from scripts.validar_siams_r10 import plan_de_revision
    plan = [('X', 'G', ['a', 'b', 'c']), ('Y', 'G', ['a'])]
    filas = [dict(territorio='X', grupo='G', seccion=s, estado=e)
             for s, e in [('a', 'OK'), ('b', 'REVISAR'), ('c', 'ERROR')]]
    informe = dict(resultados=filas, completo_en_alcance=True, rutas_previstas=3, rutas_registradas=3)
    assert plan_de_revision(plan, informe) == [('X', 'G', ['b'])]
    filas[1]['estado'] = 'OK'
    assert plan_de_revision(plan, informe) == []


def test_revision_rechaza_informe_incompleto_duplicado_o_ruta_desconocida():
    import pytest
    from scripts.validar_siams_r10 import plan_de_revision
    plan = [('X', 'G', ['a'])]
    fila = dict(territorio='X', grupo='G', seccion='a', estado='REVISAR')
    informe = dict(resultados=[fila], completo_en_alcance=False, rutas_previstas=1, rutas_registradas=1)
    with pytest.raises(ValueError, match='completo'):
        plan_de_revision(plan, informe)
    informe.update(completo_en_alcance=True, resultados=[fila, fila], rutas_previstas=2, rutas_registradas=2)
    with pytest.raises(ValueError, match='duplicadas'):
        plan_de_revision(plan, informe)
    informe.update(resultados=[dict(fila, seccion='desconocida')], rutas_previstas=1, rutas_registradas=1)
    with pytest.raises(ValueError, match='no existen'):
        plan_de_revision(plan, informe)


def test_revision_no_sobrescribe_original(tmp_path):
    import pytest
    from scripts.validar_siams_r10 import main
    origen = tmp_path / 'original.json'
    origen.write_text('{}', encoding='utf-8')
    with pytest.raises(SystemExit) as exc:
        main(['--revisar-informe', str(origen), '--salida', str(origen)])
    assert exc.value.code == 2
    assert origen.read_text(encoding='utf-8') == '{}'
