# SIAMS · Observatorio hidroambiental

**Semillero de Investigación en Agua y Modelación Subterránea**  
Universidad Nacional de Colombia · Sede Bogotá

![Versión](https://img.shields.io/badge/SIAMS-1.0-146c5c) ![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![Streamlit](https://img.shields.io/badge/Streamlit-Observatorio-146c5c?logo=streamlit&logoColor=white) ![Pruebas](https://img.shields.io/badge/Versi%C3%B3n%20p%C3%BAblica-694%20pruebas%20aprobadas-146c5c)

SIAMS es una plataforma académica de consulta, análisis y visualización de información hidroambiental. Integra observaciones de campo, registros institucionales, productos satelitales y cartografía para apoyar la investigación sobre el clima, el agua superficial, el agua subterránea y sus relaciones con el territorio.

El observatorio busca facilitar el acceso a información técnica y ofrecer herramientas reproducibles para estudiantes, investigadores y comunidades interesadas en la gestión integral del recurso hídrico.

**[Repositorio](https://github.com/Ncl-ux/Siams-Leticia-Tumaco)** · **[Documentación técnica](docs/SIAMS_1_0.md)** · **[Metodología científica](docs/SIAMS_1_0_METODOLOGIA.md)** · **[Créditos](CREDITOS.md)**

> [!NOTE]
> **Versión 1.0 — diciembre de 2026.** La versión pública candidata incorpora la actualización integral del observatorio y la caracterización hidroambiental de Bogotá. Sus resultados son de carácter académico y exploratorio; no sustituyen estudios de detalle, certificaciones oficiales ni decisiones de las autoridades competentes.

## 1. Territorios

El observatorio comprende siete sedes universitarias y Chingaza como territorio de estudio adicional.

| Territorio | Referencia institucional | Información destacada |
|---|---|---|
| **Bogotá** | Sede Bogotá | Clima, cartografía distrital, análisis piezométricos, hidrogeoquímica, isotopía, hidráulica subterránea, geofísica y demanda del campus. |
| **Leticia** | Sede Amazonia | Clima, niveles subterráneos, calidad del agua, contexto fluvial, SWOT y GRACE. |
| **Tumaco** | Sede Tumaco | Contraste hidroclimático, coberturas, fisicoquímica y observaciones SWOT de los ríos Mira y Rosario. |
| **Medellín** | Sede Medellín | Clima, geología, coberturas, cartografía y productos SWOT disponibles. |
| **San Andrés** | Sede Caribe | Clima, hidrogeología insular, cartografía y coberturas diferenciadas. |
| **Arauca** | Sede Orinoquía | Hidroclimatología, fisicoquímica, coberturas, productos satelitales y cartografía. |
| **La Paz** | Sede de La Paz | Climatología, información territorial y productos de monitoreo disponibles. |
| **Chingaza** | Territorio de estudio | Hidroclimatología, precipitación satelital, relieve, geología, coberturas y contexto de embalses. |

La cobertura espacial y temporal depende de cada fuente. No todas las herramientas están disponibles en todos los territorios. En los productos MapBiomas se mantienen separados los códigos SA (San Andrés) y SAC (San Andrés Costa) cuando corresponda.

## 2. Herramientas y fuentes de información

| Componente | Consulta y análisis | Fuentes principales |
|---|---|---|
| Hidroclimatología | Series, climatologías, contrastes y cobertura temporal | IDEAM / DHIME, NASA POWER, CHIRPS, IMERG |
| Tendencias y homogeneidad | Mann–Kendall, Hamed–Rao, pendiente de Sen, Pettitt y SNHT | Series climáticas disponibles |
| Agua superficial | Series fluviales, elevaciones y contexto hidrográfico | SWOT / HydroWeb, IDEAM, cartografía institucional |
| Agua subterránea | Niveles, fluctuaciones, anomalías regionales y GGDI | Registros de monitoreo, GRACE/GRACE-FO y GLDAS |
| Hidrogeoquímica | Parámetros fisicoquímicos, balance iónico, facies y diagramas Piper, Stiff y Gibbs | Registros de campo y laboratorio |
| Isotopía | δ¹⁸O, δ²H, exceso de deuterio y comparación de firmas | Campañas de monitoreo disponibles |
| Hidráulica subterránea | Pruebas de bombeo, recuperación y estimaciones de parámetros hidráulicos | Ensayos y estudios de campo |
| Geofísica y suelos | Sondeos eléctricos, modelos de resistividad y contexto estratigráfico | Estudios geotécnicos y geofísicos |
| Demanda y aprovechamiento | Estadísticas de consumo y escenarios de captación de lluvia | Registros institucionales y precipitación |
| Cartografía y coberturas | Mapas interactivos, relieve, coberturas y evolución satelital | Datos Abiertos Bogotá, MapBiomas, Landsat, Sentinel-2, DEM y cartografía institucional |

La interfaz agrupa las herramientas en **Inicio, Territorio, Clima y datos, Subsuelo y calidad del agua, Monitoreo y Proyecto**. Las consultas se presentan según la información disponible, con filtros, gráficas, mapas, controles de calidad y opciones de descarga cuando corresponda.

## 3. Bogotá · Caracterización hidroambiental

La actualización 1.0 amplía la caracterización de Ciudad Universitaria mediante productos estadísticos derivados de la información de la Oficina de Gestión Ambiental (OGA) de la Sede Bogotá. Estos productos complementan las fuentes abiertas y no se confunden con los registros del conjunto del Distrito Capital.

### Análisis del campus

| Línea | Productos de consulta pública |
|---|---|
| Piezometría | Medianas, cobertura, percentiles y comparaciones interanuales de profundidad reportada. |
| Clima | Estadísticas mensuales de estaciones meteorológicas del campus. |
| Precipitación y agua subterránea | Correlaciones de Pearson y Spearman, ventanas antecedentes y rezagos temporales. |
| Hidrogeoquímica e isotopía | Facies, conductividad, diagramas agrupados, firmas isotópicas resumidas y exceso de deuterio. |
| Hidráulica | Ajustes de pérdidas de pozo, eficiencia y estimaciones de transmisividad. |
| Geofísica | Ajustes eléctricos exploratorios, sensibilidad de espesores y controles de calidad. |
| Consumo de agua | Demanda facturada, estadísticas y escenarios de aprovechamiento de agua lluvia. |

**Fuente:** Oficina de Gestión Ambiental de la Sede Bogotá, Universidad Nacional de Colombia. Procesamiento e interpretación académica: SIAMS.

La versión pública emplea resultados derivados y agrupados. Los archivos originales, mediciones individuales, informes, videos y la propuesta hidrogeológica hipotética no forman parte de la distribución pública. El alcance de divulgación de los productos derivados debe respetar la finalidad académica y las condiciones institucionales de uso.

### Cartografía ambiental distrital

| Grupo | Capas interactivas |
|---|---|
| Hidrogeología | Puntos de captación de agua subterránea |
| Red hidrográfica | Corrientes, microcuencas y subcuencas |
| Coberturas | Cobertura de la tierra 2014 |
| Vulnerabilidad ambiental | Disponibilidad hídrica, calidad del agua y degradación del suelo |

Las ocho capas proceden de [Datos Abiertos Bogotá](https://datosabiertos.bogota.gov.co/), con atribución y licencia CC BY 4.0 registrada en sus metadatos. Los mapas de vulnerabilidad corresponden a escenarios con horizonte 2040, no a mediciones actuales. El visor utiliza caché y geometrías simplificadas para acelerar la visualización, conservando las geometrías originales.

Más información: [cartografía distrital](docs/BOGOTA_CARTOGRAFIA_DISTRITAL.md) · [productos estadísticos OGA](docs/BOGOTA_OGA_PUBLICA.md).

## 4. Instalación local

**Requisitos:** Git, Python 3.12 recomendado, navegador moderno y espacio suficiente para los productos cartográficos y satelitales.

La rama de producción prevista es `mejoras-revision-siams`. Para ejecutar los cambios de la versión 1.0 antes de su integración en producción, seleccionar `publicacion-bogota-v1`.

```bash
git clone -b mejoras-revision-siams https://github.com/Ncl-ux/Siams-Leticia-Tumaco.git
cd Siams-Leticia-Tumaco
```

**Windows (PowerShell)**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Linux y macOS**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

**Instalar dependencias y ejecutar**

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
python -m streamlit run app.py
```

Acceder a `http://localhost:8501` o a la dirección indicada en la terminal. Para detener el servidor, usar `Ctrl + C`. El archivo `requirements-lock.txt` registra las versiones del entorno de referencia; para una reproducción controlada, consultar la [guía de operación](docs/SIAMS_1_0_OPERACION.md).

La instalación pública no requiere disponer de las bases originales de la OGA. Mantener desactivado el modo privado `SIAMS_OGA_LOCAL` en cualquier despliegue público.

## 5. Arquitectura del repositorio

```text
Siams-Leticia-Tumaco/
├── app.py                    # Punto de entrada de Streamlit
├── siams/                    # Navegación, análisis, lectores y visualización
├── scripts/                  # Descarga, procesamiento y verificación
├── data/
│   ├── raw/                  # Fuentes originales redistribuibles, cuando existan
│   └── processed/            # Productos estructurados por componente
│       ├── cartografia_bogota/
│       └── oga_publica_bogota/
├── docs/                     # Metodologías, operación y validación
├── tests/                    # Pruebas automatizadas
├── .github/workflows/        # CI y actualización de datos
├── .streamlit/config.toml    # Tema visual
├── requirements.txt
├── requirements-lock.txt
├── CREDITOS.md
└── README.md
```

Los recursos cartográficos, fotografías y animaciones históricas conservan sus carpetas específicas. Los módulos de análisis están separados de los datos para facilitar mantenimiento, pruebas y actualización. Consultar [data/README.md](data/README.md) y [scripts/README.md](scripts/README.md) para los procedimientos históricos de procesamiento.

## 6. Actualización, validación y reproducibilidad

El repositorio incorpora flujos de GitHub Actions para pruebas y actualización semanal de fuentes seleccionadas, entre ellas NASA POWER, CHIRPS, IDEAM e IMERG cuando se dispone de las credenciales necesarias. La ejecución efectiva depende de la configuración del repositorio y de la disponibilidad de cada fuente. GRACE, los estudios institucionales y la cartografía no deben suponerse actualizados por ese mismo proceso.

### Evidencia de validación de la versión 1.0

| Control | Resultado registrado |
|---|---:|
| Pruebas de la rama pública (`617c25b5`) | **694 aprobadas · 0 fallos · 2 advertencias** |
| Pruebas de la rama de investigación (`05bf92b8`) | 703 aprobadas · 0 fallos |
| Rutas públicas auditadas en RC3 | 211/211, sin errores de interfaz |
| Vistas privadas auditadas en RC3 | 48/48, sin errores de interfaz |
| Indicadores de referencia reproducidos en RC3 | 13/13 |

Los controles de RC3 corresponden al commit `3974b9f8` y preceden a la incorporación de la cartografía distrital y la modalidad pública OGA. No constituyen una nueva auditoría integral del despliegue de producción. La evidencia documenta el funcionamiento y la reproducibilidad de resultados seleccionados, no una certificación científica independiente.

Para comprobar la instalación:

```bash
python -m compileall -q app.py siams tests
python -m pytest -q
```

Para actualizar las capas distritales, revisar primero los metadatos y condiciones de uso:

```bash
python scripts/descargar_cartografia_bogota.py --help
```

La actualización de los productos OGA requiere un entorno autorizado, exportación controlada y revisión de los resultados derivados; no se realiza automáticamente en la aplicación pública. No todas las series históricas pueden reconstruirse íntegramente a partir del repositorio.

## 7. Documentación

| Documento | Contenido |
|---|---|
| [SIAMS 1.0](docs/SIAMS_1_0.md) | Índice de la documentación y alcance de RC3 |
| [Operación y arquitectura](docs/SIAMS_1_0_OPERACION.md) | Instalación, mantenimiento, estructura y actualización |
| [Metodología científica](docs/SIAMS_1_0_METODOLOGIA.md) | Ecuaciones, supuestos y criterios de interpretación |
| [Validación](docs/SIAMS_1_0_VALIDACION.md) | Auditorías, pruebas y controles de publicación |
| [Bogotá: productos OGA](docs/BOGOTA_OGA_PUBLICA.md) | Alcance y metodología de los productos agrupados |
| [Bogotá: cartografía distrital](docs/BOGOTA_CARTOGRAFIA_DISTRITAL.md) | Capas, fuentes, metadatos y visualización |
| [Actualización de sedes 2026](docs/actualizacion_sedes_2026.md) | Integración de información territorial y monitoreo |
| [Créditos](CREDITOS.md) | Fuentes y contribuciones |

## 8. Alcance científico y uso responsable

- Las series de IDEAM y NASA POWER corresponden a escalas y métodos distintos; los resultados de tendencia requieren revisar completitud, homogeneidad y autocorrelación, especialmente en la precipitación histórica de Tumaco.
- Las unidades de los productos climáticos, la radiación y los totales de precipitación se deben verificar según sus metadatos; las discrepancias históricas requieren revisión antes de un uso definitivo.
- Las anomalías GWSa de GRACE/GLDAS representan almacenamiento regional, no niveles de pozos ni recarga puntual. La trazabilidad de algunos productos históricos sigue siendo parcial. SWOT conserva sus limitaciones espaciales, temporales y de referencia vertical.
- Los balances iónicos, las facies, los diagramas hidroquímicos y las firmas isotópicas orientan hipótesis. No demuestran por sí solos el origen del agua ni certifican su potabilidad. El IRCA académico no equivale a vigilancia sanitaria oficial.
- Las correlaciones lluvia–nivel no demuestran causalidad ni cuantifican la recarga. Los ajustes de bombeo no establecen un caudal sostenible; los modelos eléctricos no determinan por sí solos la litología o la continuidad de acuíferos.
- La cartografía debe interpretarse con su escala, fecha, referencia espacial y licencia. Las geometrías simplificadas son exclusivamente visuales. Las capas y recursos pesados pueden depender del rendimiento del dispositivo y la conectividad.

### Privacidad y ética

SIAMS reconoce los principios FAIR y CARE para el manejo responsable de información, especialmente en contextos comunitarios e indígenas. No se deben divulgar coordenadas de pozos domésticos, puntos de abastecimiento familiar, datos personales ni documentos de acceso restringido sin autorización. La cartografía de pozos de Leticia requiere revisión específica de divulgación; una advertencia en el README no sustituye una restricción efectiva de acceso. Revisar también los metadatos de fotografías y otros recursos.

Las bases originales de la OGA y los materiales internos se conservan fuera de la distribución pública. No incorporar credenciales, bases privadas, informes internos ni resultados restringidos al historial de Git. Los productos derivados deben revisarse conforme al propósito autorizado y conservar su atribución institucional.

## 9. Citación, licencias y contribuciones

**Citación sugerida del software:**

> Semillero de Investigación en Agua y Modelación Subterránea (SIAMS). (2026). *SIAMS: observatorio hidroambiental, versión 1.0* [Software académico]. Universidad Nacional de Colombia. https://github.com/Ncl-ux/Siams-Leticia-Tumaco

La citación del observatorio no reemplaza las referencias de los datos, publicaciones, imágenes y métodos originales. La licencia de cada fuente externa conserva sus propias condiciones. La formalización de una licencia general del código y de `CITATION.cff` requiere aprobación del equipo; no se declara aquí una licencia abierta para todo el repositorio.

Las contribuciones deben realizarse en ramas de trabajo, documentar sus fuentes y cambios, superar las pruebas correspondientes y presentarse mediante un Pull Request. La integración en producción se realiza sobre `mejoras-revision-siams`. No subir archivos privados o pesados sin revisión previa.

### Próximas líneas de trabajo

La siguiente etapa se orienta a ampliar la cartografía ambiental de los demás territorios, mejorar el rendimiento general, incorporar campañas de monitoreo y avanzar en la validación científica de los análisis y de las hipótesis hidrogeológicas.

---

**SIAMS · Universidad Nacional de Colombia**  
Investigación, monitoreo y modelación de los recursos hídricos.  
*Documentación actualizada el 17 de diciembre de 2026.*
