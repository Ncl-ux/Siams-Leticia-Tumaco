"""Prepara SEV y catálogo documental OGA a partir de los ZIP recibidos (solo local).
Dependencias de preparación: openpyxl, pyshp, PyMuPDF; no son necesarias para la vista.
"""
import argparse
import io
import re
import zipfile
from pathlib import Path

import pandas as pd

FUENTE = 'Oficina de Gestión Ambiental de la Sede Bogotá, Universidad Nacional de Colombia.'


def id_sev(v):
    m = re.fullmatch(r'SEV\s*[-_ ]?\s*(\d+)', str(v).strip(), re.I)
    return f'SEV{int(m.group(1)):02d}' if m else ''


def extraer_curvas(contenido):
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(contenido), read_only=True, data_only=True)
    filas = []
    try:
        for h in wb:
            ident = id_sev(h.title)
            if not ident:
                continue
            for i, r in enumerate(h.iter_rows(min_row=10, values_only=True), 10):
                if len(r) < 5 or r[1] is None:
                    continue
                filas.append(dict(sev=ident, hoja=h.title, fila_excel=i, numero=r[1],
                                  ab2_m=r[2], mn_m=r[3], resistividad_original=r[4],
                                  archivo='Sondeos electricos verticales Bogota.xlsx'))
    finally:
        wb.close()
    return pd.DataFrame(filas)


def extraer_puntos(contenido):
    import shapefile
    with zipfile.ZipFile(io.BytesIO(contenido)) as z:
        b = 'SEVs_Campo/SEVs_Campo'
        prj = z.read(b+'.prj').decode('ascii')
        if 'GCS_WGS_1984' not in prj:
            raise ValueError('CRS de puntos no reconocido; no se asignan coordenadas.')
        r = shapefile.Reader(shp=io.BytesIO(z.read(b+'.shp')), shx=io.BytesIO(z.read(b+'.shx')),
                             dbf=io.BytesIO(z.read(b+'.dbf')), encoding='latin1')
        filas = []
        for s in r.iterShapeRecords():
            if len(s.shape.points) != 1:
                raise ValueError('Geometría no puntual.')
            lon, lat = s.shape.points[0]
            d = s.record.as_dict()
            filas.append(dict(sev=id_sev(d['Name']), nombre_original=d['Name'], lon=lon, lat=lat,
                              fecha_original=d['DateTimeS'], elevacion_original=d['Elevation'],
                              crs='WGS 84', archivo='SHP.zip/SEVs_Campo/SEVs_Campo.shp'))
        r.close()
    return pd.DataFrame(filas)


def catalogar(z, prefijo, grupo, destino):
    import fitz
    filas = []
    for n in sorted(z.namelist()):
        if not n.startswith(prefijo) or not n.lower().endswith('.pdf'):
            continue
        nombre = Path(n).name
        b = z.read(n)
        with fitz.open(stream=b, filetype='pdf') as doc:
            if grupo == 'Diseño de piezómetro':
                pagina = doc[0]
                escala = min(2.0, 1600/max(pagina.rect.width, pagina.rect.height))
                ruta = f'vistas/{Path(nombre).stem}.png'
                pagina.get_pixmap(matrix=fitz.Matrix(escala, escala), alpha=False).save(destino/ruta)
            else:
                ruta = f'documentos/{nombre}'
                (destino/ruta).write_bytes(b)
            filas.append(dict(grupo=grupo, archivo=nombre, ruta_original=n, paginas=len(doc), ruta_local=ruta))
    return filas


def preparar(parte1, parte4, destino):
    destino = Path(destino)
    for d in ('vistas','documentos'):
        (destino/d).mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(parte1) as z:
        curvas = extraer_curvas(z.read('SEV/Sondeos electricos verticales Bogota.xlsx'))
        puntos = extraer_puntos(z.read('SEV/SHP.zip'))
        docs = catalogar(z,'ESTUDIO DE SUELOS/','Estudio de suelos',destino)
    with zipfile.ZipFile(parte4) as z:
        docs += catalogar(z,'Piezometros Ciudad Universitaria/Diseños de piezometros/', 'Diseño de piezómetro',destino)
    for nombre, tabla in [('sev_curvas',curvas),('sev_puntos',puntos),('documentos',pd.DataFrame(docs))]:
        tabla.assign(fuente=FUENTE).to_csv(destino/f'{nombre}.csv',index=False,encoding='utf-8-sig')


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('parte1');p.add_argument('parte4');p.add_argument('destino')
    a=p.parse_args();preparar(a.parte1,a.parte4,a.destino)
