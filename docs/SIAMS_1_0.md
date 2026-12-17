# SIAMS 1.0 — documentación de la versión candidata

**Corte:** 17 de diciembre de 2026 · **Versión evaluada:** `v1.0.0-rc3` · **Commit:** `3974b9f86b3df7a689f8951d54eabb1d1b049e06` · **Rama:** `refactor-siams-v1`.

SIAMS es un observatorio hidroambiental que integra información territorial, hidroclimática, hidrológica e hidrogeológica, con herramientas de consulta, análisis y control de calidad. Su ámbito comprende las siete sedes universitarias Bogotá, Leticia, Tumaco, Medellín, San Andrés, Arauca y La Paz, además de Chingaza como territorio de estudio. La disponibilidad de productos depende del territorio; no todas las herramientas están respaldadas por las mismas fuentes ni periodos.

## Guía de lectura

| Documento | Contenido |
|---|---|
| [Operación y arquitectura](SIAMS_1_0_OPERACION.md) | Instalación, navegación, estructura, fuentes, actualización y seguridad. |
| [Metodología científica](SIAMS_1_0_METODOLOGIA.md) | Ecuaciones, criterios de selección, interpretación y limitaciones. |
| [Validación y publicación](SIAMS_1_0_VALIDACION.md) | Evidencia de pruebas, alcance y lista de liberación. |
| [Documentación previa](../README.md) | Historia, instalación original y enlaces a documentación especializada. |
| [Créditos](../CREDITOS.md) | Atribución de fuentes y contribuciones. |

## Cambios consolidados

- Separación progresiva de navegación, visualización, lectores, estadística, validación y actualización en módulos reutilizables.
- Controles científicos explícitos, trazabilidad de fuentes y diferenciación entre datos observados, calculados e inferidos.
- Integración local de información institucional de Bogotá, con consultas de piezometría, clima, química, isótopos, ensayos hidráulicos, geofísica, suelos y consumo. Las bases originales y los productos de investigación privados no acompañan esta documentación.
- Diseño común para los ocho territorios, navegación adaptada a la jerarquía del contenido y ejecución selectiva de vistas.
- Propuesta hidrogeológica conceptual de Bogotá como hipótesis de investigación independiente, no como modelo validado ni resultado público.

## Estado de la liberación

RC3 es una versión candidata evaluada, no una publicación autorizada de SIAMS 1.0. La evaluación funcional y la reproducción de indicadores seleccionados son favorables; no constituyen certificación científica, de seguridad, accesibilidad o de potabilidad. El despliegue definitivo requiere revisión institucional, verificación de derechos y datos divulgables y confirmación de la infraestructura remota.

Esta documentación complementa los archivos existentes; no sustituye los procedimientos originales ni modifica el programa. Los resultados específicos de la OGA se gestionan en un informe interno separado. No incorporar dicho informe ni los archivos de auditoría con resultados privados al repositorio sin autorización.
