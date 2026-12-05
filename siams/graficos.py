"""Perfiles Plotly compartidos; conserva las opciones de cada vista."""
from __future__ import annotations

import plotly.graph_objects as go


def estilo_serie_publica(fig: go.Figure, eje_y: str, alto: int=410) -> go.Figure:
    fig.update_layout(
        height=alto, margin=dict(l=10,r=14,t=33,b=46),
        paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',
        hovermode='x unified',font=dict(size=12),
        xaxis=dict(title=None, showgrid=False),
        yaxis=dict(title=eje_y,gridcolor='rgba(130,142,150,.16)',zeroline=False),
        legend=dict(orientation='h',x=0,y=-0.25),
    )
    return fig


def estilo_hidrogeoquimica(fig, titulo="", eje_x="", eje_y="", alto=410):
    fig.update_layout(
        title=dict(text=titulo, font=dict(size=17), x=0),
        xaxis_title=eje_x, yaxis_title=eje_y,
        hovermode="closest", height=alto,
        margin=dict(l=15, r=20, t=68, b=45),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", y=-0.2, x=0),
    )
    fig.update_xaxes(showgrid=True, gridcolor="rgba(125,130,130,0.13)", zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor="rgba(125,130,130,0.13)", zeroline=False)
    return fig


def figura_serie_grace(titulo: str, eje_y: str) -> go.Figure:
    figura = go.Figure()
    figura.update_layout(
        title={"text": titulo, "x": 0, "font": {"size": 17}},
        xaxis_title="Fecha", yaxis_title=eje_y,
        hovermode="x unified", height=420,
        margin=dict(l=18, r=18, t=68, b=30),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", y=-0.23, x=0),
    )
    figura.update_xaxes(showgrid=True, gridcolor="rgba(125,130,130,.15)")
    figura.update_yaxes(showgrid=True, gridcolor="rgba(125,130,130,.15)")
    return figura
