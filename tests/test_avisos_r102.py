import ast
from pathlib import Path

import pytest

from scripts.clasificar_avisos_r10 import clasificar, main
from siams.avisos import NOTA_GGDI, NOTA_COMPARADOR, NOTAS_INFORMATIVAS


def informe(*textos):
    fila = dict(territorio='X', grupo='G', seccion='S', estado='REVISAR',
                avisos=len(textos), texto_avisos=list(textos))
    return dict(resultados=[fila], completo_en_alcance=True, rutas_previstas=1, rutas_registradas=1)


def test_notas_y_alertas_no_se_confunden():
    r = clasificar(informe(NOTA_GGDI, 'Advertencia nueva'))
    assert r['resumen']['notas'] == 1
    assert r['resumen']['alertas_conservadas'] == 1
    assert r['resumen']['rutas_con_alertas'] == 1
    assert r['resumen']['rutas_solo_notas'] == 0


def test_coincidencia_exacta_conservadora():
    r = clasificar(informe(NOTA_COMPARADOR, NOTA_COMPARADOR + ' Alerta adicional'))
    assert r['resumen']['alertas_conservadas'] == 1
    assert clasificar(informe(NOTA_COMPARADOR))['resumen']['rutas_solo_notas'] == 1


def test_rechaza_informe_sin_detalle_o_incompleto():
    j = informe('Aviso')
    del j['resultados'][0]['texto_avisos']
    with pytest.raises(ValueError, match='detalle'):
        clasificar(j)
    j['completo_en_alcance'] = False
    with pytest.raises(ValueError, match='completo'):
        clasificar(j)


def test_no_oculta_fallos():
    j = informe('Aviso')
    j['resultados'][0]['estado'] = 'ERROR'
    assert clasificar(j)['resumen']['rutas_con_error_o_no_evaluadas'] == 1


def test_no_sobrescribe_origen_ni_salida(tmp_path):
    import json
    p = tmp_path/'origen.json'
    p.write_text(json.dumps(informe(NOTA_GGDI)), encoding='utf-8')
    original = p.read_bytes()
    with pytest.raises(SystemExit):
        main(['--origen', str(p), '--salida', str(p)])
    q = tmp_path/'salida.json'
    assert main(['--origen', str(p), '--salida', str(q)]) == 0
    with pytest.raises(SystemExit):
        main(['--origen', str(p), '--salida', str(q)])
    assert p.read_bytes() == original


def test_notas_se_muestran_en_ui():
    raiz = Path(__file__).resolve().parents[1]
    nombres = set()
    for ruta in ('app.py', 'siams/landsat.py'):
        arbol = ast.parse((raiz/ruta).read_text(encoding='utf-8'))
        nombres.update(n.args[0].id for n in ast.walk(arbol) if isinstance(n, ast.Call)
                       and isinstance(n.func, ast.Attribute) and n.func.attr == 'info'
                       and n.args and isinstance(n.args[0], ast.Name) and n.args[0].id.startswith('NOTA_'))
    from siams import avisos
    assert {getattr(avisos, n) for n in nombres} == NOTAS_INFORMATIVAS
