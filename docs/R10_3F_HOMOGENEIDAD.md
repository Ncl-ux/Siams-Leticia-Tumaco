# R10.3F — Completitud temporal y homogeneidad

## Agregaciones anuales

El perfil histórico conserva años con al menos 75 % de la mediana de conteos
anuales. No garantiza que un acumulado represente todo el año; por ejemplo,
si todos los años contienen nueve meses, acepta nueve meses como suma anual.
Se conserva para reproducibilidad de los informes anteriores, sin regenerar
los productos 02/03, ni alterar datos de origen.

El nuevo perfil explícito `frecuencia=diaria|mensual|anual` exige periodos
únicos y 365/366 días, 12 meses o un agregado anual previamente validado,
respectivamente. No imputa faltantes ni escala lluvia parcial. Las sumas
climáticas excluyen valores negativos; valores no numéricos o infinitos no
cuentan como observaciones. Las medias mensuales climáticas se ponderan por
los días reales del mes. Exigir calendario completo es un criterio conservador
de SIAMS, no una declaración de que la OMM imponga exactamente esa regla
para todas las variables y aplicaciones.

La frecuencia se identifica mediante la hoja de origen diaria/mensual/anual
para IDEAM/NASA y el perfil anual ya validado de Bogotá. La completitud
interna de un valor mensual o anual de origen debe estar validada por el
productor; doce valores mensuales por sí solos no prueban cobertura diaria.
No se publica una suma con frecuencia desconocida en la pantalla general de
tendencias. Las medias con frecuencia desconocida y GRACE conservan el perfil
histórico, identificado en pantalla. No se modifica el algoritmo de GRACE,
GWSa ni GGDI. Chingaza ya usa su propio control de doce meses y queda intacta.
La gráfica general representa años ausentes como huecos, sin interpolación.
Los motivos de exclusión por frecuencia, cobertura o ValueError se muestran.
El diagnóstico anual NASA del script 14 utiliza el nuevo perfil diario en
futuras ejecuciones; los Excel existentes no se sobrescriben con este parche.

## Homogeneidad anual

Pettitt: U_t = 2 suma(rangos hasta t) - t(n+1), rangos medios para empates.
Equivale al contraste por pares anterior sin construir una matriz n por n.
Si K=0 no hay corte distinguible. SNHT conserva la desviación muestral, la
semilla y la simulación normal independiente del perfil anterior; usa sumas
acumuladas en lugar de recalcular las medias a cada posible corte. Una serie
constante no tiene SNHT evaluable, p queda indefinido y no se informa un año
ficticio. El resumen valida años enteros, únicos y ordenados, informa ambos
extremos observados del intervalo de corte y el número de años faltantes.
Los extremos observados no implican fecha exacta de cambio dentro de huecos.
Los valores p conservan sus hipótesis nominales; no certifican homogeneidad
ni corrigen automáticamente autocorrelación, múltiples cambios o sesgos.
Los SNHT mensuales A1 por bloques de año no se cambian. Tampoco se corrigen
metadatos IDEAM ni se atribuyen causas a los resultados de Chingaza.

## Referencias de contexto

- WMO (2017), Guidelines on the Calculation of Climate Normals, WMO-No. 1203.
- WMO (2020), Guidelines on Homogenization, WMO-No. 1245.
- Pettitt (1979), A non-parametric approach to the change-point problem.
- Alexandersson (1986), A homogeneity test applied to precipitation data.

## Validación pendiente en el repositorio real

Ejecutar la suite completa y revisar tendencias por fuente, diferencias de
años aceptados respecto al perfil histórico y diagnóstico NASA. No modificar
referencias históricas ni regenerar archivos de producción para hacer pasar
pruebas. Revisar informes A1, metadatos de humedad de Arauca y contrastes de
Chingaza con datos originales antes de emitir conclusiones definitivas.
