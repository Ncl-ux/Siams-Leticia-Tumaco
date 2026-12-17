# SIAMS 1.0 — operación y arquitectura

[Índice RC3](SIAMS_1_0.md) · Corte: 17/12/2026.

## 1. Ejecución local

Requisitos: Python 3.12, Git, entorno virtual y los datos correspondientes a la instalación. `requirements.txt` fija las dependencias directas (Streamlit, pandas, Plotly, NumPy, xarray, netCDF4, openpyxl y utilidades PDF/imágenes). Usar las versiones de la rama auditada; no actualizar bibliotecas sin repetir pruebas. El workflow de CI también referencia `requirements-dev.txt`; comprobar que esté presente en el repositorio completo antes de instalarlo.

Desde la raíz del repositorio en PowerShell:

```powershell
# Si ya existe .venv, no volver a crearlo.
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (Test-Path requirements-dev.txt) { python -m pip install -r requirements-dev.txt }
python -m streamlit run app.py --server.address 127.0.0.1
```

Para cerrar, Ctrl+C. Para comprobar la instalación: `python -m pytest -q` (pytest debe estar instalado en el entorno). La ejecución sin información privada mantiene las rutas públicas; los módulos pueden comunicar que un producto no está disponible en lugar de inventar datos.

## 2. Arquitectura lógica

```text
Fuentes originales → descarga / preparación (scripts/)
                   → productos procesados (data/processed/)
                   → lectores y control de calidad (siams/)
                   → motores de análisis (siams/)
                   → app.py + navegación + interfaz Streamlit

OGA institucional → privado/oga_bogota/ → lectores locales → análisis OGA
                  (sin publicación automática, independiente de la ruta pública)
```

| Ruta | Responsabilidad |
|---|---|
| `app.py` | Entrada Streamlit y despacho territorial. |
| `siams/catalogo.py`, `navegacion.py`, `configuracion.py` | Catálogo, navegación y configuración de la aplicación. |
| `siams/estilos.py`, `ui_territorial.py`, `oga_ui.py` | Jerarquía visual, selectores, encabezados y estilos. |
| `siams/estadistica.py`, `tendencias.py`, `homogeneidad_a1.py` | Agregaciones, tendencias y homogeneidad. |
| `siams/grace*.py`, `swot.py`, `precipitacion_satelital*.py` | Lectura, análisis y presentación de productos satelitales. |
| `siams/hidrogeoquimica*.py`, `calidad.py`, `bombeo.py` | Química, diagramas, calidad y ensayos. |
| `siams/oga_*.py` | Carga, selección, análisis y propuesta conceptual de Bogotá, exclusivamente local. |
| `scripts/`, `data/raw/`, `data/processed/` | Descarga, preparación, insumos originales locales y productos procesados. |
| `tests/`, `docs/`, `.github/workflows/` | Regresiones, documentación y automatización. |
| `.streamlit/config.toml` | Acento institucional para temas claro y oscuro. |

## 3. Navegación y cobertura

Seleccionar territorio, grupo y sección. Los grupos del auditor son Inicio, Territorio, Clima y datos, Subsuelo y calidad del agua, Monitoreo y Proyecto. Las rutas concretas dependen del catálogo y de la disponibilidad. Los cambios de ámbito, los radios y los desplegables permiten mostrar únicamente la consulta elegida en los bloques reorganizados. No se deben introducir gráficas o datos ficticios para llenar vistas vacías.

## 4. Fuentes y productos

| Fuente | Uso | Precaución |
|---|---|---|
| IDEAM | Estaciones, precipitación y variables climáticas. | Identificador, unidad, periodo y completitud; no mezclar estaciones sin criterio. |
| NASA POWER | Variables meteorológicas y precipitación. | Producto de grilla; no equivale a observación puntual. |
| CHIRPS v3, IMERG Final V07B | Precipitación satelital / combinada. | Resolución, cobertura y definición temporal propias; contrastar con estaciones. |
| GRACE/GRACE-FO y GLDAS | Anomalías regionales de almacenamiento; GGDI. | Trazabilidad del NetCDF histórico parcial; soporte espacial regional. |
| SWOT / HydroWeb | Observaciones por tramo fluvial. | Las exportaciones históricas no incluyen todas las banderas oficiales. |
| Landsat, Sentinel-2, MapBiomas, DEM y cartografía institucional | Coberturas, secuencias, relieve y contexto. | Revisar fecha, resolución, CRS, licencia y criterios de selección. |
| Registros de campo y laboratorio | Niveles, química, isótopos y ensayos. | Consentimiento, identidad, referencias de medición y trazabilidad. |
| OGA Sede Bogotá | Información institucional del campus. | Resultados estadísticos derivados, finalidad académica y citación obligatoria. |

No existe un único periodo de cobertura para todas las series. Consultar el archivo de origen, metadatos y créditos de cada producto. Referencias complementarias: [fuentes y fotos](LEEME_FUENTES_REALES_Y_FOTOS.md), [actualización de sedes](actualizacion_sedes_2026.md), [Chingaza](CHINGAZA_FASE1.md), [precipitación satelital](../scripts/README_PRECIPITACION_SATELITAL.md).

## 5. Actualización y mantenimiento

`.github/workflows/actualizacion_semanal.yml` define el cron `0 11 * * 1` (lunes 06:00 Colombia, 11:00 UTC) y ejecución manual. Se usa Python 3.12. NASA POWER, CHIRPS e IDEAM se actualizan con `scripts/12_actualizacion_semanal.py`; los productos NASA se regeneran con `scripts/14_nasa_productos_actualizados.py`. IMERG requiere secretos Earthdata y utiliza `scripts/16_actualizar_imerg.py`. Chingaza usa `scripts/21_chingaza_satelital.py` para NASA POWER diario/mensual, CHIRPS e IMERG mensuales. Los pasos opcionales pueden conservar históricos si fallan o faltan credenciales. GRACE/GLDAS y ERA5-Land están desactivados en el workflow revisado. No afirmar que la automatización se ejecuta en RC3 remota: verificar la rama predeterminada, permisos y registros de Actions tras publicación.

Comandos de mantenimiento (consultar `--help` y revisar datos antes de ejecutarlos):

```powershell
python scripts/12_actualizacion_semanal.py --fuentes nasa_power,chirps,ideam
python scripts/16_actualizar_imerg.py --help
python scripts/21_chingaza_satelital.py --help
python scripts/17_auditar_precipitacion_satelital.py --help
```

El workflow usa una lista de productos permitidos para Git, con validaciones adicionales para Chingaza. Revisar fechas nuevas, columnas, unidades, cobertura y diferencias respecto al histórico antes de aceptar regeneraciones. Nunca confundir el éxito de un job con que todas las fuentes estén actualizadas.

## 6. OGA: publicación de resultados derivados

La versión pública utiliza exclusivamente `data/processed/oga_publica_bogota/resumen.json`. No contiene las bases originales ni la propuesta de investigación interna. Ver [productos públicos](BOGOTA_OGA_PUBLICA.md). La atribución a OGA es obligatoria.
