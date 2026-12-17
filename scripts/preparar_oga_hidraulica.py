"""Extracción reproducible de hojas OGA; sin corregir presión ni ajustar modelos."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import pandas as pd


BOMBEO = 'DatosPruebasBombeoPozo227IVD103.xlsx'
OBS = 'PruebaBombeoObservacion.xlsx'
BAR = 'barLog_A15578_1432024_130000.csv'
DIP = 'dipperLog_C20282_1432024_132200.csv'
PDF = 'InterpretacionPruebasBombeoUNAL.pdf'
FUENTE = 'Oficina de Gestión Ambiental de la Sede Bogotá, Universidad Nacional de Colombia.'


def extraer_hoja(path, hoja, columnas, fecha):
    d = pd.read_excel(path, sheet_name=hoja)
    if not all(i < len(d.columns) and str(d.columns[i]).startswith(prefijo)
               for i, (prefijo, _) in columnas.items()):
        raise ValueError(f'Cabeceras distintas de las revisadas: {path.name} / {hoja}')
    r = d.iloc[:, list(columnas)].copy()
    r.columns = [v[1] for v in columnas.values()]
    r.insert(0, 'fila_excel', d.index + 2)
    r.insert(0, 'hoja', hoja)
    r.insert(0, 'archivo', path.name)
    r['fecha'] = pd.to_datetime(r[fecha], errors='coerce')
    return r


def extraer_logger(path, equipo):
    with path.open(encoding='latin-1', newline='') as f:
        filas = list(csv.reader(f))
    inicio = next(i for i, f in enumerate(filas) if f[:3] == ['No', 'Date', 'Time'])
    if filas[inicio][3:] != ['Temperature(°C)', 'Pressure(M)']:
        raise ValueError('Unidad/cabecera del logger no reconocida')
    r = pd.DataFrame([dict(fila_csv=i+1, numero=f[0], fecha_original=f[1], hora_original=f[2],
                           temperatura_c_original=f[3], presion_m_original=f[4])
                      for i,f in enumerate(filas[inicio+1:], inicio+1) if len(f)>=5 and f[0].strip().isdigit()])
    r['fecha'] = pd.to_datetime(r.fecha_original+' '+r.hora_original, format='%d/%m/%Y %H:%M:%S', errors='coerce')
    r.insert(0,'equipo',equipo)
    r.insert(0,'archivo',path.name)
    return r


def parametros_reportados(path):
    """Carga la transcripción cotejada, almacenada fuera del código versionado."""
    cols = ['pozo','metodo','T_m2_d','K_m_d','S','SD','SF','c_d','L_m','S_acuitardo']
    d = pd.read_csv(path, encoding='utf-8-sig', dtype=str, keep_default_na=False)
    if not set(cols).issubset(d.columns) or d.empty:
        raise ValueError('Transcripción de parámetros incompleta')
    d = d[cols].copy()
    d['archivo']=PDF;d['pagina']=28;d['estado']='Reportado; sin ajuste independiente';d['fuente']=FUENTE
    return d


def procesar(origen, destino, transcripcion):
    origen, destino=Path(origen),Path(destino)
    destino.mkdir(parents=True,exist_ok=True)
    cb={0:('Tipo de prueba','fase_original'),1:('No','numero'),2:('Hora','fecha_original'),
        4:('Nivel agua transductor corregida','profundidad_m_original'),5:('P1','presion_mbar_original'),
        12:('Nivel medido sonda','sonda_m_original'),14:('Nivel medido sonda corregido','sonda_corregida_m_original')}
    co={0:('No','numero'),1:('Datetime','fecha_original'),11:('Registro','registro_original'),
        12:('Nivel medido sonda','sonda_m_original'),14:('Profundidad nivel piezometrico','profundidad_m_original'),
        16:('Abatimiento','abatimiento_m_original'),17:('Observacion','observacion_original')}
    tablas={
        'bombeo':extraer_hoja(origen/BOMBEO,'70 m Variable',cb,'fecha_original'),
        'observacion':extraer_hoja(origen/OBS,'Depurado',co,'fecha_original'),
        'slug':pd.concat([extraer_logger(origen/BAR,'Barómetro A15578'),extraer_logger(origen/DIP,'Transductor C20282')],ignore_index=True),
        'parametros':parametros_reportados(transcripcion),
    }
    # Las hojas alternativas se conservan en origen; no se concatenan como observaciones independientes.
    diag={'fuente':FUENTE,'seleccion_hojas':{'bombeo':'70 m Variable','observacion':'Depurado'},'archivos':{}}
    for f in (BOMBEO,OBS,BAR,DIP,PDF):
        diag['archivos'][f]={'sha256':hashlib.sha256((origen/f).read_bytes()).hexdigest()}
    for nombre,d in tablas.items():
        d.to_csv(destino/f'{nombre}.csv',index=False,encoding='utf-8-sig')
        diag[nombre]={'filas':len(d)}
        if 'fecha' in d:
            diag[nombre].update(fechas_invalidas=int(d.fecha.isna().sum()),inicio=str(d.fecha.min()),fin=str(d.fecha.max()),
                               fechas_repetidas=int(d.duplicated(['archivo','fecha'],keep=False).sum()))
    (destino/'diagnostico.json').write_text(json.dumps(diag,ensure_ascii=False,indent=2),encoding='utf-8')
    return diag


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('origen');p.add_argument('destino');p.add_argument('transcripcion');a=p.parse_args()
    print(json.dumps(procesar(a.origen,a.destino,a.transcripcion),ensure_ascii=False,indent=2))
