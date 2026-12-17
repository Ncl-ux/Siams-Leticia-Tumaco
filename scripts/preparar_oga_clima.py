"""Ejecutar desde la raíz: python -m scripts.preparar_oga_clima --zip ARCHIVO."""
import argparse
from pathlib import Path
from siams.oga_clima_datos import leer_zip, resumir, guardar


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--zip', required=True, type=Path)
    args = p.parse_args()
    salida = Path(__file__).resolve().parents[1] / 'privado/oga_bogota/clima/resultados'
    productos = resumir(list(leer_zip(args.zip)))
    guardar(productos, salida)
    print(f'Filas de origen: {productos[3]["filas"]}; resultados: {salida}')


if __name__ == '__main__':
    main()
