"""
tests/test_viz_network.py — Unit test untuk modul visualisasi diagram AON (viz/network.py).

Menguji:
1. Pembuatan diagram AON dengan data kosong.
2. Pembuatan diagram AON dengan data soal UAS (A, B, C, D).
3. Keberadaan atribut interaktif Plotly (elemen HTML, tooltip hover, penanda kritis).
4. Dukungan tema terang dan gelap.
"""

import pytest
from viz.network import buat_diagram_aon


DATA_SOAL_NETWORK = [
    {"id": "A", "name": "Aktivitas A", "predecessors": [], "duration": 3, "a": 2, "m": 3, "b": 5},
    {"id": "B", "name": "Aktivitas B", "predecessors": ["A"], "duration": 4, "a": 3, "m": 4, "b": 6},
    {"id": "C", "name": "Aktivitas C", "predecessors": ["A"], "duration": 3, "a": 2, "m": 3, "b": 5},
    {"id": "D", "name": "Aktivitas D", "predecessors": ["B", "C"], "duration": 5, "a": 4, "m": 5, "b": 7},
]


class TestDiagramAON:
    """Tes fungsi buat_diagram_aon."""

    def test_data_kosong(self):
        """Data aktivitas kosong menghasilkan pesan fallback aman."""
        html = buat_diagram_aon([])
        assert "Tidak ada aktivitas" in html

    def test_diagram_soal_terbentuk(self):
        """Diagram dengan data soal menghasilkan HTML Plotly yang valid."""
        html = buat_diagram_aon(DATA_SOAL_NETWORK)
        assert "<div" in html
        assert "plotly" in html.lower() or "scatter" in html.lower()

    def test_node_dan_info_tercantum(self):
        """HTML harus memuat nama node dan informasi waktu CPM."""
        html = buat_diagram_aon(DATA_SOAL_NETWORK)
        # Harus memuat label node A, B, C, D
        assert "A" in html
        assert "B" in html
        assert "C" in html
        assert "D" in html
        # Harus memuat tooltip informasi waktu
        assert "Early Start" in html or "ES" in html
        assert "Early Finish" in html or "EF" in html
        assert "Slack" in html
        assert "KRITIS" in html

    def test_dukungan_tema(self):
        """Diagram dapat dibuat dengan tema terang dan gelap tanpa error."""
        html_light = buat_diagram_aon(DATA_SOAL_NETWORK, theme='light')
        html_dark = buat_diagram_aon(DATA_SOAL_NETWORK, theme='dark')
        assert len(html_light) > 500
        assert len(html_dark) > 500
