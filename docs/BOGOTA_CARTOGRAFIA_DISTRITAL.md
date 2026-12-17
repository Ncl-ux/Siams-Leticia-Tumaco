# Cartografía distrital Bogotá · SIAMS 1.0

Complemento de contexto territorial independiente de OGA. No añade entradas al menú lateral ni cambia los análisis A01–A07.

| Ruta | Capas |
|---|---|
| Territorio → Hidrología → Red hidrográfica | Corrientes, microcuencas, subcuencas |
| Territorio → Hidrología → Vulnerabilidad ambiental | Disponibilidad hídrica, calidad del agua, degradación del suelo |
| Subsuelo y calidad del agua → Hidrogeología | Captaciones distritales de agua subterránea |
| Territorio → Cobertura y relieve → Mapas y relieve | Cobertura de 2014 |

En modo OGA local, elegir el ámbito territorial de Hidrología e Hidrogeología. La propuesta hidrogeológica continúa en Proyecto y no se modifica.

## Carga

```powershell
python scripts/descargar_cartografia_bogota.py
```

El script consulta CKAN `package_show` y prioriza recursos GeoJSON. Si no están disponibles, utiliza servicios ArcGIS REST de capa individual publicados en el catálogo, o los tres servicios de vulnerabilidad cotejados expresamente. Solicita EPSG:4326 en REST, verifica los lotes y conserva el archivo anterior si falla la descarga. Las capas con errores no se sustituyen con datos ficticios. Para una capa concreta: `--capa calidad`. Si falla la descarga, consultar la ficha oficial que imprime el script, descargar el GeoJSON y ejecutar `python scripts/descargar_cartografia_bogota.py --capa calidad --archivo "ruta\archivo.geojson"`.

Cada capa se guarda en `data/processed/cartografia_bogota/` junto con su metadato JSON, huellas SHA-256, extensión, cantidad de elementos, campos admitidos, licencia y fecha. El directorio queda ignorado por Git hasta revisar licencias, tamaño y atributos; para desplegar hay que provisionarlo explícitamente después de la revisión. No se alteran los archivos OGA. No se descargan datos en cada visita al visor.

## Criterios de visualización y límites

- Se verifica tipo geométrico, coordenadas finitas, orden lon/lat y extensión regional amplia de Bogotá. No es validación topológica ni un control de límites administrativos. Se admite GeoJSON geográfico WGS84 o MAGNA-SIRGAS 4686 para visualización; no se reproyectan coordenadas ni se realizan mediciones de precisión.
- Los puntos de captación son un inventario distrital, no los piezómetros del campus. Se retienen exclusivamente atributos temáticos de una lista permitida, no los campos de propietarios, contacto o direcciones. Revisar también la publicación de coordenadas y otros atributos antes del despliegue.
- Cobertura de 2014: no debe confundirse con la cobertura reciente de MapBiomas. Las capas hidrográficas se interpretan según escala y fecha de sus fichas. No se deducen caudales, calidad ni límites de inundación.
- Vulnerabilidad: escenario de estudios distritales con horizonte 2040 según catálogo; no es medición actual. Se usan los campos del renderizador oficial `vlnconsoli` (disponibilidad y suelo) y `cls_cldagu` (calidad). Si el campo no aparece, no se inventan clases. Los colores son una adaptación visual SIAMS. No se reinterpretan las clases ni se combinan los índices.
- Atributos temáticos no reconocidos no se muestran; los nombres/códigos originales conservados pueden cotejarse posteriormente con el diccionario oficial. El visor permite filtrar categorías de campos de cardinalidad moderada.
- La recuperación de geometrías reales y la inspección visual en Streamlit quedan pendientes de la ejecución en el entorno local conectado. Pruebas sintéticas no equivalen a verificación de las ocho capas reales.

## Fuentes

- https://datosabiertos.bogota.gov.co/dataset/punto-de-captacion-de-agua-subterranea
- https://datosabiertos.bogota.gov.co/dataset/corriente-de-agua-bogota-d-c
- https://datosabiertos.bogota.gov.co/dataset/microcuenca-bogota-d-c
- https://datosabiertos.bogota.gov.co/dataset/subcuenca-bogota-d-c
- https://datosabiertos.bogota.gov.co/dataset/coberturatierra2014-de-bogota-d-c
- https://datosabiertos.bogota.gov.co/dataset/vulnerabilidad-disponibilidad-hidrica
- https://datosabiertos.bogota.gov.co/dataset/vulnerabilidad-calidad-del-agua-bogota-d-c
- https://datosabiertos.bogota.gov.co/dataset/vulnerabilidad-degradacion-del-suelo-bogota-d-c
- https://mapas.ambientebogota.gov.co/server/rest/services/cambio_climatico/Vulnerabilidad_climatica/MapServer (capas 0, 1, 2).

## Rendimiento (CART02)

- Las capas originales y metadatos no se reescriben. Se conserva la verificación SHA-256 al cargar cada versión de archivo; la caché de lectura y de geometría de pantalla se invalida con cambios de tamaño o marcas temporales de los archivos.
- La vista inicial aligera líneas y polígonos mediante Shapely, con tolerancias angulares de 0,00008° y 0,00005° (aproximadamente 9 y 5,5 m en latitud). Se mantienen identificadores, atributos, número de elementos y, para las geometrías simplificadas, tipo, componentes y huecos; no se corrigen geometrías no válidas. Las fronteras compartidas pueden presentar pequeñas diferencias visuales por simplificación independiente.
- La opción «Mostrar geometría original (más lenta)» recupera la representación sin simplificación. No se emplea la vista ligera para calcular longitudes, áreas ni otros indicadores.
- Se usa una caché en memoria acotada a dos entradas por tipo y arreglos numéricos para las trazas de líneas. La primera carga de cada capa puede seguir tardando; los fondos cartográficos dependen de la conexión. No se cambian fuentes ni descargas. Requiere Shapely 2.1.2 para la vista ligera.
