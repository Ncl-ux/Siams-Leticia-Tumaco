# R10.3A — Procedencia del sodio y potasio

## Corrección

El lector admitía `sodio` y `potasio` en mg/L, pero el balance ignoraba esos parámetros. Ahora el núcleo distingue:

- `medido`: ambos reportados sin censura; convierte cada uno a meq/L y conserva el error de balance resultante.
- `reportado_LD`: ambos reportados, al menos uno bajo LD; aplica la regla de cálculo seleccionada.
- `inferido`: ninguno reportado; solo se conserva el cierre exploratorio por diferencia si las cargas disponibles lo permiten. El error se calcula antes de cerrar y no valida el análisis. Para CE se conserva el supuesto de Na equivalente, no una especiación medida.
- `incompleto`: solo uno reportado; se conserva la carga conocida, pero no se inventa el otro ni se generan diagramas o CE estimada.
- `no_inferible`: ambos ausentes y cierre imposible o sin aniones positivos; no se presenta cero como resultado inferido.
- `no_calculado`: faltan parámetros requeridos o el cálculo falla.

`nak_usado_meq` y `origen_nak` acompañan los resultados exportados. `nak_inferido_meq` queda reservado a inferencias. El error de balance corresponde a iones disponibles, no implica que todos hayan sido medidos. Se rechazan concentraciones de carbonatos negativas bajo el modelo de especiación utilizado. Las muestras originales no se modifican. La política existente de LD para otros iones, los grupos de aniones y la regla de alerta de 10 % no cambian. Los diagramas siguen siendo exploratorios.

## Fundamento y límites

USGS, WRIR 02-4045, sección química del agua: https://pubs.usgs.gov/wri/wri024045/htms/report2.htm (balance y equivalentes iónicos).

No es una validación de informes de laboratorio ni una certificación de potabilidad. No modifica IRCA, GRACE, SWOT, bombeo, Hamed–Rao ni los datos de campo. No valida aún la geometría completa de Piper/Stiff ni las razones de Gibbs. Falta ejecutar las pruebas con la base real y revisar Streamlit. Para el bombeo y los metadatos se necesitan los informes originales; no se recalculan parámetros sin las observaciones de origen.
