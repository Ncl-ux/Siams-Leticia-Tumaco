"""Exportación explícita de estadísticas OGA, nunca de archivos o filas de origen."""
from pathlib import Path
import argparse
import json
import sys
import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from siams.oga_bogota import cargar_revision, FUENTE_OGA
from siams.oga_analisis_piezometria import medianas_diarias, resumen_anual, resumen_mensual, comparar_anios, similitud_puntos
from siams.oga_analisis_recarga import cargar_lluvias, pares_respuesta, correlaciones, serie_diaria, ocurrencia_liater
from siams.oga_clima import cargar_productos
from siams.oga_fq_datos import leer_laboratorio, leer_isotopos, calcular
from siams.oga_analisis_facies import facies_informes, conductividad, isotopos_por_punto, diferencias_misma_fecha
from siams.oga_hidraulica import leer_tabla
from siams.oga_analisis_hidraulica import ajustar_escalones, serie_recuperacion, sensibilidad
from siams.oga_geofisica import cargar
from siams.oga_analisis_geofisica import resumen, ESTRATOS_LEH
from siams.oga_consumo import cargar_consumo, serie_graficable, FUENTES
from siams.oga_analisis_consumo import periodos_facturados, resumen_periodos, CAMPUS, SUBTOTAL


def filas(d, cols):
    # Lista positiva de columnas, valores JSON estrictos, sin nombres de archivo ni claves de muestras.
    return json.loads(d.loc[:, cols].to_json(orient='records', double_precision=8, date_format='iso'))


def construir(raiz):
    raiz=Path(raiz); base=raiz/'privado/oga_bogota'
    def ruta(n): return base/n/'resultados'
    inv,niv=cargar_revision(ruta('piezometria')); d=medianas_diarias(niv)
    an=resumen_anual(d); me=resumen_mensual(d)
    an.loc[an.dias.lt(3),'mediana_m']=np.nan
    me.loc[me.dias.lt(3),'mediana_m']=np.nan
    cambios=[]
    for ident,g in d.groupby('id'):
        anos=sorted(g.dia.dt.year.unique())
        for y in anos:
            if y-1 not in anos: continue
            for m0,m1 in [(1,12),(3,6)]:
                q=comparar_anios(d,ident,int(y-1),int(y),(m0,m1))
                if len(q)>=3: cambios.append(dict(id=ident,anio=int(y),periodo=f'{m0:02d}–{m1:02d}',n=len(q),delta_m=float(q.delta_m.median())))
    ids=['PA01','PA02','PA07','PA08']; coh=similitud_puntos(d,ids,2023)
    piezo=dict(inventario=len(inv),monitoreados=int(d.id.nunique()),registros=len(niv),validos=int(niv.graficable.sum()),
        anual=filas(an,['id','anio','dias','cobertura_pct','mediana_m','p10_m','p90_m','amplitud_p90_p10_m']),
        mensual=filas(me,['id','anio','mes','dias','cobertura_pct','mediana_m']), cambios=cambios,
        coherencia=dict(puntos=ids,anio=2023,n=len(coh),similares=int(coh.similares.sum()),umbral_m=.05))
    print('OK piezometría', flush=True)
    diario,mensual,lluvia=cargar_productos(ruta('clima'))
    mensual=mensual.copy(); mensual.loc[mensual.dias.lt(3),'valor']=np.nan
    clima=filas(mensual,['estacion','variable','fecha','valor','dias','dias_esperados'])
    liater=ocurrencia_liater(lluvia); lm=liater.resample('MS').agg(['count','sum']).reset_index(); lm.columns=['fecha','dias_validos','dias_positivos']; lm.loc[lm.dias_validos.lt(3),'dias_positivos']=np.nan
    clima_lluvia=filas(lm,['fecha','dias_validos','dias_positivos'])
    fuentes,notas=cargar_lluvias(raiz); fuentes['OGA · LIATER (indicador 0/1)']=(liater,'indicador')
    resultados=[]
    for ident,g in d.groupby('id'):
        if len(g)<31: continue
        nivel=serie_diaria(g.dia,g.profundidad_m)
        for nom,(p,tipo) in fuentes.items():
            if not p.notna().any(): continue
            ini=max(nivel.first_valid_index(),p.first_valid_index(),pd.Timestamp('2024-01-01')); fin=min(nivel.last_valid_index(),p.last_valid_index())
            if (fin-ini).days<30: continue
            for ventana in (1,3,7,14,30):
                for maxlag in (14,30):
                    pares=pares_respuesta(nivel,p,ini,fin,ventana,maxlag)
                    if len(pares)<30: continue
                    c=correlaciones(pares).assign(id=ident,fuente=nom,tipo=tipo,ventana=ventana,maxlag=maxlag,inicio=ini.date().isoformat(),fin=fin.date().isoformat())
                    resultados.extend(filas(c,['id','fuente','tipo','ventana','maxlag','inicio','fin','rezago_d','n','pearson','spearman']))
    print('OK clima y correlaciones',flush=True)
    fq=leer_laboratorio(ruta('hidrogeoquimica')/'laboratorio.csv'); ce=conductividad(fq)
    # Medianas por punto solo si hay al menos dos informes; no publicar extremos ni filas individuales.
    ces=ce.groupby(['tipo_revision','punto']).ce.agg(n='size',mediana='median').reset_index();ces.loc[ces.n.lt(2),'mediana']=np.nan
    cet=ce.groupby('tipo_revision').ce.agg(n='size',mediana='median').reset_index();cet.loc[cet.n.lt(2),'mediana']=np.nan
    fac=[]; compos=[]
    for tol in (5,10,15,20):
        f=facies_informes(fq,tol); cnt=f.groupby(['estado','tipo'],dropna=False).size().reset_index(name='n').assign(tolerancia=tol)
        fac.extend(filas(cnt,['tolerancia','estado','tipo','n']))
        e=f[f.estado.eq('Estable en tres escenarios')]; c=e.groupby(['tipo','facies']).size().reset_index(name='n').assign(tolerancia=tol)
        compos.extend(filas(c,['tolerancia','tipo','facies','n']))
    f=facies_informes(fq,10); e=f[f.estado.eq('Estable en tres escenarios')]; ions=['Ca','Mg','Na+K','HCO3+CO3','Cl','SO4']; c=e.groupby('tipo')[ions].mean().reset_index(); c['n']=c.tipo.map(e.groupby('tipo').size()); c.loc[c.n.lt(2),ions]=np.nan
    diagramas=[]; gibbs=[]
    for regla in ('0','LD/2','LD'):
        valores=[]; gval=[]
        for _,m in fq.groupby('informe'):
            tipo=m.tipo_revision.iloc[0]; v=calcular(m,regla)
            if v is None or tipo=='Por conciliar': continue
            g=v.pop('gibbs'); valores.append(dict(tipo=tipo,**v))
            if g is not None: gval.append(dict(tipo=tipo,error=v['error'],cat=g[0],an=g[1],sdt=g[2]))
        for tol in (5,10,15,20):
            for data,cols,dest in [(valores,['Ca','Mg','NaK','HCO3','Cl','SO4'],diagramas),(gval,['cat','an','sdt'],gibbs)]:
                z=pd.DataFrame(data)
                if z.empty: continue
                z=z[z.error.abs().le(tol)].dropna(subset=cols)
                for tipo,m in z.groupby('tipo'):
                    if len(m)<2: continue
                    dest.append(dict(tipo=tipo,n=len(m),regla=regla,tolerancia=tol,**{k:float(m[k].mean()) for k in cols}))
    fqpub=dict(diagramas=diagramas,gibbs=gibbs,conductividad=filas(ces,['tipo_revision','punto','n','mediana']),conductividad_tipo=filas(cet,['tipo_revision','n','mediana']),facies=fac,clasificacion=compos,composicion=filas(c,['tipo','n',*ions]))
    iso=leer_isotopos(ruta('hidrogeoquimica')/'isotopos.csv'); ip=isotopos_por_punto(iso); icol=['d18O_med','d2H_med','exceso_d_med']; ip.loc[ip.n.lt(2),icol]=np.nan
    dif=diferencias_misma_fecha(iso,'PA05','PA02')
    isot=dict(registros=len(iso),pares=int(iso.par.sum()),puntos=filas(ip,['punto','n',*icol]),comparacion=dict(puntos=['PA05','PA02'],n=len(dif),delta_d18O=float(dif.delta_d18O.median()) if len(dif)>=2 else None,delta_d2H=float(dif.delta_d2H.median()) if len(dif)>=2 else None))
    print('OK facies e isotopía',flush=True)
    p,es=ajustar_escalones(); r=serie_recuperacion(leer_tabla(ruta('hidraulica'),'observacion')); sen=sensibilidad(r)
    hidro=dict(ajuste=p,eficiencia=filas(es,['Q_L_s','s_ajuste_m','eficiencia_ajuste_pct','eficiencia_texto_OGA_pct','eficiencia_ecuacion_OGA_pct']),recuperacion=filas(sen,['inicio_h','fin_h','n','T_m2_d','R2','RMSE_m','estado']))
    sev=resumen(cargar(ruta('geofisica'),'sev_curvas'))
    geo=filas(sev,['sev','n','rho1_ohm_m','rho2_ohm_m','h_m','h_min_m','h_max_m','error_factor_pct','salto_max','estado'])
    print('OK hidráulica y geofísica',flush=True)
    fact=cargar_consumo(ruta('consumo'),'Facturación EAAB'); demanda=[]
    for serie in (CAMPUS,SUBTOTAL):
        p=periodos_facturados(fact,serie)
        for mes in (9,12):
            r=resumen_periodos(p,mes).assign(serie=serie,mes_final=mes)
            demanda.extend(filas(r,['serie','mes_final','anio','cobertura_pct','volumen_completo_m3','m3_dia_nominal','caudal_equiv_ls','variacion_pct']))
    medidores=[]
    for fuente in list(FUENTES)[1:]:
        r=serie_graficable(cargar_consumo(ruta('consumo'),fuente),fuente)
        idcol=FUENTES[fuente][1]; r=r.assign(anio=r.fecha_grafica.dt.year)
        # No publicar identificadores de edificios/medidores ni sumas de fuentes superpuestas.
        q=r.groupby('anio').agg(registros=('valor_grafica','size'),medidores=(idcol,'nunique')).reset_index().assign(fuente=fuente)
        medidores.extend(filas(q,['fuente','anio','registros','medidores']))
    print('OK consumo',flush=True)
    return dict(version=1,fuente=FUENTE_OGA,piezometria=piezo,clima=clima,clima_lluvia=clima_lluvia,recarga=resultados,hidrogeoquimica=fqpub,isotopia=isot,hidraulica=hidro,geofisica=geo,consumo=demanda,medidores=medidores)


def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--raiz',type=Path,default=RAIZ);args=a.parse_args()
    datos=construir(args.raiz)
    destino=args.raiz/'data/processed/oga_publica_bogota/resumen.json'; destino.parent.mkdir(parents=True,exist_ok=True)
    tmp=destino.with_suffix('.tmp');tmp.write_text(json.dumps(datos,ensure_ascii=False,allow_nan=False,indent=None),encoding='utf-8');tmp.replace(destino)
    print(f'Producto derivado generado: {destino} ({destino.stat().st_size:,} bytes). Revisar antes de versionar. No se hizo push.')

if __name__=='__main__': main()
