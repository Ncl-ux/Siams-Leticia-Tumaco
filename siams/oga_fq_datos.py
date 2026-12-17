"""Adaptación conservadora de resultados OGA al núcleo SIAMS; sin modificar originales."""
import math
import pandas as pd
from . import hidrogeoquimica_nucleo as hq
from .hidrogeoquimica_diagramas import valores_gibbs

# Solo equivalencias con unidades explícitas de los informes de laboratorio.
MAPA = {
    'pH': ('ph', {'Unidades'}),
    'Alcalinidad total': ('alcalinidad', {'mg/L CaCO3'}),
    'Dureza Cálcica': ('dureza_calcica', {'mg/L CaCO3'}),
    'Dureza Magnésica': ('dureza_magnesica', {'mg/L CaCO3'}),
    'Sodio': ('sodio', {'mg/L Na', 'mg/L'}),
    'Potasio': ('potasio', {'mg/L K', 'mg/L'}),
    'Cloruros': ('cloruros', {'mg/L Cl -', 'mg/L Cl'}),
    'Sulfatos': ('sulfatos', {'mg/L SO4 =', 'mg/L SO4'}),
    'Nitratos': ('nitratos_n', {'mg/L N- NO3 -', 'mg/L N- NO3'}),
    'Fluoruros': ('fluoruros', {'mg/L F-', 'mg/L F'}),
    'SólidosTotales': ('solidos_totales', {'mg/L'}),
    'Sólidos Totales': ('solidos_totales', {'mg/L'}),
    'Sólidos Suspendidos Totales': ('sst', {'mg/L'}),
}
REQUERIDOS = {'ph','alcalinidad','dureza_calcica','dureza_magnesica','sodio','potasio','cloruros','sulfatos','nitratos_n','fluoruros'}
# Contradicciones observadas en informes; no se corrige el tipo original.
TIPO_PENDIENTE = {'37705','37893','38144','38145','38146','38147','38159','40031','40032'}


def leer_laboratorio(ruta):
    d = pd.read_csv(ruta, dtype=str, keep_default_na=False)
    d['fecha'] = pd.to_datetime(d['fecha'], format='%Y-%m-%d', errors='raise')
    if d.fecha.isna().any() or d.informe.eq('').any() or d.duplicated(['informe','parametro']).any():
        raise ValueError('Identificadores, fechas o parámetros duplicados.')
    d['tipo_revision'] = d['tipo'].where(~d.informe.isin(TIPO_PENDIENTE), 'Por conciliar')
    return d


def parametros(muestra):
    p = {}
    for r in muestra.itertuples():
        if r.parametro not in MAPA:
            continue
        k, unidades = MAPA[r.parametro]
        if r.unidad not in unidades:
            continue
        try:
            s, v = hq.parse_valor(r.resultado)
        except (ValueError, TypeError, OverflowError):
            continue
        if s not in ('','<') or not math.isfinite(v) or v < 0 or (k=='ph' and (s or not 0 < v <= 14)):
            continue
        if k in p:
            raise ValueError('Parámetro ambiguo')
        p[k] = (s,v)
    return p


def calcular(muestra, regla='LD/2'):
    p = parametros(muestra)
    if not REQUERIDOS.issubset(p):
        return None
    try:
        b = hq.balance(p, regla)
        m = b['meq']; e = b['error_pct']
        if not math.isfinite(e) or b['cationes'] <= 0 or b['aniones'] <= 0:
            return None
        # El núcleo no incluye todos los iones minoritarios, amonio ni nitrito.
        v = dict(Ca=m['Ca'], Mg=m['Mg'], NaK=b['nak_usado_meq'], HCO3=m['HCO3']+m['CO3'],
                 Cl=m['Cl']+m['NO3']+m['F'], SO4=m['SO4'], error=e, origen_nak=b['origen_nak'])
        if any(not math.isfinite(v[k]) or v[k]<0 for k in ('Ca','Mg','NaK','HCO3','Cl','SO4')):
            return None
        v['gibbs'] = None
        # ST-SST no es una resta exacta cuando uno de los dos está censurado.
        if all(k in p and p[k][0]=='' for k in ('solidos_totales','sst')):
            try:
                v['gibbs'] = valores_gibbs(p,b,regla)
            except ValueError:
                pass
        return v
    except (ValueError, TypeError, KeyError, OverflowError, ZeroDivisionError):
        return None


def leer_isotopos(ruta):
    d = pd.read_csv(ruta, dtype=str, keep_default_na=False)
    d['fecha'] = pd.to_datetime(d['fecha'], format='%Y-%m-%d', errors='raise')
    if d.fecha.isna().any() or d.muestra.eq('').any() or d.muestra.duplicated().any():
        raise ValueError('Identificadores o fechas isotópicas inválidas.')
    for k in ('d2H','d18O'):
        d[k] = pd.to_numeric(d[k+'_original'].str.replace(',','.',regex=False), errors='coerce')
        d[k] = d[k].where(d[k].map(math.isfinite))
    d['par'] = d.d2H.notna() & d.d18O.notna()
    d['exceso_d'] = d.d2H - 8*d.d18O
    return d
