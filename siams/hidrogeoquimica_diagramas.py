"""Transformaciones numéricas de diagramas; sin dependencias de interfaz."""
import math
from . import hidrogeoquimica_nucleo as hq


def _validar(*valores):
    if any(not math.isfinite(v) or v < 0 for v in valores):
        raise ValueError('Concentraciones inválidas para diagramas')


def coordenadas_piper(ca, mg, nak, hco3_co3, cl_grupo, so4, off=1.2):
    """Tres puntos a partir de meq/L; conserva la orientación histórica SIAMS."""
    _validar(ca, mg, nak, hco3_co3, cl_grupo, so4)
    sc, sa = ca + mg + nak, hco3_co3 + cl_grupo + so4
    if sc <= 0 or sa <= 0:
        raise ValueError('Total catiónico o aniónico nulo')
    h = math.sqrt(3)/2
    pc = (nak/sc + mg/sc/2, h*mg/sc)
    pa = (off + cl_grupo/sa + so4/sa/2, h*so4/sa)
    # Intersección de las proyecciones a +60 y -60 grados.
    t = (pa[0]-pc[0]) + (pa[1]-pc[1])/(2*h)
    return pc, pa, (pc[0]+t/2, pc[1]+h*t)


def coordenadas_stiff(ca, mg, nak, hco3_co3, cl_grupo, so4):
    """Polígono cerrado en meq/L, cationes negativos y aniones positivos."""
    _validar(ca, mg, nak, hco3_co3, cl_grupo, so4)
    return [-nak, -ca, -mg, so4, hco3_co3, cl_grupo, -nak], [2, 1, 0, 0, 1, 2, 2]


def valores_gibbs(p, balance, regla='LD/2'):
    """Variante molar (Na+K)/(Na+K+Ca), Cl/(Cl+HCO3); SDT aproximado."""
    if not {'solidos_totales', 'sst'}.issubset(p):
        return None
    g = lambda k: hq.valor_calculo(*p[k], regla)
    st, sst = g('solidos_totales'), g('sst')
    _validar(st, sst)
    sdt = st-sst
    if sdt <= 0:
        return None
    m = balance['meq']
    nak, ca = balance['nak_usado_meq'], m['Ca']/2
    cl, hco3 = m['Cl'], m['HCO3']  # monovalentes: meq/L = mmol/L
    _validar(cl, hco3, ca)
    cat = nak/(nak+ca) if math.isfinite(nak) and nak >= 0 and nak+ca > 0 else math.nan
    an = cl/(cl+hco3) if cl+hco3 > 0 else math.nan
    return cat, an, sdt
