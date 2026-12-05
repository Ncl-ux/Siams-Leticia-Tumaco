"""Estadística de tendencias y homogeneidad para series anuales.

Funciones movidas desde ``app.py`` (``mann_kendall``, ``pendiente_sen`` y
``agregar_serie_anual``) sin cambiar su comportamiento, más pruebas nuevas:

* ``mann_kendall_hamed_rao``: Mann-Kendall con varianza corregida por
  autocorrelación (Hamed y Ramachandra Rao, 1998).
* ``prueba_pettitt``: punto de cambio no paramétrico (Pettitt, 1979).
* ``prueba_snht``: Standard Normal Homogeneity Test (Alexandersson, 1986),
  con valor p por Monte Carlo y semilla fija para que sea reproducible.
* ``evaluar_homogeneidad``: resumen de ambas pruebas.

Solo se usa NumPy y pandas (sin dependencias extra).
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Agregación anual
# ---------------------------------------------------------------------------

def agregar_serie_anual(serie: pd.DataFrame, agregacion: str, *, frecuencia: str | None = None) -> pd.DataFrame:
    """Agrega una serie a escala anual y elimina años claramente incompletos.

    ``serie`` debe tener columnas ``Fecha`` y ``Valor``. Un año se conserva si
    tiene al menos el 75 % del número típico (mediana) de observaciones por año,
    lo que sirve tanto para datos diarios (~365) como mensuales (~12).
    ``agregacion`` es ``"sum"`` (p. ej. lluvia, mm/año) o cualquier otro valor
    para el promedio (p. ej. temperatura, °C).

    Si se declara frecuencia (diaria, mensual, anual), se aplica el perfil
    de calendario completo. Sin frecuencia se conserva el perfil histórico
    para reproducir informes anteriores; sus sumas no garantizan completitud.
    """
    if frecuencia is not None:
        return agregar_anual_completo(serie, agregacion, frecuencia)
    df = serie[["Fecha", "Valor"]].copy().dropna()
    df["Fecha"] = pd.to_datetime(df["Fecha"], errors="coerce")
    df["Valor"] = pd.to_numeric(df["Valor"], errors="coerce")
    df = df.dropna(subset=["Fecha", "Valor"])
    df = df[np.isfinite(df["Valor"])]
    if df.empty:
        return pd.DataFrame(columns=["Año", "Valor", "N"])

    df["Año"] = df["Fecha"].dt.year
    conteos = df.groupby("Año")["Valor"].count()
    if conteos.empty:
        return pd.DataFrame(columns=["Año", "Valor", "N"])

    positivos = conteos[conteos > 0]
    esperado = float(positivos.median()) if not positivos.empty else 1.0
    umbral = max(1.0, 0.75 * esperado)
    anios_validos = conteos[conteos >= umbral].index
    df = df[df["Año"].isin(anios_validos)]

    if agregacion == "sum":
        valores = df.groupby("Año")["Valor"].sum(min_count=1)
    else:
        valores = df.groupby("Año")["Valor"].mean()
    n = df.groupby("Año")["Valor"].count()

    salida = pd.DataFrame({"Año": valores.index.astype(int), "Valor": valores.values, "N": n.values})
    return salida.dropna(subset=["Valor"]).sort_values("Año").reset_index(drop=True)


def frecuencia_climatica(paquete):
    """Frecuencia declarada por el origen, nunca por la densidad de datos."""
    if paquete.get("fuente") == "IDEAM · exploratorio":
        return "anual"  # Bogotá: años completos ya verificados por el lector.
    if paquete.get("fuente") not in {"IDEAM", "NASA POWER"}:
        return None  # GRACE conserva el perfil previo.
    hoja = str(paquete.get("hoja", "")).casefold()
    for tokens, frecuencia in ((("diari", "daily"), "diaria"), (("mensual", "monthly"), "mensual"), (("anual", "annual"), "anual")):
        if any(t in hoja for t in tokens):
            return frecuencia
    return None


def agregar_anual_completo(serie: pd.DataFrame, agregacion: str, frecuencia: str) -> pd.DataFrame:
    """Perfil conservador: calendario completo, sin imputar ni escalar totales.

    Mensual presupone valores de meses completos validados por la fuente;
    anual presupone agregados completos previamente validados. Para medias
    mensuales climáticas se pondera por días del mes, incluidos bisiestos.
    """
    if frecuencia not in {"diaria", "mensual", "anual"} or agregacion not in {"sum", "mean"}:
        raise ValueError("Frecuencia o agregación desconocida.")
    df = serie[["Fecha", "Valor"]].copy()
    df["Fecha"] = pd.to_datetime(df["Fecha"], errors="coerce")
    df["Valor"] = pd.to_numeric(df["Valor"], errors="coerce")
    df = df.dropna(subset=["Fecha"])
    periodo = {"diaria": "D", "mensual": "M", "anual": "Y"}[frecuencia]
    df["Periodo"] = df.Fecha.dt.to_period(periodo)
    if df.Periodo.duplicated().any():
        raise ValueError("Periodos duplicados: verificar la frecuencia y la fuente antes de agregar.")
    df = df[np.isfinite(df.Valor)]
    if agregacion == "sum":  # el perfil climático usa sum exclusivamente para lluvia
        df = df[df.Valor >= 0]
    filas = []
    for anio, g in df.groupby(df.Fecha.dt.year):
        esperado = (366 if pd.Timestamp(int(anio), 1, 1).is_leap_year else 365) if frecuencia == "diaria" else (12 if frecuencia == "mensual" else 1)
        if len(g) != esperado:
            continue
        if agregacion == "sum":
            valor = g.Valor.sum()
        elif frecuencia == "mensual":
            valor = np.average(g.Valor, weights=g.Fecha.dt.days_in_month)
        else:
            valor = g.Valor.mean()
        filas.append((int(anio), float(valor), int(esperado)))
    return pd.DataFrame(filas, columns=["Año", "Valor", "N"])


# ---------------------------------------------------------------------------
# Mann-Kendall y pendiente de Sen
# ---------------------------------------------------------------------------

def _estadistico_s(y: np.ndarray) -> int:
    s = 0
    for i in range(len(y) - 1):
        s += int(np.sign(y[i + 1:] - y[i]).sum())
    return s


def _varianza_s(y: np.ndarray) -> float:
    n = len(y)
    _, conteos = np.unique(y, return_counts=True)
    empates = conteos[conteos > 1]
    return float(
        n * (n - 1) * (2 * n + 5) - np.sum(empates * (empates - 1) * (2 * empates + 5))
    ) / 18.0


def _z_desde_s(s: float, var_s: float) -> float:
    if var_s <= 0:
        return 0.0
    if s > 0:
        return (s - 1) / math.sqrt(var_s)
    if s < 0:
        return (s + 1) / math.sqrt(var_s)
    return 0.0


def _p_bilateral(z: float) -> float:
    # erfc entrega directamente la probabilidad bilateral de una normal estándar.
    return math.erfc(abs(z) / math.sqrt(2.0))


def _texto_tendencia(significativa: bool, tau: float) -> str:
    if significativa and tau > 0:
        return "Creciente significativa"
    if significativa and tau < 0:
        return "Decreciente significativa"
    return "Sin tendencia significativa"


def mann_kendall(valores, alpha: float = 0.05) -> dict:
    """Prueba Mann-Kendall bilateral con corrección por empates."""
    y = np.asarray(valores, dtype=float)
    y = y[np.isfinite(y)]
    n = len(y)
    if n < 5:
        raise ValueError("Mann-Kendall requiere al menos 5 observaciones válidas.")

    s = _estadistico_s(y)
    var_s = _varianza_s(y)
    z = _z_desde_s(s, var_s)
    p = _p_bilateral(z)
    tau = s / (0.5 * n * (n - 1))
    significativa = p < alpha

    return {
        "n": n,
        "S": float(s),
        "var_S": float(var_s),
        "Z": float(z),
        "p": float(p),
        "tau": float(tau),
        "significativa": bool(significativa),
        "tendencia": _texto_tendencia(significativa, tau),
        "alpha": float(alpha),
    }


def pendiente_sen(anios, valores) -> dict:
    """Pendiente de Sen y ordenada robusta para una serie anual."""
    x = np.asarray(anios, dtype=float)
    y = np.asarray(valores, dtype=float)
    mascara = np.isfinite(x) & np.isfinite(y)
    x, y = x[mascara], y[mascara]
    if len(y) < 2:
        return {"pendiente": float("nan"), "intercepto": float("nan")}

    pendientes = []
    for i in range(len(y) - 1):
        dx = x[i + 1:] - x[i]
        validos = dx != 0
        if validos.any():
            pendientes.extend(((y[i + 1:][validos] - y[i]) / dx[validos]).tolist())

    if not pendientes:
        return {"pendiente": float("nan"), "intercepto": float("nan")}
    pendiente = float(np.median(pendientes))
    intercepto = float(np.median(y - pendiente * x))
    return {"pendiente": pendiente, "intercepto": intercepto}


def _rangos_promedio(y: np.ndarray) -> np.ndarray:
    return pd.Series(y).rank(method="average").to_numpy(dtype=float)


def mann_kendall_hamed_rao(valores, alpha: float = 0.05, alpha_acf: float = 0.05,
                           *, anios=None, max_lags: int | None = None) -> dict:
    """Aproximación de Hamed–Rao (1998), con suma de autocorrelaciones con signo.

    El perfil anual exige al menos 10 años enteros, ordenados y consecutivos.
    Sin años explícitos se supone una serie regular (mínimo histórico: 5 datos).
    max_lags=None conserva todos los rezagos con peso no nulo; la UI usa 3.
    Si la varianza corregida no es positiva, no se informa una prueba válida.
    """
    if not (0 < alpha < 1 and 0 < alpha_acf < 1):
        raise ValueError("Los niveles alfa deben estar entre 0 y 1.")
    if max_lags is not None and (not isinstance(max_lags, (int, np.integer)) or max_lags < 1):
        raise ValueError("max_lags debe ser un entero positivo o None.")
    y = np.asarray(valores, dtype=float)
    x = np.arange(1, y.size + 1, dtype=float) if anios is None else np.asarray(anios, dtype=float)
    if y.ndim != 1 or x.shape != y.shape:
        raise ValueError("Se requieren vectores de años y valores de igual longitud.")
    validos = np.isfinite(x) & np.isfinite(y)
    x, y = x[validos], y[validos]
    n = len(y)
    nan = float("nan")
    base = {"disponible": False, "motivo": "", "n": n, "p": nan,
            "tendencia": "No evaluable", "significativa": None,
            "lag1": nan, "lags_significativos": [], "factor_varianza": nan,
            "factor_n_n_efectivo": nan, "var_S": nan, "Z": nan,
            "metodo": "Hamed y Rao (1998), corrección con signo", "alpha": alpha,
            "alpha_acf": alpha_acf, "max_lags": 0, "umbral_acf": nan}
    minimo = 10 if anios is not None else 5
    if n < minimo:
        if anios is None:
            raise ValueError("Mann-Kendall requiere al menos 5 observaciones válidas.")
        return {**base, "motivo": "Se requieren al menos 10 años válidos para esta corrección exploratoria."}
    if np.any(x != np.floor(x)) or np.any(np.diff(x) != 1):
        return {**base, "motivo": "Hay años faltantes, repetidos, no enteros o desordenados; se requieren pasos consecutivos."}
    original = mann_kendall(y, alpha=alpha)
    base.update(S=original["S"], tau=original["tau"], var_S_original=original["var_S"])
    if original["var_S"] <= 0:
        return {**base, "motivo": "La serie no presenta variabilidad suficiente para evaluar la tendencia."}
    # Índices 1..n equivalentes a los años consecutivos, sin restar épocas grandes.
    t = np.arange(1, n + 1, dtype=float)
    sen = pendiente_sen(t, y)["pendiente"]
    residuo = y - sen * t
    if not np.isfinite(residuo).all():
        return {**base, "motivo": "No fue posible eliminar la tendencia de Sen."}
    rangos = _rangos_promedio(residuo)
    r = rangos - rangos.mean()
    # Evitar autocorrelación espuria por redondeo en series perfectamente lineales.
    tolerancia = 8 * np.finfo(float).eps * max(float(np.max(np.abs(y))), float(np.max(np.abs(sen*t))))
    denominador = float(np.sum(r ** 2)) if np.ptp(residuo) > tolerancia else 0.0
    limite = _z_critico(alpha_acf) / math.sqrt(n)
    numero_lags = min(n - 3, max_lags if max_lags is not None else n - 3)
    acf, lags, suma = {}, [], 0.0
    for k in range(1, numero_lags + 1):
        rho = float(np.sum(r[:-k] * r[k:]) / denominador) if denominador > 0 else 0.0
        acf[k] = rho
        if abs(rho) > limite:
            lags.append(k)
            suma += (n-k) * (n-k-1) * (n-k-2) * rho
    factor = 1.0 + 2.0 / (n * (n-1) * (n-2)) * suma
    base.update(lag1=acf.get(1, nan), lags_significativos=lags, max_lags=numero_lags,
                umbral_acf=limite, factor_varianza=float(factor), factor_n_n_efectivo=float(factor))
    var_corr = original["var_S"] * factor
    if not np.isfinite(var_corr) or var_corr <= 0:
        return {**base, "motivo": "La corrección produjo una varianza no positiva o no finita; no se sustituye por MK original."}
    z = _z_desde_s(original["S"], var_corr)
    p = _p_bilateral(z)
    significativa = p < alpha
    return {**base, "disponible": True, "var_S": float(var_corr), "Z": float(z), "p": float(p),
            "significativa": bool(significativa), "tendencia": _texto_tendencia(significativa, original["tau"])}


def _z_critico(alpha: float) -> float:
    """Cuantil bilateral de la normal estándar por bisección (sin SciPy)."""
    objetivo = alpha
    bajo, alto = 0.0, 10.0
    for _ in range(100):
        medio = (bajo + alto) / 2
        if _p_bilateral(medio) > objetivo:
            bajo = medio
        else:
            alto = medio
    return (bajo + alto) / 2


# ---------------------------------------------------------------------------
# Homogeneidad
# ---------------------------------------------------------------------------

def prueba_pettitt(valores, alpha: float = 0.05) -> dict:
    """Prueba de Pettitt (1979) para un punto de cambio en la mediana.

    Devuelve ``indice`` = posición (base 0) del último dato ANTES del cambio,
    ``K`` y el valor p aproximado p ≈ 2·exp(-6K²/(n³+n²)).
    Si K=0 no existe un corte distinguible; el índice es None.
    """
    y = np.asarray(valores, dtype=float)
    y = y[np.isfinite(y)]
    n = len(y)
    if n < 5:
        raise ValueError("Pettitt requiere al menos 5 observaciones válidas.")
    # U_t = 2*sum(rangos[:t]) - t*(n+1); los rangos medios resuelven empates.
    u = 2 * np.cumsum(_rangos_promedio(y))[:-1] - np.arange(1, n) * (n + 1)
    indice = int(np.argmax(np.abs(u)))
    k = float(abs(u[indice]))
    p = float(min(1.0, 2.0 * math.exp(-6.0 * k ** 2 / (n ** 3 + n ** 2))))
    if k == 0:
        return {"n": n, "K": k, "indice": None, "p": p, "significativa": False,
                "media_antes": float("nan"), "media_despues": float("nan")}
    return {
        "n": n,
        "K": k,
        "indice": indice,
        "p": p,
        "significativa": bool(p < alpha),
        "media_antes": float(np.mean(y[: indice + 1])),
        "media_despues": float(np.mean(y[indice + 1:])),
    }


def _snht_t(y: np.ndarray) -> tuple[float, int]:
    n = len(y)
    sd = np.std(y, ddof=1)
    if sd == 0 or not np.isfinite(sd):
        return 0.0, 0
    z = (y - y.mean()) / sd
    k = np.arange(1, n)
    acumulado = np.cumsum(z)[:-1]
    t = acumulado**2 / k + (z.sum() - acumulado)**2 / (n - k)
    i = int(np.argmax(t))
    return float(t[i]), i  # i = índice del último dato antes del cambio


def prueba_snht(valores, alpha: float = 0.05, simulaciones: int = 2000, semilla: int = 20261010) -> dict:
    """Standard Normal Homogeneity Test (Alexandersson, 1986), un solo cambio.

    El valor p se estima por Monte Carlo con series normales independientes
    del mismo tamaño (semilla fija: el resultado es reproducible).
    Una serie constante no se puede estandarizar; el resultado es indefinido.
    """
    y = np.asarray(valores, dtype=float)
    y = y[np.isfinite(y)]
    n = len(y)
    if n < 5:
        raise ValueError("SNHT requiere al menos 5 observaciones válidas.")
    if not isinstance(simulaciones, (int, np.integer)) or simulaciones < 1:
        raise ValueError("Se requiere al menos una simulación entera.")
    if np.ptp(y) == 0:
        return {"n": n, "T0": float("nan"), "indice": None, "p": float("nan"),
                "significativa": None, "media_antes": float("nan"), "media_despues": float("nan")}
    t0, indice = _snht_t(y)
    rng = np.random.default_rng(semilla)
    mayores = 0
    for _ in range(simulaciones):
        ts, _ = _snht_t(rng.standard_normal(n))
        if ts >= t0:
            mayores += 1
    p = (mayores + 1) / (simulaciones + 1)
    return {
        "n": n,
        "T0": t0,
        "indice": indice,
        "p": float(p),
        "significativa": bool(p < alpha),
        "media_antes": float(np.mean(y[: indice + 1])),
        "media_despues": float(np.mean(y[indice + 1:])),
    }


def evaluar_homogeneidad(anios, valores, alpha: float = 0.05) -> dict:
    """Aplica Pettitt y SNHT a una serie anual y resume el resultado.

    ``anio_cambio`` es el PRIMER año del segundo segmento según Pettitt.
    Una prueba significativa no prueba por sí sola que la serie esté mal: una
    tendencia real también puede producir un punto de cambio. Debe
    contrastarse con la historia de la estación y con estaciones vecinas.
    """
    x = np.asarray(anios, dtype=float)
    y = np.asarray(valores, dtype=float)
    if x.ndim != 1 or x.shape != y.shape:
        raise ValueError("Años y valores deben ser vectores de igual longitud.")
    m = np.isfinite(x) & np.isfinite(y)
    x, y = x[m], y[m]
    if np.any(x != np.floor(x)) or np.any(np.diff(x) <= 0):
        raise ValueError("Se requieren años enteros, únicos y ordenados.")
    pet = prueba_pettitt(y, alpha=alpha)
    snht = prueba_snht(y, alpha=alpha)
    def intervalo(r):
        i = r["indice"]
        return (int(x[i]), int(x[i + 1])) if i is not None else (None, None)
    previo_pet, anio_pettitt = intervalo(pet)
    previo_snht, anio_snht = intervalo(snht)
    ambas = pet["significativa"] and snht["significativa"]
    alguna = pet["significativa"] or snht["significativa"]
    if snht["significativa"] is None:
        dictamen = "No evaluable: serie constante"
    elif ambas:
        dictamen = "Probable inhomogeneidad"
    elif alguna:
        dictamen = "Dudosa"
    else:
        dictamen = "Sin evidencia de cambio"
    return {
        "pettitt_p": pet["p"],
        "pettitt_K": pet["K"],
        "anio_cambio": anio_pettitt,
        "snht_p": snht["p"],
        "snht_T0": snht["T0"],
        "anio_cambio_snht": anio_snht,
        "ultimo_anio_antes_pettitt": previo_pet,
        "ultimo_anio_antes_snht": previo_snht,
        "anios_faltantes": int(x[-1] - x[0] + 1 - len(x)),
        "media_antes": pet["media_antes"],
        "media_despues": pet["media_despues"],
        "dictamen": dictamen,
        "alpha": alpha,
    }


def analizar_serie_tendencia(serie: pd.DataFrame, agregacion: str, alpha: float = 0.05,
                             anio_inicio: int | None = None, anio_fin: int | None = None,
                             *, frecuencia: str | None = None):
    """Agrega a escala anual y aplica Mann-Kendall + Sen (+ Hamed-Rao).

    Con ``anio_inicio``/``anio_fin`` se restringe el análisis a un subperiodo
    (por ejemplo, el tramo homogéneo de una serie con un cambio documentado).
    """
    anual = agregar_serie_anual(serie, agregacion, frecuencia=frecuencia)
    if anio_inicio is not None:
        anual = anual[anual["Año"] >= anio_inicio]
    if anio_fin is not None:
        anual = anual[anual["Año"] <= anio_fin]
    anual = anual.reset_index(drop=True)
    if len(anual) < 5:
        return anual, None
    mk = mann_kendall(anual["Valor"].values, alpha=alpha)
    sen = pendiente_sen(anual["Año"].values, anual["Valor"].values)
    hr = mann_kendall_hamed_rao(anual["Valor"].values, alpha=alpha, anios=anual["Año"].values)
    resultado = {
        **mk, **sen,
        "p_hamed_rao": hr["p"],
        "tendencia_hamed_rao": hr["tendencia"],
        "significativa_hamed_rao": hr["significativa"],
        "motivo_hamed_rao": hr["motivo"],
        "max_lags_hamed_rao": hr["max_lags"],
    }
    return anual, resultado


def fraccion_con_decimales(valores) -> float:
    """Fracción de valores positivos con parte decimal (diagnóstico de resolución)."""
    y = np.asarray(valores, dtype=float)
    y = y[np.isfinite(y) & (y > 0)]
    if len(y) == 0:
        return float("nan")
    return float(np.mean(np.abs(y - np.round(y)) > 1e-9))


def componentes_kge(observado, simulado, min_pares: int = 3) -> dict:
    """KGE (Gupta 2009 y Kling 2012) y componentes para precipitación.

    Usa exactamente los mismos pares finitos, no negativos, en ambos índices.
    Series constantes o medias nulas: índice indefinido (NaN).
    El mínimo de pares es una política del módulo, no parte de la fórmula.
    """
    o, e = np.asarray(observado, dtype=float), np.asarray(simulado, dtype=float)
    if o.ndim != 1 or e.shape != o.shape:
        raise ValueError("KGE requiere vectores de pares de igual longitud.")
    m = np.isfinite(o) & np.isfinite(e) & (o >= 0) & (e >= 0)
    o, e = o[m], e[m]
    resultado = dict.fromkeys(("kge_2012", "kge_2009", "r", "beta", "alpha", "gamma"), float("nan"))
    if len(o) < max(3, min_pares):
        return resultado
    mo, ms = o.mean(), e.mean()
    so, ss = o.std(), e.std()
    if min(mo, ms, so, ss) <= 0 or not np.isfinite([mo, ms, so, ss]).all():
        return resultado
    r = float(np.corrcoef(o, e)[0, 1])
    beta, alpha = float(ms / mo), float(ss / so)
    gamma = float(alpha / beta)
    if not np.isfinite([r, beta, alpha, gamma]).all():
        return resultado
    return dict(kge_2012=float(1 - np.hypot(np.hypot(r - 1, beta - 1), gamma - 1)),
                kge_2009=float(1 - np.hypot(np.hypot(r - 1, beta - 1), alpha - 1)),
                r=r, beta=beta, alpha=alpha, gamma=gamma)


def kge_2009(observado, simulado, min_pares: int = 3) -> float:
    """KGE original: variabilidad mediante cociente de desviaciones estándar."""
    return componentes_kge(observado, simulado, min_pares)["kge_2009"]


def kge_2012(observado, simulado, min_pares: int = 3) -> float:
    """KGE revisado: variabilidad mediante cociente de coeficientes de variación."""
    return componentes_kge(observado, simulado, min_pares)["kge_2012"]
