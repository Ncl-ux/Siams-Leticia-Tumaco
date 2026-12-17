# SIAMS 1.0 — validación y liberación

[Índice RC3](SIAMS_1_0.md) · Versión evaluada: `3974b9f86b3df7a689f8951d54eabb1d1b049e06`.

## 1. Evidencia del 17/12/2026

La auditoría se ejecutó en la instalación completa local del mantenedor, con árbol de trabajo limpio. Resultados registrados en los archivos de auditoría:

| Control | Resultado |
|---|---|
| pytest | 650 aprobadas; 0 fallos, errores u omisiones. |
| AppTest rutas públicas | 211/211; 173 OK, 38 REVISAR, 0 errores. |
| AppTest vistas privadas OGA (revalidación) | 48/48; 47 OK, 1 REVISAR, controles nativos, sin errores. |
| Total rutas/vistas evaluadas | 259; 220 OK, 39 con avisos, ninguna excepción ni error de interfaz. |
| Indicadores científicos de referencia | 13/13 reproducidos; alcance seleccionado de A01–A06. |
| CSV públicos | 148; 147 OK y 1 archivo con solo encabezados. |
| Archivos versionados en `privado/` | Ninguno detectado por el auditor. |

La primera ejecución de vistas OGA dejó 41 sin evaluar; se reemplaza ese resultado por la revalidación completa del mismo commit. Los avisos no equivalen a fallos, pero deben conservarse y revisarse cuando afecten uso o interpretación. El texto del aviso en la vista histórica de hidrogeoquímica OGA no quedó registrado. Los archivos de auditoría con detalles institucionales se conservan fuera de Git. La evaluación inicial de rendimiento no es un benchmark de producción.

Los controles de lectura de CSV y reproducción de indicadores no certifican exactitud del laboratorio, cobertura de todos los datos, conformidad normativa, seguridad, renderizado de mapas en navegador ni validez independiente de hipótesis.

## 2. Repetir controles

Desde la raíz y con el entorno activo:

```powershell
git status -sb
git log -1 --oneline
python -m compileall -q app.py siams tests
python -m pytest -q
python scripts/validar_siams_r10.py --help
python scripts/validar_siams_r10.py --detalle-avisos --salida _auditoria_siams/rutas_publicas.json
```

Crear antes `_auditoria_siams/` si no existe. Ejecutar la auditoría pública sin `SIAMS_OGA_LOCAL`. Para una revisión acotada, usar `--territorio` o `--rapido`; esta última no sustituye cobertura integral. El workflow `.github/workflows/pruebas-siams.yml` ejecuta sintaxis y pytest en Python 3.12 en pushes y PR. La auditoría de 48 vistas OGA usa el paquete de revalidación entregado al mantenedor, no un script incorporado por este paquete documental. Para repetirla, conservarlo localmente y disponer de los seis paquetes OGA. Comparar con RC3 antes de modificar referencias de regresión.

## 3. Lista de liberación

- [ ] Revisar con la profesora el alcance científico y la propuesta conceptual; remitir resultados a OGA según coordinación institucional.
- [ ] Confirmar qué datos y productos están autorizados para publicación. Auditar también documentación, constantes en módulos, ejemplos de pruebas y metadatos: que `privado/` esté ignorado no garantiza ausencia de resultados sensibles en código o historial. Revisar específicamente notas `OGA_A*`, otros documentos OGA y los valores de referencia en tests y código antes de enviar RC2/RC3 a un remoto.
- [ ] Verificar archivos nuevos, secretos, datos crudos, licencias y créditos. No hacer `git add -f` a archivos privados. Confirmar que el despliegue público no tenga acceso a los paquetes privados ni a `SIAMS_OGA_LOCAL`.
- [ ] Verificar CI en la rama de destino y comportamiento en navegador (mapas, recursos externos, controles y visualización móvil). Revisar advertencias relevantes y probar con datos reales disponibles.
- [ ] Verificar configuración y logs de GitHub Actions, última actualización por fuente y credenciales administradas fuera de Git.
- [ ] Preparar notas de versión y respaldo autorizado de código. El tag definitivo `v1.0.0` solo se crea después de aprobación; no mover RC3 ni modificar producción por el mero hecho de documentarla.

Comandos de revisión no destructiva:

```powershell
git ls-files privado/
git ls-files .streamlit/
git diff --cached --name-only
git log --oneline origin/refactor-siams-v1..HEAD
git status -sb
```

No ejecutar push, merge o despliegue hasta que la revisión institucional y el control de divulgación estén resueltos. Si se encuentran resultados restringidos en commits anteriores, preparar una rama de publicación limpia con revisión del historial, no simplemente borrar el archivo en el último commit.
