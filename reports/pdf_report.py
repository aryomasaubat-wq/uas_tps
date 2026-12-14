"""
reports/pdf_report.py — Ekspor laporan PDF.
"""

from __future__ import annotations

import io
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from core.simulation import format_perubahan


def buat_pdf_bytes(payload: Dict[str, Any]) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.6 * cm,
        rightMargin=1.6 * cm,
        topMargin=1.4 * cm,
        bottomMargin=1.4 * cm,
        title="Laporan Analisis Proyek PERT/CPM",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Judul", parent=styles["Heading1"], alignment=TA_CENTER, fontSize=16, spaceAfter=8))
    styles.add(ParagraphStyle(name="Sub", parent=styles["Heading2"], fontSize=12, spaceBefore=10, spaceAfter=6))
    styles.add(ParagraphStyle(name="BodyID", parent=styles["Normal"], fontSize=9, leading=12, alignment=TA_JUSTIFY))
    styles.add(ParagraphStyle(name="Kecil", parent=styles["Normal"], fontSize=8, leading=11))
    styles.add(ParagraphStyle(name="CenterKecil", parent=styles["Normal"], fontSize=8, alignment=TA_CENTER))

    story: List[Any] = []
    info = payload["project"]
    unit = payload.get("time_unit", "hari")

    story.append(Paragraph("Laporan Analisis Proyek — PERT, CPM, dan Gantt Chart", styles["Judul"]))
    story.append(Paragraph(
        f"{_esc(info.get('name', '-'))} ({_esc(info.get('id', '-'))})",
        styles["CenterKecil"],
    ))
    story.append(Spacer(1, 8))

    story.append(Paragraph("1. Informasi Proyek", styles["Sub"]))
    story.append(_tabel([
        ["ID", _esc(info.get("id"))],
        ["Nama", _esc(info.get("name"))],
        ["Deskripsi", _esc(info.get("description") or "-")],
        ["Tanggal mulai", _esc(info.get("start_date") or "-")],
        ["Target", f"{info.get('target')} {unit}"],
        ["Satuan waktu", unit],
    ], col_widths=[4 * cm, 13 * cm]))

    story.append(Paragraph("2. Daftar Aktivitas dan Predecessor", styles["Sub"]))
    act_rows = [["ID", "Nama", "Predecessor", "Durasi", "a", "m", "b"]]
    for act in payload.get("activities") or []:
        preds = ", ".join(act.get("predecessors") or []) or "(awal)"
        act_rows.append([
            act["id"], _esc(act.get("name")), preds,
            str(act.get("duration")), str(act.get("a")), str(act.get("m")), str(act.get("b")),
        ])
    if len(act_rows) == 1:
        act_rows.append(["-", "Belum ada aktivitas", "-", "-", "-", "-", "-"])
    story.append(_tabel(act_rows, header=True))

    cpm = payload.get("cpm")
    if cpm:
        story.append(Paragraph("3. Hasil CPM", styles["Sub"]))
        story.append(Paragraph(
            f"Durasi proyek = {cpm['durasi_proyek']} {unit}. "
            f"Aktivitas kritis: {', '.join(cpm['aktivitas_kritis']) or '-'}.",
            styles["BodyID"],
        ))
        cpm_rows = [["ID", "Nama", "D", "ES", "EF", "LS", "LF", "Slack", "Status"]]
        for row in payload.get("tabel_cpm") or []:
            cpm_rows.append([
                row["id"], _esc(row.get("name")), str(row.get("duration")),
                _n(row["ES"]), _n(row["EF"]), _n(row["LS"]), _n(row["LF"]), _n(row["slack"]),
                "Kritis" if row["kritis"] else "Nonkritis",
            ])
        story.append(_tabel(cpm_rows, header=True))

        story.append(Paragraph("Jalur kritis", styles["Heading3"]))
        for item in payload.get("jalur_kritis") or []:
            story.append(Paragraph(
                f"- {item['jalur']} (durasi {item['durasi']} {unit})",
                styles["BodyID"],
            ))

    pert = payload.get("pert")
    if pert:
        story.append(Paragraph("4. Hasil PERT", styles["Sub"]))
        ztxt = "-" if pert.get("z_score") is None else f"{pert['z_score']:.4f}"
        story.append(Paragraph(
            f"TEp = {pert['te_proyek']:.4f} {unit}; σp = {pert['sigma_proyek']:.4f}; "
            f"Z = {ztxt}; P(T ≤ {pert['target']}) = {pert['persentase_probabilitas']:.2f}%.",
            styles["BodyID"],
        ))
        story.append(Paragraph(_esc(pert.get("interpretasi", "")), styles["BodyID"]))
        pert_rows = [["ID", "TE", "Varians", "σ"]]
        for aid, row in (pert.get("tabel_aktivitas") or {}).items():
            pert_rows.append([aid, f"{row['te']:.4f}", f"{row['varians']:.4f}", f"{row['standar_deviasi']:.4f}"])
        story.append(_tabel(pert_rows, header=True))

    story.append(Paragraph("5. Gantt Chart", styles["Sub"]))
    png = payload.get("gantt_png")
    if png:
        img = Image(io.BytesIO(png), width=16.5 * cm, height=8.5 * cm)
        story.append(img)
    else:
        story.append(Paragraph("Gambar Gantt Chart tidak tersedia pada ekspor ini.", styles["Kecil"]))

    story.append(Paragraph("6. Simulasi dan Perbandingan Jadwal", styles["Sub"]))
    scenarios = payload.get("scenarios") or []
    if not scenarios:
        story.append(Paragraph("Tidak ada skenario yang dipilih untuk laporan ini.", styles["BodyID"]))
    for item in scenarios:
        sc = item["scenario"]
        band = item["perbandingan"]
        story.append(Paragraph(f"{_esc(sc.get('name'))} ({item['tipe_label']})", styles["Heading3"]))
        for ch in sc.get("changes") or []:
            story.append(Paragraph(
                f"- {_esc(format_perubahan(ch, payload.get('time_unit', 'hari')))}",
                styles["Kecil"],
            ))
        story.append(Paragraph(_esc(band.get("ringkasan", "")), styles["BodyID"]))

    if payload.get("sensitivitas"):
        story.append(Paragraph("Analisis sensitivitas (+1 satuan durasi)", styles["Heading3"]))
        s_rows = [["ID", "Kritis?", "Slack", "Δ Durasi proyek"]]
        for row in payload["sensitivitas"]:
            s_rows.append([
                row["id"],
                "Ya" if row["kritis"] else "Tidak",
                _n(row["slack"]),
                _n(row["delta_durasi"]),
            ])
        story.append(_tabel(s_rows, header=True))

    notes = payload.get("report_notes") or {}
    story.append(Paragraph("7. Kesimpulan dan Rekomendasi", styles["Sub"]))
    story.append(Paragraph("<b>Kesimpulan</b>", styles["BodyID"]))
    story.append(Paragraph(_esc(notes.get("conclusion") or "(belum diisi)"), styles["BodyID"]))
    story.append(Paragraph("<b>Rekomendasi</b>", styles["BodyID"]))
    story.append(Paragraph(_esc(notes.get("recommendation") or "(belum diisi)"), styles["BodyID"]))

    doc.build(story)
    return buffer.getvalue()


def _esc(text) -> str:
    if text is None:
        return ""
    s = str(text)
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("→", "-&gt;")


def _n(value) -> str:
    try:
        f = float(value)
    except (TypeError, ValueError):
        return str(value)
    if abs(f - round(f)) < 1e-9:
        return str(int(round(f)))
    return f"{f:.2f}"


def _tabel(rows: List[List[str]], header: bool = False, col_widths=None) -> Table:
    tbl = Table(rows, colWidths=col_widths, repeatRows=1 if header else 0)
    style = [
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#94a3b8")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    if header:
        style += [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ]
    tbl.setStyle(TableStyle(style))
    return tbl
