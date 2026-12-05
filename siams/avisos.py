"""Notas informativas compartidas: no sustituyen las alertas científicas."""

NOTA_LANDSAT_TRAZABILIDAD = 'Las animaciones históricas sin trazabilidad no se muestran. No se eliminan del disco ni de Git automáticamente.'

NOTA_GGDI = 'Interpretación del prototipo: se usa el signo del GGDI para distinguir condiciones por encima o por debajo de la referencia mensual. No se agregan categorías arbitrarias de severidad que no estén definidas en la metodología utilizada.'

NOTA_MONITOREO = 'Esta sección corresponde al monitoreo con sondas o niveles medidos en campo. Cuando no existan series validadas, no se publican gráficas demostrativas. El producto satelital GWSa se consulta por separado en Subsuelo y calidad del agua.'

NOTA_COMPARADOR = 'Las diferencias observadas no deben interpretarse únicamente como diferencias climáticas. También influyen la fuente de datos, el periodo de análisis y la escala espacial de cada producto.'

NOTAS_INFORMATIVAS = frozenset({
    NOTA_LANDSAT_TRAZABILIDAD,
    NOTA_GGDI,
    NOTA_MONITOREO,
    NOTA_COMPARADOR,
})
