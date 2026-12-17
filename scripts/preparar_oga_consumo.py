"""Extrae productos de consulta OGA sin sumar redes ni imputar fechas/volúmenes."""
import argparse
import calendar
import datetime as dt
import io
import json
import math
from pathlib import Path
import re
import zipfile
import pandas as pd
from openpyxl import load_workbook

MESES = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split()

def numero(x):
    return float(x) if isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) else None

def texto(x):
    return '' if x is None else str(x)

def fecha_ultra(x, fila):
    # Se observaron inversiones Excel día/mes hasta el 01/06/2024 inclusive.
    # No corregir silenciosamente las fechas ambiguas de ese bloque histórico.
    if isinstance(x,dt.datetime):
        if fila <= 2174 and x.day <= 12 and x.day != x.month:
            return '', 'FECHA_AMBIGUA_DIA_MES'
        return x.date().isoformat(), ''
    if isinstance(x,str):
        for fmt in ('%m/%d/%y %H:%M','%m/%d/%Y','%m/%d/%Y %H:%M'):
            try:
                f=dt.datetime.strptime(x.strip(),fmt)
                return f.date().isoformat(), ''
            except ValueError:
                pass
    return '', 'FECHA_NO_INTERPRETABLE'

def fecha_mecanica(x):
    if isinstance(x,dt.datetime):
        return x.date().isoformat(), ''
    if isinstance(x,str):
        m=re.match(r'^(\d{1,2}/\d{1,2}/\d{4})(?:\s|$)',x)
        if m:
            try:return dt.datetime.strptime(m[1],'%d/%m/%Y').date().isoformat(), ''
            except ValueError:pass
    return '', 'FECHA_NO_INTERPRETABLE'

def facturacion(hoja, archivo):
    filas=list(hoja.values); anio=None; out=[]
    # Columnas D:H: campus y componentes de su subtotal; no sumar entre sí.
    for fila,r in enumerate(filas[7:],8):
        if isinstance(r[1],int):anio=r[1]
        p=texto(r[2]).strip().lower(); meses=[MESES.index(v.strip())+1 for v in p.split('-') if v.strip() in MESES]
        if not anio or not meses or len(meses)!=len(p.split('-')):continue
        inicio=dt.date(anio,meses[0],1); fin=dt.date(anio,meses[-1],calendar.monthrange(anio,meses[-1])[1])
        for j in range(3,8):
            v=numero(r[j]); estado=''
            if v is None:estado='SIN_VALOR'
            elif v<0:estado='NEGATIVO'
            elif j==7 and v==0 and all(r[k] is None for k in range(3,7)):
                estado='SUBTOTAL_CERO_SIN_COMPONENTES'
            out.append(dict(archivo=archivo,hoja=hoja.title,fila_excel=fila,serie=' '.join(texto(filas[5][j]).split()),inicio=inicio.isoformat(),fin=fin.isoformat(),periodo_original=texto(r[2]),meses=len(meses),valor_original=texto(r[j]),valor_m3=v,control=estado))
    return pd.DataFrame(out)

def ultrasonicos(hoja, archivo):
    filas=list(hoja.values);out=[]
    if len(filas)<2175 or filas[2172][0] != "05/31/2024" or filas[2173][0] != dt.datetime(2024,1,6) or filas[2174][0] != dt.datetime(2024,6,2):
        raise ValueError("La estructura temporal de la hoja ultrasónica cambió; revisar el corte de fechas ambiguas.")
    for fila,r in enumerate(filas[2:],3):
        if r[0] is None or not any(v is not None for v in r[1:10]):continue
        fecha,control=fecha_ultra(r[0],fila)
        for j in range(1,10):
            if r[j] is None:continue
            v=numero(r[j]); alertas=[control] if control else []
            if v is None:alertas.append('NO_NUMERICO')
            elif v<0:alertas.append('NEGATIVO')
            if j==8 and v==0 and all(r[k] is None for k in range(1,8)):alertas.append('TOTAL_CERO_SIN_COMPONENTES')
            out.append(dict(archivo=archivo,hoja=hoja.title,fila_excel=fila,serie=filas[1][j],fecha_original=texto(r[0]),fecha=fecha,valor_original=texto(r[j]),valor_m3_dia=v,control=';'.join(alertas),tiempo=texto(r[10])))
    d=pd.DataFrame(out); dup=d.fecha.ne('') & d.duplicated(['serie','fecha'],keep=False)
    d.loc[dup,'control']=d.loc[dup,'control'].map(lambda x:(x+';' if x else '')+'FECHA_REPETIDA')
    return d

def mecanicos(hoja, archivo, litros):
    out=[]
    for fila,r in enumerate(hoja.values,1):
        if fila==1 or r[0] is None:continue
        fecha,control=fecha_mecanica(r[1]); raw=r[3 if litros else 4];v=numero(raw)
        alertas=[control] if control else []
        if v is None:alertas.append('SIN_VALOR_NUMERICO')
        elif v<0:alertas.append('NEGATIVO')
        out.append(dict(archivo=archivo,hoja=hoja.title,fila_excel=fila,medidor=texto(r[0]).strip(),edificio=texto(r[2]).strip(),tipo='Dispensador' if litros else texto(r[3]).strip(),fecha_original=texto(r[1]),fecha=fecha,unidad_original='L' if litros else 'm3',valor_original=texto(raw),valor_m3=v/1000 if litros and v is not None else v,control=';'.join(alertas)))
    d=pd.DataFrame(out); dup=d.fecha.ne('')&d.duplicated(['medidor','fecha'],keep=False)
    d.loc[dup,'control']=d.loc[dup,'control'].map(lambda x:(x+';' if x else '')+'FECHA_REPETIDA')
    return d

def procesar(zip_path, destino):
    destino=Path(destino);destino.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(zip_path) as z:
        def libro(patron):
            nombres=[n for n in z.namelist() if n.lower().endswith('.xlsx') and patron in n.lower()]
            if len(nombres)!=1:raise ValueError(f'Archivo no inequívoco: {patron}')
            n=nombres[0];return load_workbook(io.BytesIO(z.read(n)),read_only=True,data_only=True),Path(n).name
        w,n=libro('consumo servicios acueducto');f=facturacion(w['Acueducto MENSUAL'],n);w.close()
        w,n=libro('medidores ultrasónicos');u=ultrasonicos(w['Datos crudos consumo'],n);w.close()
        w,n=libro('medidores mecánicos');m=mecanicos(w['Consumo (m3)'],n,False);l=mecanicos(w['Dispensadores agua -Consumo (L)'],n,True);w.close()
    productos={'facturacion':f,'ultrasonicos':u,'mecanicos':m,'dispensadores':l}
    resumen={}
    for n,d in productos.items():
        d.to_csv(destino/f'{n}.csv',index=False,encoding='utf-8-sig')
        resumen[n]={'filas':len(d),'sin_alerta_automatica':int(d.control.eq('').sum()),'controles':d.control.value_counts().to_dict()}
    (destino/'diagnostico.json').write_text(json.dumps(resumen,ensure_ascii=False,indent=2),encoding='utf-8')
    return resumen

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('zip');p.add_argument('destino');a=p.parse_args();print(json.dumps(procesar(a.zip,a.destino),ensure_ascii=False,indent=2))
