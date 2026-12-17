"""Normalización local de las exportaciones meteorológicas OGA Bogotá."""
from pathlib import Path
from io import BytesIO
import zipfile
import json

import numpy as np
import pandas as pd

ARCHIVOS = {
    'CRUDOS_ENFERMERIA_METEOROLOGIA_ENE_DIC_2024.xlsx': ('Enfermería 228', 'ENERO-DICIEMBRE'),
    'CRUDOS_ENFERMERIA_METEOROLOGIA_2025_2026.xlsx': ('Enfermería 228', 'Enero-Agosto'),
    'CRUDOS_LIATER_ATMOSFERA_2025_2026.xlsx': ('LIATER Atmósfera', 'LIATER_5-3-25_00-00_1_Year_1791'),
}
ENF = {
    'Air pressure at measured height (1min avg) (hPa)': 'Presión atmosférica (hPa)',
    'Air temperature (1min avg) (°C)': 'Temperatura (°C)',
    'Relative humidity (1min avg) (%)': 'Humedad relativa (%)',
    'Wind speed (10min avg) (m/s)': 'Velocidad del viento (m/s)',
    'Rain accumulation (value) (mm/h)': 'Acumulación de lluvia reportada (unidad original mm/h)',
    'Rain intensity (value) (mm/h)': 'Intensidad de lluvia (mm/h)',
}
LIATER = {
    'Barometer - mm Hg': 'Presión atmosférica (hPa)',
    'Temp - °C': 'Temperatura (°C)',
    'Hum - %': 'Humedad relativa (%)',
    'Avg Wind Speed - m/s': 'Velocidad del viento (m/s)',
    'Solar Rad - W/m^2': 'Radiación solar (W/m²)',
    'Rain - mm': 'Lluvia reportada (mm)',
}
LLUVIA = frozenset([ENF[k] for k in ENF if k.startswith('Rain')] + [LIATER['Rain - mm']])
FUENTE = 'Oficina de Gestión Ambiental de la Sede Bogotá, Universidad Nacional de Colombia'


def normalizar(df, nombre):
    estacion, _ = ARCHIVOS[nombre]
    es_liater = estacion == 'LIATER Atmósfera'
    df = df.rename(columns=lambda c: str(c).strip())
    campos = LIATER if es_liater else ENF
    if not set(campos).issubset(df.columns):
        raise ValueError(f'Cabecera no reconocida: {nombre}')
    if es_liater:
        fecha = pd.to_datetime(df['Date & Time'], errors='coerce')
    else:
        fecha = pd.to_datetime(df.iloc[:, 0].astype(str).str.slice(0, 10) + ' ' +
                               df.iloc[:, 1].astype(str), format='mixed', errors='coerce')
    out = pd.DataFrame({'fecha': fecha, 'estacion': estacion, 'archivo': nombre})
    for origen, destino in campos.items():
        s = pd.to_numeric(df[origen].astype(str).str.strip().str.replace(',', '.', regex=False), errors='coerce')
        s = s.where(np.isfinite(s))
        if origen == 'Barometer - mm Hg':
            s = s * 1.33322387415
        if destino == 'Humedad relativa (%)':
            s = s.where(s.between(0, 100))
        elif destino != 'Temperatura (°C)':
            s = s.where(s.ge(0))
            if destino == 'Presión atmosférica (hPa)':
                s = s.where(s.gt(0))
        out[destino] = s
    return out


def resumir(frames):
    todo = pd.concat(frames, ignore_index=True)
    variables = [c for c in todo if c not in ('fecha', 'estacion', 'archivo')]
    validas = todo.dropna(subset=['fecha']).copy()
    # Consolidar por variable: coincidencias exactas se cuentan una vez;
    # valores contradictorios de la misma estación/fecha se dejan faltantes.
    grupos = validas.groupby(['estacion', 'fecha'], sort=True)[variables]
    valores = grupos.first()
    conflictos = grupos.nunique().gt(1)
    valores = valores.mask(conflictos)
    largo = valores.reset_index().melt(id_vars=['estacion', 'fecha'], var_name='variable', value_name='valor')
    lluvia = largo.loc[largo['variable'].isin(LLUVIA) & largo['valor'].notna()].copy()
    medias = largo.loc[~largo['variable'].isin(LLUVIA) & largo['valor'].notna()].copy()
    # Las exportaciones alternan cadencias: evitar sobreponderar ráfagas.
    medias['bloque'] = medias['fecha'].dt.floor('10min').where(
        medias['estacion'].eq('Enfermería 228'), medias['fecha'].dt.floor('15min'))
    bloques = medias.groupby(['estacion', 'variable', 'bloque'])['valor'].agg(media='mean', registros='size').reset_index()
    bloques['hora'] = bloques['bloque'].dt.floor('h')
    horas = bloques.groupby(['estacion', 'variable', 'hora']).agg(media=('media','mean'), registros=('registros','sum')).reset_index()
    horas['fecha'] = horas['hora'].dt.normalize()
    diario = horas.groupby(['estacion','variable','fecha']).agg(
        valor=('media','mean'), horas=('media','size'), registros=('registros','sum')).reset_index()
    # Una media diaria es una media de las horas observadas, no una media instrumental certificada.
    diario['valor'] = diario['valor'].where(diario['horas'].eq(24))
    diario['mes'] = diario['fecha'].dt.to_period('M').dt.to_timestamp()
    mensual = diario.groupby(['estacion','variable','mes']).agg(
        valor=('valor','mean'), dias=('valor','count')).reset_index().rename(columns={'mes':'fecha'})
    mensual['dias_esperados'] = mensual['fecha'].dt.days_in_month
    mensual['valor'] = mensual['valor'].where(mensual['dias'].eq(mensual['dias_esperados']))
    diag = {'fuente': FUENTE, 'filas': len(todo), 'fechas_invalidas': int(todo['fecha'].isna().sum()),
            'filas_con_clave_repetida': int(validas.duplicated(['estacion','fecha'],keep=False).sum()),
            'conflictos_por_variable': {k:int(v) for k,v in conflictos.sum().items()}, 'archivos': []}
    for f in frames:
        diag['archivos'].append({'archivo': f['archivo'].iloc[0], 'estacion':f['estacion'].iloc[0],
            'filas':len(f), 'fechas_validas':int(f['fecha'].notna().sum()),
            'inicio': str(f['fecha'].min()), 'fin':str(f['fecha'].max())})
    return diario.drop(columns='mes'), mensual, lluvia, diag


def leer_zip(ruta):
    with zipfile.ZipFile(ruta) as z:
        for nombre, (_, hoja) in ARCHIVOS.items():
            candidatos = [n for n in z.namelist() if Path(n.replace('\\','/')).name == nombre]
            if len(candidatos) != 1:
                raise ValueError(f'Se esperaba un archivo único: {nombre}; encontrados: {len(candidatos)}')
            with z.open(candidatos[0]) as f:
                df = pd.read_excel(BytesIO(f.read()), sheet_name=hoja, engine='openpyxl')
            if df.empty:
                raise ValueError(f'Hoja vacía: {nombre}')
            yield normalizar(df, nombre)


def guardar(productos, carpeta):
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    diario, mensual, lluvia, diag = productos
    for nombre, df in [('diario',diario),('mensual',mensual),('lluvia_registrada',lluvia)]:
        df.to_csv(carpeta / f'{nombre}.csv', index=False, encoding='utf-8-sig')
    (carpeta / 'diagnostico.json').write_text(json.dumps(diag, ensure_ascii=False, indent=2), encoding='utf-8')
