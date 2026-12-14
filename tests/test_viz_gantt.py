"""
tests/test_viz_gantt.py — Unit test untuk modul visualisasi Gantt Chart (viz/gantt.py).

Menguji:
1. Pembuatan figure Gantt dengan data kosong dan data valid.
2. Atribut visual Gantt: Start = ES, Durasi = EF - ES, Urutan topologis.
3. Pembeda trace kritis dan non-kritis.
4. Ekspor HTML mandiri.
5. Ekspor PNG bytes.
"""

import pytest
from viz.gantt import (
    buat_gantt_figure, render_gantt_html_div,
    ekspor_gantt_html_standalone, ekspor_gantt_png_bytes
)


DATA_SOAL_GANTT = [
    {"id": "A", "name": "Analisis", "predecessors": [], "duration": 3, "a": 2, "m": 3, "b": 5},
    {"id": "B", "name": "Desain", "predecessors": ["A"], "duration": 4, "a": 3, "m": 4, "b": 6},
    {"id": "C", "name": "Prototipe", "predecessors": ["A"], "duration": 3, "a": 2, "m": 3, "b": 5},
    {"id": "D", "name": "Testing", "predecessors": ["B", "C"], "duration": 5, "a": 4, "m": 5, "b": 7},
]


class TestGanttFigure:
    """Tes pembuatan figure Gantt Chart Plotly."""

    def test_gantt_data_kosong(self):
        fig = buat_gantt_figure([])
        assert fig is not None

    def test_gantt_data_soal_properties(self):
        fig = buat_gantt_figure(DATA_SOAL_GANTT, time_unit='hari')
        # Harus memiliki minimal 2 trace: Non-Kritis dan Kritis
        trace_names = [t.name for t in fig.data]
        assert any("Kritis" in name for name in trace_names)
        assert any("Non-Kritis" in name for name in trace_names)

        # Cek yaxis autorange reversed dan categoryarray sesuai urutan topologis
        assert fig.layout.yaxis.autorange == "reversed"
        assert fig.layout.yaxis.categoryorder == "array"
        assert list(fig.layout.yaxis.categoryarray) == [
            "A — Analisis",
            "B — Desain",
            "C — Prototipe",
            "D — Testing",
        ]

    def test_gantt_durasi_panjang_tick_tidak_bertumpuk(self):
        data_panjang = [
            {"id": "A", "name": "Tahap 1", "predecessors": [], "duration": 60, "a": 50, "m": 60, "b": 70},
            {"id": "B", "name": "Tahap 2", "predecessors": ["A"], "duration": 50, "a": 40, "m": 50, "b": 60},
        ]
        fig = buat_gantt_figure(data_panjang, time_unit='hari')
        assert fig.layout.xaxis.dtick == 10

    def test_gantt_mode_late_ls_lf(self):
        fig_es = buat_gantt_figure(DATA_SOAL_GANTT, time_unit='hari', mode='early')
        fig_ls = buat_gantt_figure(DATA_SOAL_GANTT, time_unit='hari', mode='late')
        assert "ES–EF" in fig_es.layout.title.text
        assert "LS–LF" in fig_ls.layout.title.text
        non_crit_es = next(t for t in fig_es.data if "Non-Kritis" in t.name)
        non_crit_ls = next(t for t in fig_ls.data if "Non-Kritis" in t.name)
        assert list(non_crit_es.base) == [3.0]
        assert list(non_crit_ls.base) == [4.0]
        assert list(non_crit_ls.x) == [3.0]

    def test_render_html_div(self):
        fig = buat_gantt_figure(DATA_SOAL_GANTT)
        div = render_gantt_html_div(fig)
        assert "<div" in div
        assert "plotly" in div.lower()

    def test_ekspor_html_standalone(self):
        fig = buat_gantt_figure(DATA_SOAL_GANTT)
        html = ekspor_gantt_html_standalone(fig, project_name="Test UAS")
        assert "<html" in html
        assert "<head>" in html
        assert "Test UAS" in html or "Gantt" in html

    def test_ekspor_png_bytes(self):
        fig = buat_gantt_figure(DATA_SOAL_GANTT)
        png_data = ekspor_gantt_png_bytes(fig)
        assert isinstance(png_data, bytes)
        assert len(png_data) > 0
        # Header file PNG: 89 50 4E 47 0D 0A 1A 0A
        assert png_data.startswith(b'\x89PNG\r\n\x1a\n')
