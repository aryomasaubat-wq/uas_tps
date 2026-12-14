"""
viz/pert_chart.py — Visualisasi Kurva Distribusi Normal PERT menggunakan Plotly.

Menampilkan kurva lonceng (normal bell curve) N(TEp, σp²), arsiran area probabilitas
P(T <= Target), garis rata-rata TEp, dan garis target waktu penyelesaian T beserta nilai Z.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List

import plotly.graph_objects as go

from core.cpm import EPSILON


def _pdf_normal(x: float, mu: float, sigma: float) -> float:
    return (1.0 / (sigma * math.sqrt(2.0 * math.pi))) * math.exp(
        -0.5 * ((x - mu) / sigma) ** 2
    )


def buat_kurva_pert_figure(
    hasil_pert: Dict[str, Any],
    time_unit: str = "hari",
    theme: str = "light",
) -> go.Figure:
    """Buat figure Plotly kurva distribusi normal PERT."""
    te_p = float(hasil_pert.get("te_proyek", 0.0))
    sigma_p = float(hasil_pert.get("sigma_proyek", 0.0))
    target = float(hasil_pert.get("target", 0.0))
    z_score = hasil_pert.get("z_score")
    persentase = float(hasil_pert.get("persentase_probabilitas", 0.0))

    is_dark = (theme == "dark")
    color_bg = "rgba(0,0,0,0)"
    color_text = "#f3f4f6" if is_dark else "#1e293b"
    color_grid = "#374151" if is_dark else "#e2e8f0"
    color_curve = "#2563eb"
    color_target = "#16a34a" if persentase >= 50.0 else "#dc2626"
    color_fill = "rgba(22, 163, 74, 0.22)" if persentase >= 50.0 else "rgba(37, 99, 235, 0.22)"
    color_mean = "#64748b"

    fig = go.Figure()

    if sigma_p < EPSILON:
        span = max(abs(target - te_p) * 1.5, 5.0)
        x_min = min(te_p, target) - span * 0.25
        x_max = max(te_p, target) + span * 0.25
        fig.add_vline(
            x=te_p,
            line_width=3,
            line_color=color_curve,
            annotation_text=f"TEp = {te_p:.2f} (σp = 0)",
            annotation_position="top left",
            annotation_font=dict(color=color_curve, size=12),
        )
        fig.add_vline(
            x=target,
            line_width=2.5,
            line_dash="dash",
            line_color=color_target,
            annotation_text=f"Target T = {target:.2f} ({persentase:.0f}%)",
            annotation_position="top right",
            annotation_font=dict(color=color_target, size=12),
        )
        fig.add_annotation(
            text="Kasus deterministik (σp = 0): tidak ada sebaran kurva normal.",
            xref="paper",
            yref="paper",
            x=0.5,
            y=0.5,
            showarrow=False,
            font=dict(size=13, color=color_mean),
        )
        fig.update_xaxes(range=[x_min, x_max])
        fig.update_yaxes(range=[0, 1], showticklabels=False)
    else:
        x_min = min(te_p - 3.6 * sigma_p, target - 0.6 * sigma_p)
        x_max = max(te_p + 3.6 * sigma_p, target + 0.6 * sigma_p)
        n_points = 240
        step = (x_max - x_min) / (n_points - 1)

        xs: List[float] = [x_min + i * step for i in range(n_points)]
        ys: List[float] = [_pdf_normal(x, te_p, sigma_p) for x in xs]

        # Arsiran area probabilitas P(durasi <= Target)
        xs_fill = [x for x in xs if x <= target]
        if not xs_fill or xs_fill[-1] < target:
            xs_fill.append(target)
        ys_fill = [_pdf_normal(x, te_p, sigma_p) for x in xs_fill]

        fig.add_trace(
            go.Scatter(
                x=xs_fill,
                y=ys_fill,
                mode="lines",
                line=dict(width=0),
                fill="tozeroy",
                fillcolor=color_fill,
                name=f"Probabilitas T ≤ {target:.2f} ({persentase:.2f}%)",
                hoverinfo="skip",
            )
        )

        # Garis kurva distribusi normal
        fig.add_trace(
            go.Scatter(
                x=xs,
                y=ys,
                mode="lines",
                line=dict(color=color_curve, width=3),
                name=f"Distribusi Normal N({te_p:.2f}, {sigma_p:.2f}²)",
                hovertemplate=(
                    f"<b>Durasi:</b> %{{x:.2f}} {time_unit}<br>"
                    "<b>Kepadatan f(x):</b> %{y:.4f}"
                    "<extra></extra>"
                ),
            )
        )

        # Penanda garis vertikal TEp (rata-rata)
        fig.add_vline(
            x=te_p,
            line_width=2,
            line_dash="dot",
            line_color=color_mean,
            annotation_text=f"TEp = {te_p:.2f}",
            annotation_position="top left" if target >= te_p else "top right",
            annotation_font=dict(size=12, color=color_mean),
        )

        # Penanda garis vertikal Target T
        z_txt = f"Z = {z_score:.2f}" if z_score is not None else "Z = N/A"
        fig.add_vline(
            x=target,
            line_width=2.5,
            line_dash="dash",
            line_color=color_target,
            annotation_text=f"Target T = {target:.2f} ({persentase:.2f}%, {z_txt})",
            annotation_position="top right" if target >= te_p else "top left",
            annotation_font=dict(size=12, color=color_target),
        )

        y_peak = _pdf_normal(te_p, te_p, sigma_p)
        fig.update_yaxes(range=[0, y_peak * 1.22], showgrid=True, gridcolor=color_grid)
        fig.update_xaxes(range=[x_min, x_max], showgrid=True, gridcolor=color_grid)

    fig.update_layout(
        title=dict(
            text=f"<b>Kurva Distribusi Normal PERT</b> — TEp = {te_p:.2f} {time_unit}, σp = {sigma_p:.2f}",
            font=dict(size=15, color=color_text),
            x=0.0,
            xanchor="left",
            y=0.97,
        ),
        plot_bgcolor=color_bg,
        paper_bgcolor=color_bg,
        margin=dict(l=55, r=25, t=90, b=55),
        xaxis_title=f"Durasi Penyelesaian Proyek ({time_unit})",
        yaxis_title="Kepadatan Probabilitas f(x)",
        xaxis=dict(tickfont=dict(color=color_text), zeroline=False),
        yaxis=dict(tickfont=dict(color=color_text), zeroline=True, zerolinecolor=color_grid),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            font=dict(color=color_text),
        ),
        height=390,
        autosize=True,
    )
    return fig


def render_kurva_pert_html_div(fig: go.Figure) -> str:
    """Mengembalikan div HTML interaktif untuk disematkan di template Jinja2."""
    return fig.to_html(
        full_html=False,
        include_plotlyjs="cdn",
        config={"responsive": True, "displayModeBar": "hover"},
    )
