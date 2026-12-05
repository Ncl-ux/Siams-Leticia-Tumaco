"""Panel de diagnóstico de archivos para el modo de desarrollo de SIAMS."""
from pathlib import Path

import streamlit as st

from .utilidades import CARPETA_PROYECTO, CARPETA_DATOS_HIDRO, resolver_subcarpeta
from .mapas_datos import CARPETA_MAPAS, CARPETA_MAPAS_QGIS
from .swot import CARPETAS_BUSQUEDA_MAPAS, CARPETA_GIFS, CARPETA_TARJETAS_SWOT
from .landsat import CARPETA_LANDSAT, inventario_landsat
from .mapbiomas import CARPETA_COBERTURAS, COBERTURAS_POR_TERRITORIO
from .grace import ARCHIVO_GWS
from .sentinel import carpeta_sentinel_territorio, buscar_animaciones_sentinel


def mostrar_diagnostico_archivos(territorio: str, nombre_script: str) -> None:
    """Muestra el inventario local de productos sin modificar archivos."""
    with st.sidebar.expander("Diagnóstico de archivos", expanded=False):
        st.write(f"**Script:** `{nombre_script}`")
        st.write(f"**Carpeta de mapas temáticos:** `{CARPETA_MAPAS}`")
        st.write(f"**Raíz del proyecto:** `{CARPETA_PROYECTO}`")
        st.write(f"**Carpeta Excel:** `{CARPETA_DATOS_HIDRO}`")
        st.write(f"**Carpeta PDF QGIS:** `{CARPETA_MAPAS_QGIS}`")
        excel_detectados = sorted(
            archivo.name for archivo in CARPETA_DATOS_HIDRO.glob("*")
            if archivo.is_file() and archivo.suffix.casefold() == ".xlsx"
            and not archivo.name.startswith("~$")
        )
        st.write(f"**Excel detectados en {CARPETA_DATOS_HIDRO.name}:**")
        st.code("\n".join(excel_detectados) if excel_detectados else "Ningún Excel detectado", language=None)
        archivos_detectados = set()
        for carpeta_revision in CARPETAS_BUSQUEDA_MAPAS:
            if carpeta_revision.is_dir():
                for archivo in carpeta_revision.iterdir():
                    if archivo.is_file() and archivo.suffix.casefold() in {".png", ".jpg", ".jpeg", ".webp", ".pdf"}:
                        archivos_detectados.add(str(archivo.relative_to(CARPETA_PROYECTO)))
        st.write("**Mapas detectados:**")
        st.code("\n".join(sorted(archivos_detectados)) if archivos_detectados else "Ningún mapa detectado", language=None)
        st.write(f"**Carpeta Landsat:** `{CARPETA_LANDSAT}`")
        landsat_inv = inventario_landsat(territorio)
        st.write("**Landsat detectado para la sede:**")
        st.code(
            "\n".join([p.name for p in landsat_inv["gifs"]] +
                      [p.name for p in (landsat_inv["areas"], landsat_inv["control"]) if p is not None])
            or "Ningún archivo Landsat detectado",
            language=None,
        )
        st.write(f"**Carpeta de coberturas:** `{CARPETA_COBERTURAS}`")
        csv_detectados = []
        carpeta_tablas_mapbiomas = CARPETA_PROYECTO / "data/processed/mapbiomas"
        for config_cob in COBERTURAS_POR_TERRITORIO.values():
            carpeta_cob = resolver_subcarpeta(carpeta_tablas_mapbiomas, config_cob["carpeta"])
            if not carpeta_cob.is_dir():
                carpeta_cob = resolver_subcarpeta(CARPETA_COBERTURAS, config_cob["carpeta"])
            if carpeta_cob.is_dir():
                csv_detectados.extend(str(p.relative_to(CARPETA_PROYECTO)) for p in carpeta_cob.iterdir() if p.is_file() and p.suffix.casefold() == ".csv")
        st.code("\n".join(sorted(csv_detectados)) if csv_detectados else "Ningún CSV de coberturas detectado", language=None)
        gifs_detectados = []
        if CARPETA_GIFS.exists() and CARPETA_GIFS.is_dir():
            gifs_detectados = sorted(
                archivo.name for archivo in CARPETA_GIFS.iterdir()
                if archivo.is_file() and archivo.suffix.casefold() == ".gif"
            )
        st.write(f"**Carpeta GIF:** `{CARPETA_GIFS}`")
        st.write("**GIF SWOT detectados:**")
        st.code("\n".join(gifs_detectados) if gifs_detectados else "Ningún GIF detectado", language=None)

        tarjetas_detectadas = []
        if CARPETA_TARJETAS_SWOT.exists() and CARPETA_TARJETAS_SWOT.is_dir():
            tarjetas_detectadas = sorted(
                archivo.name for archivo in CARPETA_TARJETAS_SWOT.iterdir()
                if archivo.is_file() and archivo.suffix.casefold() in {".png", ".jpg", ".jpeg", ".webp"}
            )
        st.write(f"**Carpeta tarjetas SWOT:** `{CARPETA_TARJETAS_SWOT}`")
        st.write("**Tarjetas SWOT detectadas:**")
        st.code(
            "\n".join(tarjetas_detectadas) if tarjetas_detectadas else "Ninguna tarjeta SWOT detectada",
            language=None,
        )
        st.write(f"**NetCDF GWSa:** `{Path(ARCHIVO_GWS).name if ARCHIVO_GWS else 'No encontrado'}`")
        st.write(f"**Carpeta Sentinel:** `{carpeta_sentinel_territorio(territorio)}`")
        archivos_sentinel_detectados = buscar_animaciones_sentinel(territorio)
        lista_sentinel = [
            f"{anio} · {tipo}: {ruta.name}"
            for anio, grupo in sorted(archivos_sentinel_detectados.items(), reverse=True)
            for tipo, ruta in sorted(grupo.items())
        ]
        st.code("\n".join(lista_sentinel) if lista_sentinel else "Ningún GIF Sentinel detectado", language=None)
