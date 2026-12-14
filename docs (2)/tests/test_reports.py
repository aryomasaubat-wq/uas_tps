"""Tes ekspor PDF dan Excel."""

from io import BytesIO

from openpyxl import load_workbook

from core.models import buat_proyek_baru
from reports.data import kumpulkan_data_laporan
from reports.excel_report import buat_xlsx_bytes
from reports.pdf_report import buat_pdf_bytes
from tests.test_cpm import DATA_SOAL


def _proyek():
    data = buat_proyek_baru({
        "id": "PRJ-RPT",
        "name": "Proyek Laporan",
        "description": "Uji ekspor",
        "start_date": "2026-11-16",
        "target": 13,
        "time_unit": "hari",
    })
    data["activities"] = DATA_SOAL
    data["scenarios"] = [{
        "id": "S1",
        "name": "Nonkritis diperpanjang",
        "type": "noncritical_extend",
        "changes": [{"activity_id": "C", "field": "duration", "old": 3, "new": 4}],
    }]
    data["report_notes"] = {
        "conclusion": "Durasi 12 hari.",
        "recommendation": "Jaga jalur A-B-D.",
    }
    return data


class TestEksporLaporan:
    def test_pdf_terbentuk_dan_berisi_hasil(self):
        payload = kumpulkan_data_laporan(_proyek(), include_gantt=False)
        raw = buat_pdf_bytes(payload)
        assert raw.startswith(b"%PDF")
        assert len(raw) > 500
        assert payload["cpm"]["durasi_proyek"] == 12
        assert "Durasi 12 hari." in payload["report_notes"]["conclusion"]

    def test_excel_sheet_dan_isi(self):
        payload = kumpulkan_data_laporan(_proyek(), include_gantt=False)
        raw = buat_xlsx_bytes(payload)
        assert len(raw) > 500
        wb = load_workbook(BytesIO(raw))
        expected = {
            "Proyek", "Aktivitas", "CPM", "PERT",
            "Jalur Kritis", "Simulasi", "Perbandingan",
        }
        assert expected <= set(wb.sheetnames)
        assert wb["Proyek"]["B2"].value == "PRJ-RPT"
        assert wb["Aktivitas"].max_row >= 5
        assert wb["CPM"]["A2"].value == "A"
        teks = " ".join(
            str(c.value) for row in wb["PERT"].iter_rows(values_only=False) for c in row if c.value
        )
        assert "12.5" in teks or "12.50" in teks
