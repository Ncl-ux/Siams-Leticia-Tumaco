# SIAMS 1.0 — metodología científica y límites

[Índice RC3](SIAMS_1_0.md) · Síntesis del código y notas metodológicas existentes; no reemplaza los informes de origen ni constituye validación científica independiente.

## 1. Hidroclimatología, series y tendencias

- Trabajar por fuente, estación, variable, unidad y frecuencia. Un cero válido no es un dato faltante. El perfil explícito de agregación anual exige 365/366 días o 12 meses únicos, o un valor anual previamente validado; no reescala precipitación parcial. Las medias mensuales climáticas se ponderan por días del mes. El perfil histórico (75 % de la mediana de conteos) se conserva para reproducibilidad y no garantiza años completos.
- Mann–Kendall: S = Σ(i<j) signo(xj−xi); varianza con corrección por empates, Z con corrección de continuidad y p bilateral. Sen: mediana de (xj−xi)/(tj−ti), con unidad por tiempo real. Hamed–Rao: ajuste de varianza por autocorrelación de rangos de la serie detrendida; el perfil de UI exige al menos diez años consecutivos y limita inicialmente a tres rezagos. No sustituir una varianza inválida por el MK simple ni comprimir huecos. La significancia no prueba causalidad.
- Pettitt y SNHT son pruebas de cambio/homogeneidad, no identifican su causa. Pettitt usa rangos medios; SNHT anual usa desviación muestral y simulación normal independiente. No asignar fecha precisa de ruptura dentro de un hueco ni reportar SNHT de una serie constante como cambio real.
- Contraste de fuentes: comparar pares de igual fecha, unidad y agregación. El motor KGE distingue 2009 (razón de desviaciones) y 2012 (razón de coeficientes de variación); no comparar valores sin indicar versión, número de pares y controles. KGE no garantiza ausencia de sesgo local ni independencia.

Detalle: [tendencias R10.3E](R10_3E_TENDENCIAS.md), [homogeneidad R10.3F](R10_3F_HOMOGENEIDAD.md). Referencias documentadas: WMO-No. 1203 y 1245, Pettitt (1979), Alexandersson (1986), Hamed y Rao (1998).

## 2. Productos satelitales y cartográficos

- GRACE: GWSa es anomalía de espesor equivalente de agua (cm), no profundidad, recarga puntual ni volumen sin soporte espacial. La metodología de referencia resta a TWSa componentes terrestres GLDAS (humedad, nieve y dosel); no consta la combinación exacta de productos ni periodo base del NetCDF recibido, y no se resta explícitamente toda el agua superficial. Malla remuestreada no equivale a resolución física. GGDI implementado: GSD = GWSa − media del mes calendario; GGDI = GSD / desviación estándar de GSD, adimensional. No confundir con un índice P−ETP. Detalle: [metadatos CF](A4_GRACE_CF_METODOLOGIA.md), [trazabilidad](A5_GRACE_TRAZABILIDAD.md). Referencia: Romero y Piña (2025), doi:10.1016/j.ejrh.2025.102756.
- SWOT: observar por reach_id, fecha y unidad; preservar elevaciones originales y referencia vertical disponible; no mezclar con cotas de pozo sin homologar. Las alertas por saltos son exploratorias, no banderas RiverSP. Existe procedimiento para regenerar un Excel desde exportaciones HydroWeb cuando se conservan los originales: [evidencia A5](A5_EVIDENCIA_EXCEL_REPRODUCIBLE.md). No acredita reproducibilidad de todas las fuentes.
- Cartografía: distinguir CRS, resolución, fechas, cobertura y método de remuestreo; una imagen o mapa no demuestra causalidad ni cambios sin control temporal. Landsat/Sentinel/MapBiomas se interpretan según sus metadatos.

## 3. Hidrogeoquímica e isótopos

Conversión de mg/L a meq/L mediante masa molar y valencia; error de balance parcial = 100(Σ cationes − Σ aniones)/(Σ cationes + Σ aniones). Piper usa proporciones equivalentes; Stiff usa escala horizontal común. En la base histórica Na y K medidos se priorizan, el cierre por diferencia solo es exploratorio si ambos faltan y es físicamente posible; si falta uno no se inventa. La procedencia del Na+K acompaña los resultados. La variante Gibbs usa razones molares (Na+K)/(Na+K+Ca) y Cl/(Cl+HCO3); SDT aproximados como ST−SST cuando corresponde. Las envolventes históricas no verificadas permanecen desactivadas. Ver [R10.3A/B](R10_3_HIDROGEOQUIMICA.md).

IRCA académico: puntaje de características incumplidas / puntaje evaluable × 100; informar cobertura y censura. No sustituye certificación de potabilidad, vigilancia oficial ni el ICA de aguas superficiales. No se identificó un motor ICA general en el inventario revisado. Ver [R10.3C](R10_3C_IRCA_ICA.md) y Resolución 2115 de 2007 como referencia del método implementado (no dictamen legal vigente).

Isótopos: δ18O y δ2H, exceso d = δ2H−8δ18O; línea meteórica global condicionada a confirmar escala VSMOW. No inferir edad, altitud de recarga o proporciones de mezcla sin extremos y precisión analítica. Comparar campañas coincidentes y no combinar laboratorios sin comprobar metadatos.

## 4. Análisis locales OGA (resumen de métodos, sin resultados privados)

| Módulo | Método | Condición de interpretación |
|---|---|---|
| A01 piezometría | Mediana diaria, cobertura calendario, P10/P90 con ≥10 días, comparación interanual de días equivalentes, tamizaje de similitud. | Profundidad no es carga; no mapear gradientes sin datum, filtros y niveles estáticos sincronizados. |
| A02 lluvia y niveles | Respuesta d(t−1)−d(t); lluvia antecedente y rezagos 0–30 días; Pearson y Spearman sobre intersección de días, ≥30 pares. | LIATER como indicador 0/1 con 96 franjas de 15 min; no sumar mm sin confirmar semántica. Correlación no es recarga ni tiempo de tránsito. |
| A03 facies e isótopos | Na/K reportados, balance parcial con censura 0, LD/2 y LD, dominancia >50 %, tolerancia inicial 10 %. | Tres escenarios discretos no son intervalo de confianza; no certificar identidad, potabilidad ni origen. |
| A04 hidráulica | s=BQ+CQ²; regresión de s/Q vs Q; eficiencia = BQ/s_modelo; recuperación Theis T=2,303Q/(4πm). | Q en m³/d para B y C en d/m² y d²/m⁵. Ventanas de recuperación explícitas; supuestos del método, caudal, cronología y tendencia natural por comprobar. No estimar rendimiento sostenible. |
| A05 geofísica | Modelo exploratorio de dos capas, Schlumberger simétrico y MN finito; minimización logarítmica; sensibilidad por malla. | Resistividad no identifica litología única. Criterios exploratorios: error ≤15 %, solapes max/min ≤1,25, mejora ≥20 % y sensibilidad sin tocar límites. No equivale a inversión multicapa ni sección 3D. |
| A06 demanda | Facturación por periodo original, comparación de ventanas iguales; V=P·A·C/1000 (P mm, A m², V m³); balance diario de tanque. | No sumar medidores solapados, no prorratear bimestres sin fundamento; captación potencial no es ahorro garantizado. |

Referencias técnicas documentadas: Healy y Cook (2002), USGS publicación 70025073 (WTF); USGS OFR 02-197 (ensayos de bombeo); EPA Electrical Resistivity y CLU-IN Resistivity Methods; USGS Circular 1217 (monitoreo). WTF requiere rendimiento específico y ascenso atribuible a recarga sobre curva de recesión; no se calcula a partir de correlaciones. Los módulos `siams/oga_analisis_*.py` contienen la implementación. Ver [productos públicos](BOGOTA_OGA_PUBLICA.md). Las bases y notas internas no forman parte de esta distribución.

## 5. Ensayos históricos y alcance de la evidencia

Los informes de bombeo de Arauca y La Paz se presentan como transcripciones trazables con observaciones pendientes; no se han reestimado sin series de origen. Ver [R10.3D](R10_3D_BOMBEO.md). La reproducción numérica de indicadores prueba consistencia con RC3, no que todos los modelos o datos sean científicamente correctos. Las hipótesis requieren validación independiente y nueva evidencia cuando corresponda.
