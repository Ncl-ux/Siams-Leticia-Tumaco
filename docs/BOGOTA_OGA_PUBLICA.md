# Bogotá · Productos estadísticos públicos de Ciudad Universitaria

Fuente de la información institucional: Oficina de Gestión Ambiental de la Sede Bogotá, Universidad Nacional de Colombia. Procesamiento e interpretación: SIAMS. Uso académico y de investigación; no constituye certificación ni diseño de explotación. Enviar los resultados a la OGA mediante la profesora responsable.

La distribución pública emplea `data/processed/oga_publica_bogota/resumen.json`. Se genera explícitamente con `python scripts/exportar_oga_publica.py` en la instalación de investigación que cuenta con los paquetes privados. No se copia ningún CSV original, PDF, vídeo, imagen de diseño, archivo de laboratorio, identificador de muestra o fila de Excel. Se publican únicamente las columnas de salida permitidas por el exportador. La modalidad local no cambia. El producto no se regenera en la nube: cada revisión de la OGA debe exportarse y revisarse de nuevo. Los resultados agregados pueden diferir de una vista individual y no constituyen anonimización formal.

| Módulo | Productos públicos | Criterios y restricciones |
|---|---|---|
| Piezometría | Medianas mensuales/anuales, cobertura, P10/P90, cambios interanuales, coherencia | Una mediana por día; mediana pública con ≥3 días, percentiles con ≥10. No son cargas homologadas. Comparaciones enero–diciembre y marzo–junio, años consecutivos. |
| Clima | Agregados mensuales, cobertura, días con lluvia registrada | LIATER exige presencia de las 96 franjas de 15 min; no sumar los valores reportados como mm. |
| Lluvia y niveles | Pearson y Spearman por fuente, punto, ventana y rezago | Desde 2024, ventanas 1/3/7/14/30 días, rezago máximo 14/30, al menos 30 pares comunes; no causalidad ni recarga cuantificada. |
| Hidrogeoquímica | Medianas de CE, frecuencias de facies, proporciones medias, Piper/Stiff/Gibbs por tipo de agua | Censura 0/LD/2/LD, tolerancias 5/10/15/20 %; no se infiere Na/K. Diagramas grupales con ≥2 informes; facies >50 % y balance parcial. Gibbs: razones molares y SDT estimados (ST−SST). |
| Isotopía | Medianas de firmas y exceso d; comparación agregada | ≥2 pares por punto; diferencias sobre fechas equivalentes. No ajusta una línea meteórica local ni infiere origen o edad. |
| Hidráulica | Coeficientes B/C, eficiencia y sensibilidad de T | s=BQ+CQ²; Theis T=2,303Q/(4πm), cese inferido y ventanas fijas. No extrapolar a caudal sostenible ni atribuir parámetros a todo el acuífero. |
| Geofísica | Resistividades y espesores ajustados, sensibilidad y calidad | Modelo de dos capas Schlumberger simétrico, error multiplicativo logarítmico; no prueba litología ni continuidad. |
| Consumo | Facturación anual y enero–septiembre, cobertura de medidores y simulador V=P·A·C/1000 | No prorratear periodos, no sumar medidores solapados. El escenario de cubiertas no estima ahorro real ni recarga. |

La propuesta hidrogeológica hipotética, archivos originales y datos de medición completos se mantienen en la rama local de investigación, no en la rama de publicación. El visor mantiene el estilo y las fuentes históricas de SIAMS. Los datos distritales son independientes de OGA, tienen sus respectivos metadatos y licencias y se conservan sin simplificar en Git; la simplificación se usa solamente para visualizar.

## Publicación y verificación

Desde la rama de investigación limpia: generar y revisar el producto; preparar la rama pública separada con `python scripts/preparar_release_bogota.py`; comprobar los archivos preparados y las pruebas desde el nuevo worktree sin `SIAMS_OGA_LOCAL`. No publicar la rama de investigación ni sus etiquetas internas. La preparación no hace push. Verificar autorización institucional para el alcance de difusión; no interpretar la citación como una licencia abierta de los originales.
