# R10.3E — Mann–Kendall, Hamed–Rao y Sen

## Decisión metodológica

Una única implementación de la aproximación de varianza de Hamed y Rao (1998),
con suma ponderada **con signo** de las autocorrelaciones significativas de
los rangos tras retirar la pendiente de Sen. Referencia: Hamed, K. H. y Rao,
A. R. (1998), *Journal of Hydrology*, 204, 182–196,
https://doi.org/10.1016/S0022-1694(97)00125-X (ecuaciones 29–30, sección 10 y
Tabla 6, que incluye factores inferiores a 1). Es una aproximación; no
es la varianza teórica exacta ni demuestra la causa de una tendencia.

El código anterior de la interfaz aplicaba valor absoluto a la suma, como
pyMannKendall (https://github.com/mmhs013/pyMannKendall/blob/master/pymannkendall/pymannkendall.py).
La formulación con signo puede producir resultados diferentes, en particular
para autocorrelación negativa. No se debe exigir coincidencia universal con
esa biblioteca. No se alteran las ecuaciones de MK original ni de Sen.

## Perfiles y controles

- Interfaz anual: conserva su política de mínimo 10 años y hasta 3 rezagos.
- Informes históricos y script 03: conservan todos los rezagos de peso no nulo,
  pero ahora requieren mínimo 10 años y fechas anuales consecutivas explícitas.
  Los dos perfiles pueden producir resultados diferentes aun con el mismo motor.
- API posicional histórica: mínimo 5 valores; presupone frecuencia regular y
  rechaza huecos internos explícitos. No puede detectar años omitidos sin fechas.
- Umbral ACF bilateral normal de 95% por defecto, separado de alfa de MK.
- Se excluyen años con observación no finita sin comprimir huecos internos.
  Años repetidos, desordenados, fraccionarios o discontinuos: no evaluable.
- Si la varianza corregida no es positiva o finita, p y significancia quedan
  indefinidos, sin sustituirlos por el resultado MK original.
- Residuos de una recta exacta dentro de precisión numérica: factor 1.
- Se conservan las unidades reales de tiempo en Sen; las pruebas de MK y
  Hamed–Rao usan aproximación normal bilateral con corrección de continuidad.

## Validación y pendientes

Se incluyen ejemplos sintéticos con factores inferiores a uno, factor no
positivo, rezagos alternativos, fechas discontinuas, rectas exactas y controles
estadísticos. Se conservan las regresiones históricas de datos reales como
criterio de validación en el repositorio completo; no se modifican los CSV ni
los datos de entrada. Si la prueba histórica de Tumaco falla, revisar fechas y
rezagos antes de actualizar cualquier referencia publicada.

No se cambian los criterios de agregación anual, Pettitt, SNHT ni los
metadatos de estaciones. Revisar estos puntos por separado. La política de 10
años y 3 rezagos de la UI es operativa y exploratoria, no una regla universal
establecida por Hamed y Rao. La corrección con signo puede ser inestable para
series cortas; un factor positivo pequeño merece revisión y no debe tratarse
como confirmación de un cambio físico.
