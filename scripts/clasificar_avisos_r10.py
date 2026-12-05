"""Clasifica un informe detallado R10 sin ejecutar Streamlit ni modificar el original."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from siams.avisos import NOTAS_INFORMATIVAS


def clasificar(informe):
    filas = informe['resultados']
    if (not informe.get('completo_en_alcance') or
            len(filas) != informe['rutas_previstas'] or
            len(filas) != informe['rutas_registradas']):
        raise ValueError('El informe no está completo en su alcance')
    resumen = Counter()
    mensajes = Counter()
    vistas = set()
    for fila in filas:
        clave = (fila['territorio'], fila['grupo'], fila['seccion'])
        if clave in vistas:
            raise ValueError('Rutas duplicadas en el informe')
        vistas.add(clave)
        if fila['estado'] not in ('OK', 'REVISAR'):
            resumen['rutas_con_error_o_no_evaluadas'] += 1
            continue
        textos = fila.get('texto_avisos', [])
        if (not isinstance(textos, list) or not all(isinstance(t, str) for t in textos)
                or len(textos) != fila['avisos']):
            raise ValueError('Falta el detalle de avisos; usar el informe R10.1')
        notas = sum(t in NOTAS_INFORMATIVAS for t in textos)
        alertas = len(textos) - notas
        resumen['notas'] += notas
        resumen['alertas_conservadas'] += alertas
        resumen['rutas_con_alertas' if alertas else 'rutas_solo_notas' if notas else 'rutas_sin_avisos'] += 1
        mensajes.update((fila['seccion'], t) for t in textos)
    return {
        'git_origen': informe.get('git'),
        'rutas_analizadas': len(filas),
        'resumen': {k: resumen[k] for k in ('notas', 'alertas_conservadas', 'rutas_solo_notas',
                     'rutas_con_alertas', 'rutas_sin_avisos', 'rutas_con_error_o_no_evaluadas')},
        'mensajes_por_seccion': [dict(seccion=s, texto=t, apariciones=n,
            clasificacion='NOTA' if t in NOTAS_INFORMATIVAS else 'ALERTA_CONSERVADA')
            for (s,t),n in sorted(mensajes.items())],
        'alcance': 'Clasificación retrospectiva; no es una nueva ejecución ni valida datos científicos.',
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--origen', type=Path, default=RAIZ/'_auditoria_siams'/'r10_1_avisos.json')
    ap.add_argument('--salida', type=Path, default=RAIZ/'_auditoria_siams'/'r10_2_clasificacion.json')
    args = ap.parse_args(argv)
    if args.origen.resolve() == args.salida.resolve():
        ap.error('La salida no puede sobrescribir el informe original')
    try:
        resultado = clasificar(json.loads(args.origen.read_text(encoding='utf-8')))
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        # Crear exclusivamente: no sobrescribir auditorías anteriores.
        with args.salida.open('x', encoding='utf-8') as archivo:
            json.dump(resultado, archivo, ensure_ascii=False, indent=2)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        ap.error(str(exc))
    print(json.dumps(resultado['resumen'], ensure_ascii=False, indent=2))
    print(f'Informe: {args.salida}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
