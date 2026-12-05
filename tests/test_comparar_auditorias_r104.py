import copy
from collections import Counter

import pytest

from scripts.comparar_auditorias_r104 import comparar, indexar, ESTADOS


def fila(s, estado='OK', textos=()):
    return dict(territorio='X', grupo='G', seccion=s, estado=estado,
                excepciones=int(estado == 'ERROR'), errores_ui=0, avisos=len(textos), texto_avisos=list(textos))


def informe(filas, commit='a', **alcance):
    c = Counter(f['estado'] for f in filas)
    return dict(git=dict(commit=commit, rama='refactor-siams-v1', cambios_versionados=False),
                alcance=dict(rapido=False, territorios=['X'], grupos=['G']) | alcance,
                resultados=filas, rutas_previstas=len(filas), rutas_registradas=len(filas),
                completo_en_alcance=True, resumen={e: c[e] for e in ESTADOS})


def test_mejora_sin_autorizar_publicacion():
    a = informe([fila('a', 'REVISAR', ['nota']), fila('b')])
    b = informe([fila('a'), fila('b')], 'b')
    r = comparar(a, b, git_actual=b['git'])
    assert r['estado_funcional'] == 'SIN_REGRESIONES_DETECTADAS'
    assert r['transiciones']['REVISAR -> OK'] == 1
    assert r['publicacion_autorizada'] is False


@pytest.mark.parametrize('estado', ['ERROR', 'NO_EVALUADA'])
def test_fallo_final_bloquea(estado):
    assert comparar(informe([fila('a')]), informe([fila('a', estado)]))['estado_funcional'] == 'BLOQUEADO_FUNCIONAL'


def test_texto_nuevo_aun_con_mismo_conteo():
    a = informe([fila('a', 'REVISAR', ['viejo'])])
    b = informe([fila('a', 'REVISAR', ['nuevo'])])
    r = comparar(a, b)
    assert r['estado_funcional'] == 'REVISAR_CAMBIOS'
    assert r['rutas_con_textos_nuevos'] == 1
    assert 'viejo' not in str(r) and "'nuevo'" not in str(r)


def test_nueva_alerta_y_aumento():
    r = comparar(informe([fila('a')]), informe([fila('a', 'REVISAR', ['x'])]))
    assert r['rutas_nuevas_con_alertas'] == r['rutas_con_aumento_avisos'] == 1


def test_detalle_selectivo_recupera_textos():
    a = informe([fila('a', 'REVISAR', ['x']), fila('b')])
    del a['resultados'][0]['texto_avisos']
    d = informe([fila('a', 'REVISAR', ['x'])], 'c', modo='repetir_REVISAR', commit_origen='a')
    b = informe([fila('a', 'REVISAR', ['x']), fila('b')], 'b')
    assert comparar(a, b)['rutas_sin_comparacion_textual'] == 1
    assert comparar(a, b, d)['estado_funcional'] == 'SIN_REGRESIONES_DETECTADAS'
    d['alcance']['commit_origen'] = 'otro'
    with pytest.raises(ValueError, match='Detalle'):
        comparar(a, b, d)


@pytest.mark.parametrize('cambio', ['duplicado', 'incompleto', 'rapido', 'resumen', 'conteo', 'texto'])
def test_rechaza_informes_invalidos(cambio):
    a = informe([fila('a', 'REVISAR', ['x'])])
    if cambio == 'duplicado':
        a = informe([fila('a'), fila('a')])
    elif cambio == 'incompleto':
        a['completo_en_alcance'] = False
    elif cambio == 'rapido':
        a['alcance']['rapido'] = True
    elif cambio == 'resumen':
        a['resumen']['OK'] = 10
    elif cambio == 'conteo':
        a['resultados'][0]['avisos'] = 0
    elif cambio == 'texto':
        a['resultados'][0]['texto_avisos'] = []
    with pytest.raises(ValueError):
        indexar(a)


def test_rechaza_rutas_distintas_y_commit_desactualizado():
    a = informe([fila('a')])
    with pytest.raises(ValueError, match='mismas rutas'):
        comparar(a, informe([fila('b')]))
    b = informe([fila('a')], 'b')
    with pytest.raises(ValueError, match='Git actual'):
        comparar(a, b, git_actual=a['git'])
    b['git']['cambios_versionados'] = True
    with pytest.raises(ValueError, match='sin cambios'):
        comparar(a, b)
