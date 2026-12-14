"""
reports/excel_report.py — Ekspor laporan Excel.
Sheet: Proyek, Aktivitas, CPM, PERT, Jalur Kritis, Simulasi, Perbandingan.
"""

from __future__ import annotations

import io
from typing import Any, Dict

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from core.simulation import MODE_PERUBAHAN


HEADER_FILL = PatternFill("solid", fgColor="1E293B")
HEADER_FONT = Font(bold=True, color="FFFFFF")
CRIT_FILL = PatternFill("solid", fgColor="FECACA")


def buat_xlsx_bytes(payload: Dict[str, Any]) -> bytes:
    wb = Workbook()
    _sheet_proyek(wb.active, payload)
    _sheet_aktivitas(wb.create_sheet("Aktivitas"), payload)
    _sheet_cpm(wb.create_sheet("CPM"), payload)
    _sheet_pert(wb.create_sheet("PERT"), payload)
    _sheet_jalur(wb.create_sheet("Jalur Kritis"), payload)
    _sheet_simulasi(wb.create_sheet("Simulasi"), payload)
    _sheet_perbandingan(wb.create_sheet("Perbandingan"), payload)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _header(ws, values):
    ws.append(values)
    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(wrap_text=True)


def _autosize(ws, min_width=12, max_width=42):
    for col in ws.columns:
        letter = get_column_letter(col[0].column)
        length = 0
        for cell in col:
            if cell.value is not None:
                length = max(length, min(len(str(cell.value)), max_width))
        ws.column_dimensions[letter].width = max(min_width, length + 2)


def _sheet_proyek(ws, payload):
    ws.title = "Proyek"
    info = payload["project"]
    notes = payload.get("report_notes") or {}
    _header(ws, ["Field", "Nilai"])
    rows = [
        ("ID", info.get("id")),
        ("Nama", info.get("name")),
        ("Deskripsi", info.get("description")),
        ("Tanggal mulai", info.get("start_date")),
        ("Target", info.get("target")),
        ("Satuan waktu", payload.get("time_unit")),
        ("Kesimpulan", notes.get("conclusion")),
        ("Rekomendasi", notes.get("recommendation")),
    ]
    for k, v in rows:
        ws.append([k, v if v not in (None, "") else "-"])
    _autosize(ws)


def _sheet_aktivitas(ws, payload):
    _header(ws, ["ID", "Nama", "Predecessor", "Durasi CPM", "a", "m", "b"])
    for act in payload.get("activities") or []:
        ws.append([
            act.get("id"),
            act.get("name"),
            ", ".join(act.get("predecessors") or []),
            act.get("duration"),
            act.get("a"),
            act.get("m"),
            act.get("b"),
        ])
    _autosize(ws)


def _sheet_cpm(ws, payload):
    _header(ws, ["ID", "Nama", "Durasi", "ES", "EF", "LS", "LF", "Slack", "Kritis"])
    for row in payload.get("tabel_cpm") or []:
        ws.append([
            row.get("id"), row.get("name"), row.get("duration"),
            row.get("ES"), row.get("EF"), row.get("LS"), row.get("LF"),
            row.get("slack"), "Ya" if row.get("kritis") else "Tidak",
        ])
        if row.get("kritis"):
            for cell in ws[ws.max_row]:
                cell.fill = CRIT_FILL
    cpm = payload.get("cpm") or {}
    ws.append([])
    ws.append(["Durasi proyek", cpm.get("durasi_proyek")])
    _autosize(ws)


def _sheet_pert(ws, payload):
    pert = payload.get("pert") or {}
    _header(ws, ["ID", "Nama", "a", "m", "b", "TE", "Varians", "Standar deviasi"])
    for row in (pert.get("tabel_aktivitas") or {}).values():
        ws.append([
            row.get("id"), row.get("name"), row.get("a"), row.get("m"), row.get("b"),
            row.get("te"), row.get("varians"), row.get("standar_deviasi"),
        ])
    ws.append([])
    ws.append(["TEp", pert.get("te_proyek")])
    ws.append(["Varians proyek", pert.get("varians_proyek")])
    ws.append(["Sigma p", pert.get("sigma_proyek")])
    ws.append(["Target", pert.get("target")])
    ws.append(["Z", pert.get("z_score")])
    ws.append(["Probabilitas", pert.get("probabilitas")])
    ws.append(["Interpretasi", pert.get("interpretasi")])
    _autosize(ws, max_width=60)


def _sheet_jalur(ws, payload):
    _header(ws, ["Sumber", "Jalur", "Durasi"])
    cpm = payload.get("cpm") or {}
    for item in payload.get("jalur_kritis") or []:
        ws.append(["CPM", item.get("jalur"), item.get("durasi")])
    pert = payload.get("pert") or {}
    for info in pert.get("semua_info_jalur") or []:
        ws.append(["PERT", info.get("jalur_teks"), pert.get("te_proyek")])
    _autosize(ws)


def _sheet_simulasi(ws, payload):
    _header(ws, ["ID Skenario", "Nama", "Tipe", "Aktivitas", "Perubahan", "Nilai lama", "Nilai baru",
                 "Durasi awal", "Durasi skenario", "Selisih"])
    for item in payload.get("scenarios") or []:
        sc = item["scenario"]
        band = item["perbandingan"]
        changes = sc.get("changes") or [{}]
        for ch in changes:
            mode = ch.get("mode")
            field_label = MODE_PERUBAHAN.get(mode, ch.get("field")) if mode else ch.get("field")
            ws.append([
                sc.get("id"), sc.get("name"), item.get("tipe_label"),
                ch.get("activity_id"), field_label, ch.get("old"), ch.get("new"),
                band.get("durasi_awal"), band.get("durasi_baru"), band.get("selisih_durasi"),
            ])
    _autosize(ws)


def _sheet_perbandingan(ws, payload):
    _header(ws, [
        "Skenario", "ID", "Nama", "ES awal", "ES baru", "Δ ES",
        "EF awal", "EF baru", "Δ EF", "Slack awal", "Slack baru", "Δ Slack",
        "Kritis awal", "Kritis baru", "Status berubah", "Ringkasan",
    ])
    for item in payload.get("scenarios") or []:
        sc = item["scenario"]
        band = item["perbandingan"]
        ringkasan = band.get("ringkasan", "")
        for row in band.get("per_aktivitas") or []:
            ws.append([
                sc.get("id"), row.get("id"), row.get("name"),
                row.get("ES_awal"), row.get("ES_baru"), row.get("delta_ES"),
                row.get("EF_awal"), row.get("EF_baru"), row.get("delta_EF"),
                row.get("slack_awal"), row.get("slack_baru"), row.get("delta_slack"),
                "Ya" if row.get("kritis_awal") else "Tidak",
                "Ya" if row.get("kritis_baru") else "Tidak",
                "Ya" if row.get("status_berubah") else "Tidak",
                ringkasan,
            ])
    ws.append([])
    ws.append(["Analisis sensitivitas"])
    ws.append(["ID", "Nama", "Kritis", "Slack", "Durasi proyek jika +1", "Δ Durasi"])
    for row in payload.get("sensitivitas") or []:
        ws.append([
            row.get("id"), row.get("name"),
            "Ya" if row.get("kritis") else "Tidak",
            row.get("slack"), row.get("durasi_proyek_baru"), row.get("delta_durasi"),
        ])
    _autosize(ws, max_width=50)
