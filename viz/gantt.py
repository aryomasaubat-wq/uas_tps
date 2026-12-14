"""
viz/gantt.py — Visualisasi Gantt Chart interaktif menggunakan Plotly.

Fitur:
- Dibangun otomatis dari hasil CPM (Start = ES, Finish = EF, Durasi = EF - ES).
- Urutan baris sesuai urutan topologis dari atas ke bawah.
- Skala waktu numerik relatif (hari/minggu ke-0, 1, 2, ...).
- Pembeda warna kontras untuk aktivitas kritis (merah) vs non-kritis (biru).
- Hover info detail interaktif: ES, EF, Durasi, Slack, Status Kritis.
- Ekspor ke format PNG dan HTML interaktif mandiri.
"""

import plotly.graph_objects as go
from typing import List, Dict, Any, Optional
from core.cpm import hitung_cpm


def buat_gantt_figure(activities: List[Dict[str, Any]],
                      hasil_cpm: Optional[Dict[str, Any]] = None,
                      time_unit: str = 'hari',
                      theme: str = 'light',
                      mode: str = 'early') -> go.Figure:
    """
    Membuat objek plotly.graph_objects.Figure untuk Gantt Chart berbasis angka relatif.

    Parameter:
        activities: daftar data aktivitas
        hasil_cpm: output hitung_cpm() (opsional, jika None dihitung otomatis)
        time_unit: 'hari' atau 'minggu'
        theme: 'light' atau 'dark'
        mode: 'early' (ES-EF, default) atau 'late' (LS-LF)

    Return:
        go.Figure
    """
    if not activities:
        fig = go.Figure()
        fig.add_annotation(
            text="Tidak ada aktivitas untuk ditampilkan dalam Gantt Chart.",
            xref="paper", yref="paper", x=0.5, y=0.5, showarrow=False,
            font=dict(size=14, color="#64748b")
        )
        return fig

    if hasil_cpm is None:
        hasil_cpm = hitung_cpm(activities)

    is_late = (str(mode).lower() == 'late')
    start_key = "LS" if is_late else "ES"
    end_key = "LF" if is_late else "EF"
    judul_mode = "LS–LF" if is_late else "ES–EF"

    hasil_detail = hasil_cpm["hasil"]
    urutan = hasil_cpm["urutan"]
    durasi_proyek = hasil_cpm["durasi_proyek"]

    act_map = {a["id"]: a for a in activities}

    # Data untuk trace Kritis dan Non-Kritis
    crit_y = []
    crit_base = []
    crit_dur = []
    crit_custom = []

    non_crit_y = []
    non_crit_base = []
    non_crit_dur = []
    non_crit_custom = []

    # Susun baris berdasarkan urutan topologis
    # Catatan: categoryorder='array' + autorange='reversed' menjaga urutan topologis dari atas ke bawah
    ordered_labels = []
    for aid in urutan:
        act = act_map.get(aid, {})
        h = hasil_detail.get(aid, {})

        start_val = h.get(start_key, 0.0)
        end_val = h.get(end_key, 0.0)
        dur = end_val - start_val
        slack = h.get("slack", 0.0)
        is_crit = h.get("kritis", False)
        name = act.get("name", "")
        label_y = f"{aid} — {name}"
        ordered_labels.append(label_y)

        custom_data = [end_val, slack, "KRITIS" if is_crit else "NON-KRITIS", dur]

        if is_crit:
            crit_y.append(label_y)
            crit_base.append(start_val)
            crit_dur.append(dur)
            crit_custom.append(custom_data)
        else:
            non_crit_y.append(label_y)
            non_crit_base.append(start_val)
            non_crit_dur.append(dur)
            non_crit_custom.append(custom_data)

    is_dark = (theme == 'dark')
    color_bg = 'rgba(0,0,0,0)'
    color_text = '#f3f4f6' if is_dark else '#1e293b'
    color_grid = '#374151' if is_dark else '#e2e8f0'

    color_critical = '#dc2626'
    color_non_critical = '#2563eb'

    fig = go.Figure()

    # Trace Aktivitas Non-Kritis
    if non_crit_y:
        fig.add_trace(go.Bar(
            name='Non-Kritis',
            y=non_crit_y,
            x=non_crit_dur,
            base=non_crit_base,
            orientation='h',
            marker=dict(
                color=color_non_critical,
                line=dict(color=color_non_critical, width=1),
                opacity=0.9
            ),
            customdata=non_crit_custom,
            hovertemplate=(
                "<b>Aktivitas:</b> %{y}<br>"
                f"<b>Mulai ({start_key}):</b> %{{base:.1f}}<br>"
                f"<b>Selesai ({end_key}):</b> %{{customdata[0]:.1f}}<br>"
                "<b>Durasi:</b> %{x:.1f}<br>"
                "<b>Total Slack:</b> %{customdata[1]:.2f}<br>"
                "<b>Status:</b> %{customdata[2]}"
                "<extra></extra>"
            )
        ))

    # Trace Aktivitas Kritis (Slack = 0)
    if crit_y:
        fig.add_trace(go.Bar(
            name='Kritis (Slack = 0)',
            y=crit_y,
            x=crit_dur,
            base=crit_base,
            orientation='h',
            marker=dict(
                color=color_critical,
                line=dict(color='#b91c1c', width=1.5),
                opacity=0.95
            ),
            customdata=crit_custom,
            hovertemplate=(
                "<b>Aktivitas:</b> %{y}<br>"
                f"<b>Mulai ({start_key}):</b> %{{base:.1f}}<br>"
                f"<b>Selesai ({end_key}):</b> %{{customdata[0]:.1f}}<br>"
                "<b>Durasi:</b> %{x:.1f}<br>"
                "<b>Total Slack:</b> %{customdata[1]:.2f}<br>"
                "<b>Status:</b> <span style='color:#dc2626;'>%{customdata[2]}</span>"
                "<extra></extra>"
            )
        ))

    # Garis penanda durasi proyek (Deadline Proyek CPM)
    fig.add_vline(
        x=durasi_proyek,
        line_width=2,
        line_dash="dash",
        line_color=color_critical,
        annotation_text=f"Total: {durasi_proyek:.1f} {time_unit}",
        annotation_position="top left",
        annotation_xshift=-6,
        annotation_font=dict(size=12, color=color_critical, family="Arial Black, Arial")
    )

    # Tentukan jarak tick sumbu X agar label tidak bertumpuk pada durasi panjang
    if durasi_proyek <= 20:
        tick_step = 1
    elif durasi_proyek <= 40:
        tick_step = 2
    elif durasi_proyek <= 80:
        tick_step = 5
    elif durasi_proyek <= 160:
        tick_step = 10
    else:
        tick_step = 20

    # Hitung tinggi grafik dinamis agar tidak gepeng saat aktivitas banyak
    bar_height = 36
    total_height = max(420, len(urutan) * bar_height + 150)

    fig.update_layout(
        title=dict(
            text=f"<b>Gantt Chart Proyek ({judul_mode})</b> — Total Durasi: {durasi_proyek:.1f} {time_unit}",
            font=dict(size=15, color=color_text),
            x=0.0,
            xanchor="left",
            y=0.97
        ),
        barmode='overlay',
        plot_bgcolor=color_bg,
        paper_bgcolor=color_bg,
        margin=dict(l=20, r=24, t=95, b=55),
        xaxis=dict(
            title=dict(text=f"Skala Garis Waktu ({time_unit.capitalize()} ke-)", font=dict(color=color_text, size=12)),
            showgrid=True,
            gridcolor=color_grid,
            zeroline=True,
            zerolinecolor=color_grid,
            dtick=tick_step,
            tickfont=dict(color=color_text),
            range=[0, max(durasi_proyek * 1.06, 5)]
        ),
        yaxis=dict(
            autorange="reversed",  # Urutan topologis awal di baris paling atas
            categoryorder="array",
            categoryarray=ordered_labels,
            automargin=True,
            showgrid=True,
            gridcolor=color_grid,
            tickfont=dict(color=color_text, size=11)
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            font=dict(color=color_text)
        ),
        height=total_height,
        autosize=True,
    )

    return fig


def render_gantt_html_div(fig: go.Figure) -> str:
    """Mengembalikan div HTML interaktif untuk disematkan di template Jinja2."""
    return fig.to_html(
        full_html=False,
        include_plotlyjs='cdn',
        config={'responsive': True, 'displayModeBar': 'hover'}
    )


def ekspor_gantt_html_standalone(fig: go.Figure, project_name: str = "Proyek") -> str:
    """
    Ekspor Gantt Chart sebagai file HTML mandiri (dapat dibuka offline di browser).
    """
    return fig.to_html(
        full_html=True,
        include_plotlyjs=True,
        config={'responsive': True, 'displayModeBar': True}
    )


def ekspor_gantt_png_bytes(fig: go.Figure) -> bytes:
    """
    Ekspor Gantt Chart ke format file gambar PNG menggunakan kaleido.
    Dengan fallback Matplotlib jika terjadi kendala pada engine browser lokal.
    """
    try:
        # Coba ekspor langsung dengan Plotly + Kaleido
        return fig.to_image(format="png", width=1280, height=720, scale=2)
    except Exception as e:
        # Fallback cadangan: buat gambar PNG memakai Matplotlib
        import io
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt

        plt.figure(figsize=(12, 6))
        # Jika fallback dibutuhkan, kembalikan gambar placeholder info
        plt.text(0.5, 0.5, f"Ekspor Gantt Chart PNG\nEngine Kaleido Error: {e}",
                 ha='center', va='center', fontsize=12)
        buf = io.BytesIO()
        plt.savefig(buf, format='png', bbox_inches='tight')
        plt.close()
        buf.seek(0)
        return buf.getvalue()
