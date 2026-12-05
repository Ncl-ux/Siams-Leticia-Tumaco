# R10 — Validación y publicación de SIAMS

## 1. Línea base

Aplicar y validar R9 antes de R10. Trabajar únicamente en `refactor-siams-v1`. No cambiar datos históricos ni activar GRACE/GLDAS o SWOT automáticos. Mantener la versión visible actual hasta que la publicación esté autorizada.

Desde la raíz del repositorio, en PowerShell:

```powershell
git branch --show-current
git status --short
python -m compileall -q app.py siams scripts tests
python -m pip check
python -m pytest -q
```

## 2. Prueba funcional local

```powershell
python scripts/validar_siams_r10.py --rapido
python scripts/validar_siams_r10.py
```

La primera ejecución cubre 48 combinaciones de territorio y grupo. La segunda recorre las 211 rutas actuales (menú dinámico). Cada ruta tiene una sesión nueva. Se prueban los estados iniciales y la selección de menú, no todas las combinaciones de filtros ni acciones de los botones. Se registra el informe después de cada ruta en `_auditoria_siams/r10_validacion.json` (ignorado por Git). La segunda ejecución sustituye al informe anterior; usar `--salida` para conservar ambos. Se puede limitar con `--territorio Bogotá` o `--grupo 'Clima y datos'`.

- OK: sin excepciones, errores UI ni avisos detectados.
- REVISAR: hay avisos; pueden ser informativos o indicar problemas.
- ERROR: se detectaron excepciones o errores UI en el destino.
- NO_EVALUADA: falló el arranque, la navegación o el propio ensayo. No equivale a éxito.

El informe no guarda textos de errores o datos de campo. Para depurar una ruta, abrirla en Streamlit y revisar el mensaje localmente. AppTest no valida la apariencia ni la reproducción real de multimedia y puede tener limitaciones con componentes no soportados. No confundir una ejecución sin excepciones con validación científica.

## 3. Revisión visual y científica

```powershell
python -m streamlit run app.py --server.address 127.0.0.1
```

Registrar resultado por territorio (Bogotá, Leticia, Tumaco, Medellín, San Andrés, Arauca, La Paz, Chingaza). Usar OK / error / sin datos / no aplica / no revisado. No considerar los datos inexistentes como errores si la página comunica correctamente la ausencia.

| Componente | Comprobación manual |
|---|---|
| Inicio y navegación | Cambio de sede, menús, botones, ausencia de rastros de otra sede |
| Mapas y territorio | Coordenadas, leyenda, unidades, zoom y capas correctas |
| Clima y precipitación | Fuentes y períodos visibles; meses incompletos identificados; unidades y descargas |
| Tendencias y homogeneidad | Método, tamaño muestral y valores indefinidos; contrastar una serie con cálculo independiente |
| GRACE/GGDI | Mes nominal, brechas conservadas, resolución efectiva, archivo de profesora y unidades |
| Pozos | Identificación y referencia vertical; no mezclar profundidad con nivel piezométrico |
| Hidroquímica e isótopos | Piper, Stiff, balance iónico, IRCA/ICA cuando correspondan; métodos y unidades explícitos |
| Landsat, Sentinel, MapBiomas y humedad | Reproducir animaciones, leyendas y fechas, mensajes cuando faltan archivos |
| SWOT | Fechas, variable, unidades y fuente; no presentar elevación como caudal |
| Descargas | Abrir CSV y contrastar encabezados, fechas y registros contra la gráfica |
| Móvil | Navegación, desplazamiento, recortes, tablas y gráficas |

No cerrar R8 científicamente hasta revisar sus pendientes documentados (Hamed–Rao, agregación anual, Piper/Stiff, balance iónico, IRCA/ICA). No exigir disponibilidad de productos que no existen.

## 4. Integración segura

Después de corregir los errores, repetir las pruebas. Revisar el diff y estado de Git. No agregar datos privados ni archivos de auditoría.

```powershell
git fetch origin
git log --oneline HEAD..origin/mejoras-revision-siams
git diff --stat origin/mejoras-revision-siams...HEAD
```

La rama de producción recibe commits automáticos los lunes. Antes de publicar, integrar los cambios recientes de producción en la rama de refactorización mediante merge normal; si aparecen conflictos, resolverlos y repetir las pruebas. No usar force push. Una vez revisado y autorizado, publicar únicamente la rama de trabajo con `git push -u origin refactor-siams-v1`, abrir un pull request hacia `mejoras-revision-siams` y esperar los checks. No fusionar mientras haya fallos o información científica sin revisar. Confirmar el despliegue, sus fuentes y el procedimiento de reversión mediante Git revert; no borrar históricos ni reescribir la rama.

## 5. Criterio de cierre

Pruebas automáticas aprobadas; auditoría funcional sin errores inexplicados; revisión visual; documentación de faltantes internos; validación científica pendiente resuelta o explícitamente delimitada; aprobación de publicación. No se presupone que las 211 rutas contengan datos ni que una versión candidata sea una versión oficial.

## 6. R10.1 — Diagnóstico selectivo de avisos

Para conservar el informe completo y repetir únicamente las rutas clasificadas como REVISAR:

```powershell
python scripts/validar_siams_r10.py --revisar-informe .\_auditoria_siams\r10_validacion.json --detalle-avisos
```

El resultado se escribe en `_auditoria_siams/r10_1_avisos.json`. No sustituye el informe de origen ni constituye una nueva auditoría completa. El filtro no repite ERROR ni NO_EVALUADA: estos estados requieren diagnóstico separado. El informe incluye el commit de origen, el commit actual y el texto de `st.warning` cuando se solicita explícitamente. No recoge avisos de consola, excepciones completas, textos de `st.error`, tablas ni descargas. Revisar los textos localmente y retirar cualquier información privada antes de compartir; no subir el JSON a Git. La clasificación original se conserva, incluso si un aviso es legítimo por ausencia de datos.

## R10.2: notas y alertas

Se conservan literalmente los cuatro mensajes generales sobre trazabilidad de
animaciones Landsat, interpretación GGDI, alcance del monitoreo y comparabilidad
territorial, pero se presentan con `st.info` en vez de `st.warning`. No se cambia
ninguna condición de disponibilidad, fórmula, dato, ni advertencia científica
específica. El compuesto Landsat, las licencias y todas las demás alertas mantienen
su nivel de advertencia.

Clasificación retrospectiva del informe detallado (sin ejecutar Streamlit):

```powershell
python scripts/clasificar_avisos_r10.py
```

El resultado se guarda en `_auditoria_siams/r10_2_clasificacion.json`. No modifica
el informe R10.1 ni sobrescribe un resultado existente; usar `--salida` con otro
nombre si se necesita repetir. Solo una coincidencia exacta con las cuatro notas
conocidas cambia la clasificación; cualquier texto nuevo se mantiene como alerta.
La clasificación no es una nueva auditoría funcional y no acredita la validez
científica de los datos. Revisar los mensajes antes de compartir el informe.
