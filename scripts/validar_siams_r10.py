"""Auditoría local de navegación de SIAMS con Streamlit AppTest.

No pulsa botones, no carga archivos ni publica cambios. El informe queda local.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
INFORME = RAIZ / '_auditoria_siams' / 'r10_validacion.json'


def construir_plan(territorios, grupos, opciones, rapido=False):
    plan = []
    for territorio in territorios:
        for grupo in grupos:
            rutas = list(opciones(territorio, grupo))
            if not rutas:
                raise ValueError(f'Menú vacío: {territorio} / {grupo}')
            plan.append((territorio, grupo, rutas[:1] if rapido else rutas))
    return plan


def diagnosticar(at):
    # No guardar textos de avisos, tablas, descargas ni datos de campo.
    excepciones = len(at.exception)
    errores = len(at.error)
    avisos = len(at.warning)
    return {'estado': 'ERROR' if excepciones or errores else 'REVISAR' if avisos else 'OK',
            'excepciones': excepciones, 'errores_ui': errores, 'avisos': avisos}


def evaluar_ruta(factory, territorio, grupo, seccion, clave_radio):
    """Sesión nueva por ruta: evita heredar filtros y claves de otra página."""
    inicio = time.monotonic()
    resultado = dict(territorio=territorio, grupo=grupo, seccion=seccion)
    etapa = 'inicio'
    try:
        at = factory().run()
        # Un error en el arranque no se atribuye a la página de destino.
        if at.exception:
            resultado.update(estado='NO_EVALUADA', causa='excepcion_en_arranque')
        else:
            etapa = 'seleccion_territorio_grupo'
            at.sidebar.selectbox(key='siams_nav_territorio').set_value(territorio)
            at.sidebar.selectbox(key='siams_nav_grupo').set_value(grupo)
            at.run()
            etapa = 'seleccion_contenido'
            if grupo != 'Inicio':
                radio = at.sidebar.radio(key=clave_radio)
                if seccion not in radio.options:
                    raise ValueError('La sección no está en las opciones visibles')
                if radio.value != seccion:
                    radio.set_value(seccion)
                    at.run()
                if at.sidebar.radio(key=clave_radio).value != seccion:
                    raise ValueError('No se pudo seleccionar la sección solicitada')
            if (at.sidebar.selectbox(key='siams_nav_territorio').value != territorio or
                    at.sidebar.selectbox(key='siams_nav_grupo').value != grupo):
                raise ValueError('No se pudo seleccionar el territorio o grupo')
            resultado.update(diagnosticar(at))
    except Exception as exc:
        resultado.update(estado='NO_EVALUADA', etapa=etapa, tipo=type(exc).__name__)
    resultado['segundos'] = round(time.monotonic() - inicio, 2)
    return resultado


def revision_git():
    def git(*args):
        try:
            return subprocess.check_output(['git', *args], cwd=RAIZ, text=True,
                                           stderr=subprocess.DEVNULL).strip()
        except (OSError, subprocess.CalledProcessError):
            return None
    estado = git('status', '--porcelain', '--untracked-files=no')
    return {'commit': git('rev-parse', 'HEAD'), 'rama': git('branch', '--show-current'),
            'cambios_versionados': None if estado is None else bool(estado)}


def guardar_informe(ruta, resultados, total, alcance, git):
    conteos = Counter(fila['estado'] for fila in resultados)
    informe = {'git': git, 'alcance': alcance, 'rutas_previstas': total,
               'rutas_registradas': len(resultados), 'completo_en_alcance': len(resultados) == total,
               'resumen': {k: conteos[k] for k in ('OK', 'REVISAR', 'ERROR', 'NO_EVALUADA')},
               'resultados': resultados}
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_suffix('.tmp')
    temporal.write_text(json.dumps(informe, ensure_ascii=False, indent=2), encoding='utf-8')
    temporal.replace(ruta)
    return informe


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--rapido', action='store_true', help='Solo la primera sección de cada grupo')
    ap.add_argument('--territorio', action='append', help='Limitar a uno o varios territorios')
    ap.add_argument('--grupo', action='append', help='Limitar a uno o varios grupos')
    ap.add_argument('--timeout', type=int, default=90, help='Segundos máximos por ejecución AppTest')
    ap.add_argument('--salida', type=Path, default=INFORME)
    args = ap.parse_args(argv)
    if args.timeout <= 0:
        ap.error('--timeout debe ser positivo')
    sys.path.insert(0, str(RAIZ))
    os.chdir(RAIZ)
    from streamlit.testing.v1 import AppTest
    from siams.configuracion import SLUGS_TERRITORIOS
    from siams.navegacion import SUBMENUS, opciones_de_contenido
    from siams.utilidades import normalizar_etiqueta

    territorios = list(dict.fromkeys(args.territorio or SLUGS_TERRITORIOS))
    grupos = list(dict.fromkeys(args.grupo or SUBMENUS))
    for nombre, permitidos in [(territorios, SLUGS_TERRITORIOS), (grupos, SUBMENUS)]:
        if set(nombre) - set(permitidos):
            ap.error(f'Opciones desconocidas: {set(nombre) - set(permitidos)}')
    plan = construir_plan(territorios, grupos, opciones_de_contenido, args.rapido)
    total = sum(len(rutas) for _, _, rutas in plan)
    alcance = {'rapido': args.rapido, 'territorios': territorios, 'grupos': grupos,
               'timeout_por_run_s': args.timeout}
    git = revision_git()
    resultados = []
    guardar_informe(args.salida, resultados, total, alcance, git)
    print(f'R10: {total} rutas previstas', flush=True)
    for territorio, grupo, rutas in plan:
        for seccion in rutas:
            fila = evaluar_ruta(lambda: AppTest.from_file(str(RAIZ / 'app.py'), default_timeout=args.timeout),
                                territorio, grupo, seccion, f'siams_nav_contenido_{normalizar_etiqueta(grupo)}')
            resultados.append(fila)
            informe = guardar_informe(args.salida, resultados, total, alcance, git)
            print(f'{len(resultados)}/{total} | {fila["estado"]} | {territorio} | {seccion}', flush=True)
    print(json.dumps(informe['resumen'], ensure_ascii=False), flush=True)
    print(f'Informe: {args.salida}', flush=True)
    return int(any(f['estado'] in ('ERROR', 'NO_EVALUADA') for f in resultados))


if __name__ == '__main__':
    raise SystemExit(main())
