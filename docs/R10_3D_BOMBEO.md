# R10.3D — Trazabilidad de pruebas de bombeo

## Alcance

El módulo presenta transcripciones de ECOLAVF (Arauca, 2025) y HGM (La Paz, 2020), según `docs/actualizacion_sedes_2026.md`. La revisión R10.1 detectó observaciones sobre el Δs y el método de Arauca y sobre el caudal, espesor y dispersión de transmisividades en La Paz. No se dispone en esta copia de los PDF originales ni de la serie tiempo–abatimiento ni del CSV real. No se recalculan ni modifican los parámetros transcritos.

## Controles de presentación

- Tabla con fuente, página, cita, observación y estado de revisión de cada fila.
- Las tarjetas solo presentan valores únicos, finitos, trazables y sin observación. La ausencia de observación no acredita validación.
- La gráfica compara valores positivos y trazables con unidades explícitas m²/d; no mezcla unidades ni calcula promedios. Las observaciones permanecen visibles en la tabla y el estado se distingue en la gráfica.
- Si falta una columna requerida, se informa sin fabricar datos.
- Los avisos específicos de Arauca y La Paz se conservan y se añade una advertencia de alcance.

## Pendiente para validación científica

Obtener los informes originales y las series de tiempo, caudal y abatimiento, comprobar unidades y métodos, identificar cada ensayo y sus condiciones, y contrastar los parámetros reportados con un análisis reproducible. No utilizar los valores cuestionados como parámetros de diseño validados. El parche no valida los métodos hidráulicos ni los resultados de los informes.

Las pruebas automatizadas usan datos sintéticos. Revisar el CSV y la interfaz real antes de la publicación.
