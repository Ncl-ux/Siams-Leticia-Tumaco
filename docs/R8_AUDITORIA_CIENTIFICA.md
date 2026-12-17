# R8 — Auditoría científica, bloque 1

## Correcciones implementadas

- KGE 2012 (Kling et al.) como indicador principal y KGE 2009 (Gupta et al.) como complemento, centralizados en `siams.estadistica.componentes_kge`. Se publican ambos índices, r, beta (cociente de medias), gamma (cociente de coeficientes de variación) y alfa (cociente de desviaciones estándar). Leticia calculaba 2012, pero etiquetaba erróneamente 2009 en la ruta mensual; Chingaza calculaba 2009. Se mantiene el alias diario `kge` como 2012. Se conservan los mínimos de pares por módulo (Leticia 12, Chingaza 3), no garantías de precisión; se excluyen pares no finitos y negativos, sin imputar. Series constantes o medias nulas: NaN. Referencias: Gupta et al. (2009), doi:10.1016/j.jhydrol.2009.08.003; Kling et al. (2012), doi:10.1016/j.jhydrol.2012.01.011; https://hess.copernicus.org/articles/22/4583/2018/. No se interpreta KGE como porcentaje de precisión ni se comparan valores de distintas versiones como equivalentes.
- Comparaciones NASA POWER de Leticia: reutilizan el agregador del comparador satelital, con todos los días válidos de cada mes, sin incluir mes en curso, negativos ni imputación. Antes dos rutas aceptaban 90 % de días como si el acumulado observado fuera total mensual. Las agregaciones *emparejadas* sobre los mismos días siguen siendo otro producto y no se modifican.
- GGDI y climatología: usan el mes nominal JPL si el NetCDF lo contiene. La fecha central real se conserva en la extracción, junto con la nueva columna `mes_nominal`. El CSV del índice utiliza el primer día del mes nominal. El índice mantiene GSD y desviación estándar muestral global; no publica meses con una sola observación de referencia ni meses duplicados sin resolver. Dos observaciones del mismo mes son un mínimo operativo, no una garantía de robustez climatológica. Los NetCDF sin mes nominal usan el mes calendario (limitación explícita). No se altera el cálculo de GWSa de la profesora.
- Radiación: se corrige el rótulo residual del lector histórico y se reconoce el nombre corregido de columna NASA POWER AG, de acuerdo con `siams/unidades.py`; no se convierte ni modifica la magnitud.

## Pendientes que necesitan validación adicional

- Revisar la agregación anual histórica (75 % de cobertura típica) y su impacto en series publicadas de precipitación, en particular las referencias de Tumaco. No se cambia silenciosamente una regla histórica; comparar años completos y criterio antiguo con datos reales y documentar sensibilidad.
- Hamed–Rao: existen dos variantes con diferentes límites de rezago y tratamiento de autocorrelación negativa. No unificarlas sin referencia metodológica y comparación de series anuales consecutivas. Mann–Kendall y Sen mantienen sus pruebas previas.
- Revisar diagramas Piper/Stiff, IRCA y balance de iones usando unidades, límites y muestras de referencia reales. No se recalculan resultados institucionales con supuestos.
- Revisar fechas nominales en mapas y agregados anuales GRACE; aquí se corrigen específicamente climatología, GGDI y visualización histórica. Verificar el NetCDF real y las descargas.

No se modifican datos originales, archivos de la profesora, credenciales ni automatizaciones. Ejecutar la suite completa y revisar visualmente el Observatorio antes de publicar.
