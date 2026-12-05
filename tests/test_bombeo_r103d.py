import numpy as np
import pandas as pd
import pytest

from siams.bombeo import (columnas_faltantes_bombeo, metrica_reportada, preparar_bombeo,
                          transmisividades_graficables)


def fila(**kwargs):
    base = dict(sede="Arauca", parametro="transmisividad", valor=40, unidad="m²/d",
                metodo="reportado", fecha_prueba="2025", pagina_pdf=7,
                cita="cita sintética", observacion=None, fuente="informe sintético")
    return {**base, **kwargs}


def test_no_modifica_transcripcion():
    original = pd.DataFrame([fila(observacion="Método no estándar"), fila(valor=294)])
    antes = original.copy(deep=True)
    salida = preparar_bombeo(original)
    pd.testing.assert_frame_equal(original, antes)
    pd.testing.assert_frame_equal(salida[original.columns], antes)
    assert list(salida.estado_revision) == ["Reportado con observación", "Reportado; no validado"]


@pytest.mark.parametrize("cambio,estado", [
    ({"valor": np.inf}, "Valor o unidad no evaluable"),
    ({"valor": "no medido"}, "Valor o unidad no evaluable"),
    ({"unidad": " "}, "Valor o unidad no evaluable"),
    ({"cita": None}, "Trazabilidad incompleta"),
    ({"pagina_pdf": ""}, "Trazabilidad incompleta"),
])
def test_estado(cambio, estado):
    assert preparar_bombeo(pd.DataFrame([fila(**cambio)])).estado_revision.iloc[0] == estado


def test_metrica_no_selecciona_primero_ni_oculta_observacion():
    par = "abatimiento"
    d = pd.DataFrame([fila(parametro=par, valor=.32, unidad="m")])
    assert metrica_reportada(d, par) == "0.32 m"
    assert metrica_reportada(pd.concat([d, d]), par) is None
    assert metrica_reportada(d.assign(observacion="cuestionado"), par) is None
    assert metrica_reportada(d.assign(valor=-.32), par) is None
    assert metrica_reportada(d.assign(fuente=None), par) is None


def test_transmisividades_unidades_y_trazabilidad():
    d = preparar_bombeo(pd.DataFrame([fila(), fila(valor="294", unidad="m2/día", observacion="dispersión"),
        fila(valor=1, unidad="m2/s"), fila(valor=-1), fila(valor=np.inf), fila(valor=0),
        fila(valor=50, cita=None), fila(parametro="abatimiento")]))
    t = transmisividades_graficables(d)
    assert t.valor.tolist() == [40, 294]
    assert t.observacion.iloc[1] == "dispersión"
    assert len(d) == 8


def test_entrada_vacia_y_columnas():
    d = pd.DataFrame([fila()]).iloc[:0]
    assert transmisividades_graficables(preparar_bombeo(d)).empty
    assert columnas_faltantes_bombeo(d.drop(columns="cita")) == ["cita"]
    with pytest.raises(ValueError, match="cita"):
        preparar_bombeo(d.drop(columns="cita"))
