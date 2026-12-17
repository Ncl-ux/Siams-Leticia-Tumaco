"""Comparación local de auditorías SIAMS. No ejecuta Streamlit ni publica datos."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from scripts.validar_siams_r10 import RAIZ, revision_git

ESTADOS = ('OK', 'REVISAR', 'ERROR', 'NO_EVALUADA')
FALLOS = {'ERROR', 'NO_EVALUADA'}
CARPETA = RAIZ / '_auditoria_siams'


def indexar(informe, *, completo=True):
    alcance = informe['alcance']
    if completo and (alcance.get('rapido') is not False or alcance.get('modo')):
        raise ValueError('Se requiere una auditoría completa, no rápida ni selectiva')
    filas = informe['resultados']
    if (informe.get('completo_en_alcance') is not True or not filas or
            len(filas) != informe['rutas_previstas'] or len(filas) != informe['rutas_registradas']):
        raise ValueError('Informe incompleto o vacío')
    indice = {}
    for f in filas:
        clave = tuple(f[k] for k in ('territorio', 'grupo', 'seccion'))
        if not all(isinstance(k, str) and k for k in clave):
            raise ValueError('Identificador de ruta inválido')
        if clave in indice:
            raise ValueError('Rutas duplicadas')
        if f['estado'] not in ESTADOS:
            raise ValueError('Estado desconocido')
        if f['estado'] != 'NO_EVALUADA':
            conteos = [f[k] for k in ('excepciones', 'errores_ui', 'avisos')]
            if any(type(n) is not int or n < 0 for n in conteos):
                raise ValueError('Conteos inválidos')
            e, u, a = conteos
            esperado = 'ERROR' if e or u else 'REVISAR' if a else 'OK'
            if esperado != f['estado']:
                raise ValueError('Estado incompatible con los conteos')
        if 'texto_avisos' in f:
            textos = f['texto_avisos']
            if (not isinstance(textos, list) or any(not isinstance(t, str) for t in textos)
                    or len(textos) != f.get('avisos')):
                raise ValueError('Detalle de avisos inconsistente')
        indice[clave] = f
    c = Counter(f['estado'] for f in filas)
    if informe['resumen'] != {e: c[e] for e in ESTADOS}:
        raise ValueError('Resumen incompatible con las rutas')
    return indice


def comparar(origen, final, detalle=None, git_actual=None):
    a, b = indexar(origen), indexar(final)
    if set(a) != set(b):
        raise ValueError('Las auditorías no contienen exactamente las mismas rutas')
    for campo in ('territorios', 'grupos'):
        if set(origen['alcance'][campo]) != set(final['alcance'][campo]):
            raise ValueError('Alcances territoriales o de grupos diferentes')
    for informe in (origen, final):
        git = informe['git']
        if not git.get('commit') or git.get('cambios_versionados') is not False:
            raise ValueError('Se requiere un commit identificado sin cambios versionados')
    if git_actual is not None and (git_actual.get('commit') != final['git']['commit'] or
                                  git_actual.get('rama') != final['git']['rama'] or
                                  git_actual.get('cambios_versionados') is not False):
        raise ValueError('La auditoría final no corresponde al estado Git actual limpio')
    # El origen completo no incluye textos; R10.1 permite recuperarlos sin inventarlos.
    textos_a = {k: f.get('texto_avisos', [] if f['estado'] == 'OK' else None) for k, f in a.items()}
    if detalle is not None:
        d = indexar(detalle, completo=False)
        if (detalle['alcance'].get('modo') != 'repetir_REVISAR' or
                detalle['alcance'].get('commit_origen') != origen['git']['commit'] or
                set(d) != {k for k, f in a.items() if f['estado'] == 'REVISAR'}):
            raise ValueError('Detalle de origen incompatible con la auditoría base')
        for k, f in d.items():
            if f['estado'] != a[k]['estado'] or f.get('avisos') != a[k]['avisos'] or 'texto_avisos' not in f:
                raise ValueError('El detalle de origen no reproduce los conteos iniciales')
            textos_a[k] = f['texto_avisos']
    transiciones = Counter()
    cambios = []
    fallos = nuevas = aumentos = textos_nuevos = sin_detalle = 0
    for k in sorted(a):
        x, y = a[k], b[k]
        ea, eb = x['estado'], y['estado']
        transiciones[f'{ea} -> {eb}'] += 1
        fallo = eb in FALLOS
        nueva = ea == 'OK' and eb == 'REVISAR'
        aumento = (eb not in FALLOS and ea not in FALLOS and y['avisos'] > x['avisos'])
        ta, tb = textos_a[k], y.get('texto_avisos', [] if eb == 'OK' else None)
        comparables = ta is not None and tb is not None
        nuevos = sum((Counter(tb) - Counter(ta)).values()) if comparables else None
        fallos += int(fallo)
        nuevas += int(nueva)
        aumentos += int(aumento)
        textos_nuevos += int(bool(nuevos))
        sin_detalle += int(not comparables)
        if ea != eb or x.get('avisos') != y.get('avisos') or nuevos or fallo:
            cambios.append(dict(zip(('territorio', 'grupo', 'seccion'), k)) | {
                'antes': ea, 'despues': eb, 'avisos_antes': x.get('avisos'),
                'avisos_despues': y.get('avisos'), 'nuevos_textos': nuevos})
    # No publicar los textos de los avisos en el comparativo.
    estado = ('BLOQUEADO_FUNCIONAL' if fallos else 'REVISAR_CAMBIOS' if
              nuevas or aumentos or textos_nuevos or sin_detalle else 'SIN_REGRESIONES_DETECTADAS')
    return {'commit_origen': origen['git']['commit'], 'commit_final': final['git']['commit'],
            'rutas_comparadas': len(a), 'resumen_origen': origen['resumen'], 'resumen_final': final['resumen'],
            'transiciones': dict(sorted(transiciones.items())), 'rutas_con_fallo_final': fallos,
            'rutas_nuevas_con_alertas': nuevas, 'rutas_con_aumento_avisos': aumentos,
            'rutas_con_textos_nuevos': textos_nuevos, 'rutas_sin_comparacion_textual': sin_detalle,
            'cambios': cambios, 'estado_funcional': estado,
            'publicacion_autorizada': False,
            'alcance': 'Comparación de navegación; no valida ciencia, permisos, interfaz ni producción.'}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--origen', type=Path, default=CARPETA / 'r10_validacion.json')
    ap.add_argument('--final', type=Path, default=CARPETA / 'r10_4_final.json')
    ap.add_argument('--detalle-origen', type=Path, default=CARPETA / 'r10_1_avisos.json')
    ap.add_argument('--salida', type=Path, default=CARPETA / 'r10_4_comparacion.json')
    args = ap.parse_args(argv)
    salida = args.salida.resolve()
    if salida in {p.resolve() for p in (args.origen, args.final, args.detalle_origen)} or salida.exists():
        ap.error('La salida debe ser nueva y distinta de los informes de entrada')
    def leer(p):
        return json.loads(p.read_text(encoding='utf-8-sig'))
    try:
        resultado = comparar(leer(args.origen), leer(args.final), leer(args.detalle_origen), revision_git())
        salida.parent.mkdir(parents=True, exist_ok=True)
        with salida.open('x', encoding='utf-8') as archivo:
            json.dump(resultado, archivo, ensure_ascii=False, indent=2)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        ap.error(f'Comparación no realizada: {exc}')
    print(resultado['estado_funcional'])
    print(json.dumps(resultado['resumen_final'], ensure_ascii=False))
    print(f'Informe: {salida}')
    return int(resultado['estado_funcional'] != 'SIN_REGRESIONES_DETECTADAS')


if __name__ == '__main__':
    raise SystemExit(main())
