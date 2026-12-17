# R10.4 — Cierre de la versión candidata SIAMS 1.0

Este procedimiento no publica, no descarga datos y no modifica el observatorio.
Completar y guardar R10.3E y R10.3F antes de aplicar R10.4. Mantener la rama
`refactor-siams-v1`. Los informes se guardan en `_auditoria_siams/` (local, ignorada
por Git). No incluir información privada en un commit.

## 1. Pruebas y auditoría final

Desde la raíz del repositorio, con el entorno virtual activo:

```powershell
python -m compileall -q app.py siams scripts tests
python -m pip check
python -m pytest -q
git status -sb
```

Guardar R10.4 antes de generar el informe. Confirmar que no quedan cambios
versionados ni archivos no rastreados que puedan alterar la ejecución. Conservar
los dos informes de origen: `r10_validacion.json` (211 rutas) y
`r10_1_avisos.json` (62 rutas con detalle). No usar `--rapido` ni
`--revisar-informe` para esta última auditoría. Antes de repetir, comprobar que el
nombre de salida no corresponde a un informe que se quiera conservar.

```powershell
python scripts/validar_siams_r10.py --detalle-avisos --salida .\_auditoria_siams\r10_4_final.json
```

El texto de los avisos puede contener información privada. Revisar localmente;
no compartir el archivo completo sin comprobar su contenido.

## 2. Comparación de regresiones

```powershell
python -m scripts.comparar_auditorias_r104
```

El comparador exige los mismos identificadores de ruta que la línea base,
informes completos, estados y conteos coherentes y commit final coincidente con
Git local sin cambios versionados. Usa el detalle R10.1 para distinguir nuevos
textos incluso cuando el número de avisos es igual. No reproduce los textos en
el resultado. Conserva los tres informes de entrada; si el comparativo ya
existe, elegir otro nombre con `--salida`.

- `BLOQUEADO_FUNCIONAL`: existen ERROR o NO_EVALUADA al cierre.
- `REVISAR_CAMBIOS`: aparecen nuevos avisos, aumentos, textos nuevos o falta
  información textual para comparar. No implica necesariamente un error de código.
- `SIN_REGRESIONES_DETECTADAS`: no se encontraron los problemas anteriores.
  Pueden quedar alertas conocidas y pendientes científicos.

El código de salida es 0 solo para SIN_REGRESIONES_DETECTADAS, 1 para los otros
estados funcionales y 2 para informes inválidos o incompatibles. La comparación
no autoriza publicar. No mide mejora de rendimiento ni valida la totalidad de
las interacciones o los cálculos de la página. Los tiempos de AppTest dependen
del entorno y de la caché. El objetivo no es eliminar las alertas legítimas.

## 3. Revisión visual y científica (manual)

Abrir `python -m streamlit run app.py --server.address 127.0.0.1` y usar la
lista de R10_VALIDACION_PUBLICACION.md para los ocho territorios. Registrar
por ruta OK, ERROR, SIN_DATOS, NO_APLICA o PENDIENTE, con evidencia local.
Comprobar especialmente los resultados que cambiaron entre R10 y R10.3F:

- Comparación IDEAM/satélite: KGE 2012 y 2009, componentes, periodos y unidades.
- Tendencias: Hamed–Rao, rezagos, años completos, homogeneidad y descargas.
- GRACE: mes nominal, GGDI, archivo original y exclusión de San Andrés.
- Hidrogeoquímica: Na/K medidos o inferidos, balance, Piper, Stiff y Gibbs.
- IRCA: cobertura, censura, distinción de ICA y ausencia de certificación.
- Bombeo: valores reportados, unidades y trazabilidad; no validar parámetros
  cuestionados sin series originales.
- Mapas, videos, navegación, descargas, carga de campo y vista móvil.

## 4. Pendientes externos que no se resuelven con pruebas de software

- Datos de Joshua (pozos, niveles, isótopos, hidroquímica, animaciones y metadatos):
  incorporar únicamente lo autorizado y validado cuando esté disponible.
- GRACE/GLDAS de la profesora: mantener su metodología y entrega manual.
- SWOT: conservar el carácter exploratorio mientras no haya banderas de calidad
  suficientes; no automatizar adquisiciones como parte del cierre.
- Informes originales de bombeo de Arauca y La Paz; metadatos IDEAM de Arauca,
  discontinuidades de Chingaza, leyendas geológicas y cobertura geofísica.
- Validación sanitaria completa del IRCA y alcance del ICA; no atribuir una
  certificación de potabilidad a los cálculos parciales.
- Licencias, fotografías y permisos de publicación; verificar antes de distribuir.

Los faltantes pueden documentarse como limitaciones de un producto exploratorio
si la responsable científica acepta el alcance. No publicar contenidos sin
permiso ni resultados que induzcan interpretaciones incorrectas.

## 5. Integración y publicación (solo con autorización)

Después de aprobar la revisión funcional, visual y científica, seguir el
procedimiento de integración de R10_VALIDACION_PUBLICACION.md. Revisar los commits
remotos de producción, integrar sus actualizaciones en la rama de trabajo y
repetir pruebas y auditoría sobre el candidato integrado. No usar force push.
La decisión de publicación es humana y explícita; este script no hace push,
merge, fetch, despliegue ni cambios en producción.
