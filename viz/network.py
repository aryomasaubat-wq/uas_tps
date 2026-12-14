"""
viz/network.py — Visualisasi Diagram Jaringan AON (Activity-on-Node) interaktif.
Standar visual textbook: Lingkaran terbagi 6 bidang (ES, LS, ID, Durasi, EF, LF)
dengan 1 simpul 'Start' di awal dan alur kiri-ke-kanan.
"""

import math
from typing import Any, Dict, List, Optional
import networkx as nx
import plotly.graph_objects as go
from core.cpm import hitung_cpm


def _path_from_points(pts):
    """Mengonversi daftar koordinat (x, y) menjadi string path SVG."""
    return "M " + " L ".join(f"{x:.4f} {y:.4f}" for x, y in pts) + " Z"


def _buat_simpul_aon_shapes(cx: float, cy: float, R: float = 0.44, w_ratio: float = 0.36):
    """
    Menghasilkan 6 segmen warna dan garis pembatas untuk simpul AON standar:
    - Kolom Tengah: Kuning/Emas (Atas: ID Aktivitas, Bawah: Durasi)
    - Kiri Atas: Biru Langit (ES)
    - Kiri Bawah: Abu-abu Netral (LS)
    - Kanan Atas: Cokelat/Amber Gelap (EF)
    - Kanan Bawah: Hijau Toska/Mint (LF)
    """
    w = w_ratio * R
    h = math.sqrt(max(0.001, R * R - w * w))

    theta_tr = math.atan2(h, w)
    theta_tl = math.atan2(h, -w)
    theta_bl = math.atan2(-h, -w)
    theta_br = math.atan2(-h, w)

    def arc(a1, a2, steps=8):
        return [
            (cx + R * math.cos(a1 + (a2 - a1) * (i / steps)),
             cy + R * math.sin(a1 + (a2 - a1) * (i / steps)))
            for i in range(steps + 1)
        ]

    # 1. Tengah Atas (ID Aktivitas) - Kuning/Gold #f5ba42
    pts_tc = arc(theta_tl, theta_tr, 8) + [(cx + w, cy), (cx - w, cy)]
    # 2. Tengah Bawah (Durasi) - Kuning/Gold #f5ba42
    pts_bc = [(cx - w, cy), (cx + w, cy)] + arc(theta_br, theta_bl, 8)
    # 3. Kiri Atas (ES) - Biru Langit #4ea8de
    pts_tl = [(cx - w, cy)] + arc(theta_tl, math.pi, 8)
    # 4. Kiri Bawah (LS) - Abu-abu #adb5bd
    pts_bl = [(cx - w, cy)] + arc(math.pi, 2 * math.pi + theta_bl, 8)
    # 5. Kanan Atas (EF) - Cokelat/Amber #b86218
    pts_tr = [(cx + w, cy)] + arc(0, theta_tr, 8)
    # 6. Kanan Bawah (LF) - Hijau Toska #2ec4b6
    pts_br = [(cx + w, cy)] + arc(theta_br, 0, 8)

    segments = [
        (pts_tc, "#f5ba42"),
        (pts_bc, "#f5ba42"),
        (pts_tl, "#4ea8de"),
        (pts_bl, "#adb5bd"),
        (pts_tr, "#b86218"),
        (pts_br, "#2ec4b6"),
    ]

    shapes = []
    for pts, fill in segments:
        shapes.append(
            dict(
                type="path",
                path=_path_from_points(pts),
                fillcolor=fill,
                line=dict(color="#ffffff", width=1.5),
                xref="x",
                yref="y",
                layer="below",
            )
        )

    # Lingkaran luar putih bersih penegas batas
    shapes.append(
        dict(
            type="circle",
            x0=cx - R,
            y0=cy - R,
            x1=cx + R,
            y1=cy + R,
            line=dict(color="#ffffff", width=2.5),
            fillcolor="rgba(0,0,0,0)",
            xref="x",
            yref="y",
            layer="below",
        )
    )

    return shapes


def _hitung_kurva_bezier(p0, p1, p2, n_points: int = 30):
    """Menghitung titik kurva kuadratik Bezier dari p0 ke p2 dengan control point p1."""
    xs, ys = [], []
    for i in range(n_points + 1):
        t = i / float(n_points)
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        xs.append(x)
        ys.append(y)
    return xs, ys


def buat_diagram_aon_figure(activities: List[Dict[str, Any]],
                             hasil_cpm: Optional[Dict[str, Any]] = None,
                             theme: str = 'light') -> Optional[go.Figure]:
    """
    Membangun go.Figure untuk diagram jaringan AON (Activity on Node) bergaya textbook dengan:
    1. Simpul 'Start' di awal (durasi 0, ES=0, EF=0, LS=0, LF=0).
    2. Format simpul terbagi 6 bidang (ES, LS, ID, D, EF, LF) berlatar warna standar.
    3. Panah penghubung berujung rapi di batas lingkaran.
    """
    if not activities:
        return None

    if hasil_cpm is None:
        hasil_cpm = hitung_cpm(activities)

    hasil_detail = dict(hasil_cpm["hasil"])
    jalur_kritis = hasil_cpm["jalur_kritis"]
    durasi_proyek = hasil_cpm["durasi_proyek"]

    # Tambahkan entri virtual 'Start' pada data CPM
    hasil_detail["Start"] = {
        "ES": 0, "EF": 0, "LS": 0, "LF": 0, "slack": 0, "kritis": True
    }

    # 1. Bangun Graf Berarah di NetworkX dengan Simpul Start
    G = nx.DiGraph()
    G.add_node("Start", id="Start", name="Start", duration=0)

    for act in activities:
        G.add_node(act["id"], **act)

    for act in activities:
        aid = act["id"]
        preds = act.get("predecessors", [])
        if not preds:
            # Aktivitas awal terhubung langsung dari 'Start'
            G.add_edge("Start", aid)
        else:
            for pred in preds:
                if pred in G:
                    G.add_edge(pred, aid)

    # Himpunan sisi kritis
    critical_edges = set()
    for jalur in jalur_kritis:
        if jalur and jalur[0] in G:
            critical_edges.add(("Start", jalur[0]))
        for i in range(len(jalur) - 1):
            critical_edges.add((jalur[i], jalur[i + 1]))

    # 2. Hitung Layer Topologis (Sumbu X)
    layers = {}
    try:
        top_order = list(nx.topological_sort(G))
        for n in top_order:
            preds = list(G.predecessors(n))
            layers[n] = 0 if not preds else max(layers[p] + 1 for p in preds)
    except Exception:
        layers = {aid: idx for idx, aid in enumerate(G.nodes())}

    # Kelompokkan simpul berdasarkan layer
    nodes_by_layer = {}
    for n, lyr in layers.items():
        nodes_by_layer.setdefault(lyr, []).append(n)

    # 3. Penataan Koordinat X dan Y
    pos = {}
    x_step = 1.65  # Jarak horizontal antar layer
    y_spacing = 1.35  # Jarak vertikal antar simpul dalam satu layer

    for lyr in sorted(nodes_by_layer.keys()):
        layer_nodes = nodes_by_layer[lyr]
        count = len(layer_nodes)

        crit_in_layer = [n for n in layer_nodes if hasil_detail.get(n, {}).get("kritis", False)]
        non_crit_in_layer = [n for n in layer_nodes if not hasil_detail.get(n, {}).get("kritis", False)]
        ordered_nodes = crit_in_layer + non_crit_in_layer

        for idx, n in enumerate(ordered_nodes):
            x_val = float(lyr) * x_step
            if count == 1:
                y_val = 0.0
            else:
                y_val = (idx - (count - 1) / 2.0) * y_spacing
            pos[n] = (x_val, y_val)

    # Radius node dalam koordinat plot
    node_R = 0.44

    # 4. Bangun Canvas Plotly
    fig = go.Figure()

    # Warna & Tema
    is_dark = (theme == 'dark')
    canvas_bg = "#1e2430" if is_dark else "#2b303c"  # Kanvas gelap kontras tinggi seperti di gambar
    arrow_color_crit = "#ef4444"
    arrow_color_norm = "#ffffff"

    # Tambahkan bentuk visual (shapes) untuk setiap simpul AON
    all_shapes = []
    for aid in G.nodes():
        cx, cy = pos[aid]
        all_shapes.extend(_buat_simpul_aon_shapes(cx, cy, R=node_R, w_ratio=0.36))

    # 5. Gambarkan Panah Ketergantungan (Edges) dengan Presisi Tinggi
    for u, v in G.edges():
        x0, y0 = pos[u]
        x1, y1 = pos[v]
        is_crit = (u, v) in critical_edges
        edge_color = arrow_color_crit if is_crit else arrow_color_norm
        edge_width = 3.0 if is_crit else 2.0

        layer_diff = layers[v] - layers[u]

        if layer_diff > 1:
            # Kurva lengkung mulus untuk relasi yang melompati layer
            curve_below = (y0 + y1) <= 0.2
            if curve_below:
                sx = x0 + node_R * math.cos(-math.pi / 4.0)
                sy = y0 + node_R * math.sin(-math.pi / 4.0)
                ex = x1 + node_R * math.cos(-3.0 * math.pi / 4.0)
                ey = y1 + node_R * math.sin(-3.0 * math.pi / 4.0)
                ym = min(y0, y1) - (0.75 + 0.22 * (layer_diff - 1))
            else:
                sx = x0 + node_R * math.cos(math.pi / 4.0)
                sy = y0 + node_R * math.sin(math.pi / 4.0)
                ex = x1 + node_R * math.cos(3.0 * math.pi / 4.0)
                ey = y1 + node_R * math.sin(3.0 * math.pi / 4.0)
                ym = max(y0, y1) + (0.75 + 0.22 * (layer_diff - 1))

            xm = (x0 + x1) / 2.0
            xs, ys = _hitung_kurva_bezier((sx, sy), (xm, ym), (ex, ey))

            # Garis lengkung
            fig.add_trace(go.Scatter(
                x=xs[:-1], y=ys[:-1],
                mode='lines',
                line=dict(width=edge_width, color=edge_color),
                hoverinfo='none',
                showlegend=False
            ))

            # Kepala panah tepat menyentuh batas simpul tujuan tanpa menusuk ke dalam
            fig.add_annotation(
                x=ex, y=ey,
                ax=xs[-2], ay=ys[-2],
                xref="x", yref="y",
                axref="x", ayref="y",
                showarrow=True,
                arrowhead=2,
                arrowsize=1.0,
                arrowwidth=edge_width,
                arrowcolor=edge_color,
                standoff=1
            )
        else:
            # Panah lurus bersih tanpa garis ganda (single annotation arrow)
            dx = x1 - x0
            dy = y1 - y0
            dist = math.hypot(dx, dy)
            if dist > 0:
                ux = dx / dist
                uy = dy / dist
                start_x = x0 + ux * node_R
                start_y = y0 + uy * node_R
                end_x = x1 - ux * node_R
                end_y = y1 - uy * node_R
            else:
                start_x, start_y = x0, y0
                end_x, end_y = x1, y1

            fig.add_annotation(
                x=end_x, y=end_y,
                ax=start_x, ay=start_y,
                xref="x", yref="y",
                axref="x", ayref="y",
                showarrow=True,
                arrowhead=2,
                arrowsize=1.1,
                arrowwidth=edge_width,
                arrowcolor=edge_color,
                standoff=1
            )

    # 6. Tambahkan Teks Nilai ke Tiap Segmen Simpul (ES, LS, ID, D, EF, LF)
    act_dict = {a["id"]: a for a in activities}
    act_dict["Start"] = {"id": "Start", "name": "Mulai Proyek", "duration": 0}

    def fmt(val):
        """Format angka integer atau 1 desimal jika perlu."""
        if val is None:
            return "0"
        return f"{val:.0f}" if abs(val - round(val)) < 1e-4 else f"{val:.1f}"

    tc_x, tc_y, tc_text = [], [], []  # ID
    bc_x, bc_y, bc_text = [], [], []  # Duration
    tl_x, tl_y, tl_text = [], [], []  # ES
    bl_x, bl_y, bl_text = [], [], []  # LS
    tr_x, tr_y, tr_text = [], [], []  # EF
    br_x, br_y, br_text = [], [], []  # LF

    hover_x, hover_y, hover_texts = [], [], []

    for aid in G.nodes():
        cx, cy = pos[aid]
        h = hasil_detail.get(aid, {})
        act_obj = act_dict.get(aid, {})
        dur = act_obj.get("duration", 0)
        is_crit = h.get("kritis", False)
        act_name = act_obj.get("name", "")

        # 1. ID Aktivitas (Tengah Atas)
        tc_x.append(cx)
        tc_y.append(cy + 0.38 * node_R)
        tc_text.append(f"<b>{aid}</b>")

        # 2. Durasi (Tengah Bawah)
        bc_x.append(cx)
        bc_y.append(cy - 0.38 * node_R)
        bc_text.append(f"<b>{fmt(dur)}</b>")

        # 3. ES (Kiri Atas)
        tl_x.append(cx - 0.55 * node_R)
        tl_y.append(cy + 0.32 * node_R)
        tl_text.append(f"<b>{fmt(h.get('ES', 0))}</b>")

        # 4. LS (Kiri Bawah)
        bl_x.append(cx - 0.55 * node_R)
        bl_y.append(cy - 0.32 * node_R)
        bl_text.append(f"<b>{fmt(h.get('LS', 0))}</b>")

        # 5. EF (Kanan Atas)
        tr_x.append(cx + 0.55 * node_R)
        tr_y.append(cy + 0.32 * node_R)
        tr_text.append(f"<b>{fmt(h.get('EF', 0))}</b>")

        # 6. LF (Kanan Bawah)
        br_x.append(cx + 0.55 * node_R)
        br_y.append(cy - 0.32 * node_R)
        br_text.append(f"<b>{fmt(h.get('LF', 0))}</b>")

        # Titik hover transparan di atas simpul
        hover_x.append(cx)
        hover_y.append(cy)

        status_kritis_str = "<b style='color:#ef4444'>KRITIS (Slack = 0)</b>" if is_crit else "<b style='color:#38bdf8'>NON-KRITIS</b>"
        hover_info = (
            f"<b>Aktivitas: {aid}</b> ({act_name})<br>"
            f"Status: {status_kritis_str}<br>"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━<br>"
            f"Durasi (D): {dur}<br>"
            f"Early Start (ES): {h.get('ES', 0):.2f}<br>"
            f"Early Finish (EF): {h.get('EF', 0):.2f}<br>"
            f"Late Start (LS): {h.get('LS', 0):.2f}<br>"
            f"Late Finish (LF): {h.get('LF', 0):.2f}<br>"
            f"Total Slack: <b>{h.get('slack', 0):.2f}</b>"
        )
        hover_texts.append(hover_info)

    # Tambahkan text traces
    text_traces = [
        (tc_x, tc_y, tc_text, 11),
        (bc_x, bc_y, bc_text, 11),
        (tl_x, tl_y, tl_text, 10),
        (bl_x, bl_y, bl_text, 10),
        (tr_x, tr_y, tr_text, 10),
        (br_x, br_y, br_text, 10),
    ]

    for tx, ty, tt, sz in text_traces:
        fig.add_trace(go.Scatter(
            x=tx, y=ty,
            mode='text',
            text=tt,
            textposition="middle center",
            textfont=dict(size=sz, color="#ffffff", family="Segoe UI, sans-serif"),
            hoverinfo='none',
            showlegend=False
        ))

    # Trace hover interaktif transparan tepat menutupi seluruh simpul
    fig.add_trace(go.Scatter(
        x=hover_x,
        y=hover_y,
        mode='markers',
        hoverinfo='text',
        hovertext=hover_texts,
        marker=dict(size=56, opacity=0),
        showlegend=False
    ))

    # 7. Layout dan Pengaturan Tampilan
    fig.update_layout(
        title=dict(
            text=f"<b>Diagram Jaringan Proyek (AON)</b> — Total Durasi: {durasi_proyek:.1f}",
            font=dict(size=16, color="#ffffff"),
            x=0.02,
            y=0.96
        ),
        shapes=all_shapes,
        showlegend=False,
        hovermode='closest',
        plot_bgcolor=canvas_bg,
        paper_bgcolor=canvas_bg,
        margin=dict(l=40, r=40, t=60, b=40),
        xaxis=dict(
            showgrid=False,
            zeroline=False,
            showticklabels=False
        ),
        yaxis=dict(
            showgrid=False,
            zeroline=False,
            showticklabels=False,
            scaleanchor="x",
            scaleratio=1.0
        ),
        autosize=True,
        height=560,
    )

    return fig


def buat_diagram_aon(activities: List[Dict[str, Any]],
                     hasil_cpm: Optional[Dict[str, Any]] = None,
                     theme: str = 'light') -> str:
    """
    Mengembalikan string HTML elemen div Plotly interaktif untuk disematkan pada template.
    """
    if not activities:
        return "<div class='text-muted p-4'>Tidak ada aktivitas untuk digambarkan dalam jaringan.</div>"

    fig = buat_diagram_aon_figure(activities, hasil_cpm=hasil_cpm, theme=theme)
    if fig is None:
        return "<div class='text-muted p-4'>Tidak ada aktivitas untuk digambarkan dalam jaringan.</div>"

    return fig.to_html(
        full_html=False,
        include_plotlyjs='cdn',
        config={'responsive': True, 'displayModeBar': True}
    )


def ekspor_network_html_standalone(fig: go.Figure, project_name: str = "Proyek") -> str:
    """
    Ekspor Diagram Jaringan AON sebagai file HTML mandiri (dapat dibuka offline di browser).
    """
    return fig.to_html(
        full_html=True,
        include_plotlyjs=True,
        config={'responsive': True, 'displayModeBar': True}
    )


def ekspor_network_png_bytes(fig: go.Figure) -> bytes:
    """
    Ekspor Diagram Jaringan AON ke format file gambar PNG menggunakan kaleido.
    Dengan fallback Matplotlib jika terjadi kendala pada engine.
    """
    try:
        return fig.to_image(format="png", width=1400, height=800, scale=2)
    except Exception as e:
        import io
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt

        plt.figure(figsize=(14, 7))
        plt.text(0.5, 0.5, f"Ekspor Diagram Jaringan AON PNG\nEngine Kaleido Error: {e}",
                 ha='center', va='center', fontsize=12)
        buf = io.BytesIO()
        plt.savefig(buf, format='png', bbox_inches='tight')
        plt.close()
        buf.seek(0)
        return buf.getvalue()


def ekspor_network_svg_bytes(fig: go.Figure) -> bytes:
    """
    Ekspor Diagram Jaringan AON ke format file vektor SVG.
    """
    try:
        return fig.to_image(format="svg", width=1400, height=800)
    except Exception as e:
        return f"<svg xmlns='http://www.w3.org/2000/svg'><text y='20'>Error SVG: {e}</text></svg>".encode('utf-8')
