"""
tests/test_pert.py — Unit test untuk modul PERT (Program Evaluation and Review Technique).

Menguji:
1. Perhitungan parameter TE, varians, dan standar deviasi.
2. Perhitungan probabilitas normal Φ(Z) dengan math.erf.
3. Analisis PERT lengkap dengan data soal UAS.
4. Kasus khusus varians 0 / deterministik.
5. Pendekatan konservatif multi-jalur kritis PERT.
6. Deteksi dan penjelasan perbedaan jalur kritis CPM vs PERT.
7. Teks interpretasi dan batasan asumsi.
"""

import math
import pytest
from core.pert import (
    hitung_parameter_aktivitas_pert,
    hitung_probabilitas_normal,
    analisis_pert,
)
from core.cpm import EPSILON


# ============================================================
# 1. Parameter Aktivitas Tunggal
# ============================================================

class TestParameterAktivitasPert:
    """Tes rumus TE = (a + 4m + b)/6 dan varians = ((b - a)/6)^2."""

    def test_nilai_simetris(self):
        """Uji nilai simetris: a=2, m=4, b=6 -> TE=4, var=(4/6)^2=4/9."""
        param = hitung_parameter_aktivitas_pert(2.0, 4.0, 6.0)
        assert abs(param["te"] - 4.0) < EPSILON
        expected_var = (4.0 / 6.0) ** 2
        assert abs(param["varians"] - expected_var) < EPSILON
        assert abs(param["standar_deviasi"] - (4.0 / 6.0)) < EPSILON

    def test_nilai_asimetris(self):
        """Uji nilai condong pesimis: a=1, m=2, b=9 -> TE=(1 + 8 + 9)/6 = 3.0."""
        param = hitung_parameter_aktivitas_pert(1.0, 2.0, 9.0)
        assert abs(param["te"] - 3.0) < EPSILON
        expected_var = (8.0 / 6.0) ** 2
        assert abs(param["varians"] - expected_var) < EPSILON

    def test_nilai_sama_deterministik(self):
        """Jika a == m == b, varians harus 0 dan TE = m."""
        param = hitung_parameter_aktivitas_pert(5.0, 5.0, 5.0)
        assert abs(param["te"] - 5.0) < EPSILON
        assert abs(param["varians"] - 0.0) < EPSILON
        assert abs(param["standar_deviasi"] - 0.0) < EPSILON


# ============================================================
# 2. Distribusi Normal Φ(Z)
# ============================================================

class TestProbabilitasNormal:
    """Tes fungsi distribusi normal Φ(Z) menggunakan math.erf."""

    def test_z_nol(self):
        """Φ(0) harus tepat 0.5 (50%)."""
        assert abs(hitung_probabilitas_normal(0.0) - 0.5) < EPSILON

    def test_z_satu(self):
        """Φ(1) ≈ 0.8413447."""
        p = hitung_probabilitas_normal(1.0)
        assert abs(p - 0.8413447) < 1e-5

    def test_z_minus_satu(self):
        """Φ(-1) = 1 - Φ(1) ≈ 0.158655."""
        p = hitung_probabilitas_normal(-1.0)
        assert abs(p - 0.158655) < 1e-4

    def test_z_ekstrem_positif(self):
        """Z sangat besar (misal 5.0) mendekati 1.0."""
        p = hitung_probabilitas_normal(5.0)
        assert abs(p - 1.0) < 1e-5

    def test_z_ekstrem_negatif(self):
        """Z sangat kecil (misal -5.0) mendekati 0.0."""
        p = hitung_probabilitas_normal(-5.0)
        assert abs(p - 0.0) < 1e-5


# ============================================================
# 3. Analisis PERT dengan Data Soal UAS
# ============================================================

DATA_SOAL_PERT = [
    {"id": "A", "name": "Analisis", "predecessors": [], "duration": 3,
     "a": 2, "m": 3, "b": 5},
    {"id": "B", "name": "Desain", "predecessors": ["A"], "duration": 4,
     "a": 3, "m": 4, "b": 6},
    {"id": "C", "name": "Koding Prototype", "predecessors": ["A"], "duration": 3,
     "a": 2, "m": 3, "b": 5},
    {"id": "D", "name": "Pengujian", "predecessors": ["B", "C"], "duration": 5,
     "a": 4, "m": 5, "b": 7},
]


class TestAnalisisPertDataSoal:
    """Uji analisis PERT lengkap dengan data soal UAS."""

    def setup_method(self):
        # Target penyelesaian T = 13.0
        self.target = 13.0
        self.res = analisis_pert(DATA_SOAL_PERT, target=self.target)

    def test_te_setiap_aktivitas(self):
        # TE A = (2 + 12 + 5)/6 = 19/6
        assert abs(self.res["tabel_aktivitas"]["A"]["te"] - (19.0 / 6.0)) < EPSILON
        # TE B = (3 + 16 + 6)/6 = 25/6
        assert abs(self.res["tabel_aktivitas"]["B"]["te"] - (25.0 / 6.0)) < EPSILON
        # TE C = (2 + 12 + 5)/6 = 19/6
        assert abs(self.res["tabel_aktivitas"]["C"]["te"] - (19.0 / 6.0)) < EPSILON
        # TE D = (4 + 20 + 7)/6 = 31/6
        assert abs(self.res["tabel_aktivitas"]["D"]["te"] - (31.0 / 6.0)) < EPSILON

    def test_te_proyek(self):
        # TEp = TE(A) + TE(B) + TE(D) = 19/6 + 25/6 + 31/6 = 75/6 = 12.5
        assert abs(self.res["te_proyek"] - 12.5) < EPSILON

    def test_varians_proyek(self):
        # var(A) = ((5-2)/6)^2 = (3/6)^2 = 0.25
        # var(B) = ((6-3)/6)^2 = (3/6)^2 = 0.25
        # var(D) = ((7-4)/6)^2 = (3/6)^2 = 0.25
        # varians total jalur kritis = 0.75
        assert abs(self.res["varians_proyek"] - 0.75) < EPSILON
        assert abs(self.res["sigma_proyek"] - math.sqrt(0.75)) < EPSILON

    def test_z_score_dan_probabilitas(self):
        # Z = (13 - 12.5) / sqrt(0.75) = 0.5 / 0.866025 = 0.577350
        expected_z = 0.5 / math.sqrt(0.75)
        assert abs(self.res["z_score"] - expected_z) < EPSILON
        expected_p = hitung_probabilitas_normal(expected_z)
        assert abs(self.res["probabilitas"] - expected_p) < EPSILON
        assert 71.0 < self.res["persentase_probabilitas"] < 72.5

    def test_jalur_kritis_pert(self):
        assert self.res["jalur_kritis_pert"] == [["A", "B", "D"]]
        assert self.res["jalur_sama"] is True

    def test_interpretasi_tersedia(self):
        assert "probabilitas proyek dapat diselesaikan" in self.res["interpretasi"].lower()
        assert len(self.res["asumsi_dan_keterbatasan"]) == 4


# ============================================================
# 4. Kasus Khusus Varians 0
# ============================================================

class TestKasusKhususVariansNol:
    """Tes jika sigma_p = 0."""

    def test_target_tercapai_varians_nol(self):
        """T >= TEp saat sigma_p = 0 menghasilkan 100% (1.0)."""
        data = [
            {"id": "A", "predecessors": [], "duration": 4, "a": 4, "m": 4, "b": 4},
            {"id": "B", "predecessors": ["A"], "duration": 6, "a": 6, "m": 6, "b": 6},
        ]
        res = analisis_pert(data, target=10.0)  # T == TEp = 10
        assert res["sigma_proyek"] == 0.0
        assert res["probabilitas"] == 1.0
        assert res["persentase_probabilitas"] == 100.0
        assert res["catatan_kasus_khusus"] is not None
        assert "100%" in res["catatan_kasus_khusus"]

    def test_target_gagal_varians_nol(self):
        """T < TEp saat sigma_p = 0 menghasilkan 0% (0.0)."""
        data = [
            {"id": "A", "predecessors": [], "duration": 4, "a": 4, "m": 4, "b": 4},
            {"id": "B", "predecessors": ["A"], "duration": 6, "a": 6, "m": 6, "b": 6},
        ]
        res = analisis_pert(data, target=8.0)  # T < TEp (10)
        assert res["sigma_proyek"] == 0.0
        assert res["probabilitas"] == 0.0
        assert res["persentase_probabilitas"] == 0.0
        assert res["catatan_kasus_khusus"] is not None
        assert "0%" in res["catatan_kasus_khusus"]


# ============================================================
# 5. Multi-Jalur Kritis PERT — Pendekatan Konservatif
# ============================================================

class TestMultiJalurKritisKonservatif:
    """Tes pemilihan varians terbesar pada kasus multi-jalur kritis."""

    def test_memilih_varians_terbesar(self):
        # Jalur 1: A -> C (TE = 5 + 5 = 10, var = 0.1 + 0.1 = 0.2)
        # Jalur 2: B -> D (TE = 5 + 5 = 10, var = 1.0 + 1.0 = 2.0)
        data = [
            # Jalur 1 (varians kecil)
            {"id": "A", "predecessors": [], "duration": 5, "a": 4.5, "m": 5.0, "b": 5.5},
            {"id": "C", "predecessors": ["A"], "duration": 5, "a": 4.5, "m": 5.0, "b": 5.5},
            # Jalur 2 (varians besar)
            {"id": "B", "predecessors": [], "duration": 5, "a": 2.0, "m": 5.0, "b": 8.0},
            {"id": "D", "predecessors": ["B"], "duration": 5, "a": 2.0, "m": 5.0, "b": 8.0},
        ]
        res = analisis_pert(data, target=11.0)
        assert len(res["jalur_kritis_pert"]) == 2
        # Varians proyek harus diambil dari jalur B -> D (yang lebih besar)
        var_jalur_b_d = res["tabel_aktivitas"]["B"]["varians"] + res["tabel_aktivitas"]["D"]["varians"]
        assert abs(res["varians_proyek"] - var_jalur_b_d) < EPSILON
        assert res["jalur_terpilih"] == ["B", "D"]
        assert res["catatan_multi_jalur"] is not None
        assert "konservatif" in res["catatan_multi_jalur"].lower()


# ============================================================
# 6. Perbedaan Jalur Kritis CPM vs PERT
# ============================================================

class TestPerbedaanJalurKritisCpmPert:
    """Tes skenario ketika jalur kritis CPM berbeda dari PERT."""

    def test_perbedaan_terdeteksi(self):
        # Jalur 1: A -> B
        #   Durasi CPM: 4 + 4 = 8
        #   PERT a,m,b: A(4,4,4), B(4,4,4) -> TE = 8
        # Jalur 2: C -> D
        #   Durasi CPM: 3 + 4 = 7 (di CPM kalah panjang dari Jalur 1)
        #   PERT a,m,b: C(3,3,15) -> TE = (3 + 12 + 15)/6 = 5.0
        #               D(4,4,10) -> TE = (4 + 16 + 10)/6 = 5.0
        #   -> Total TE Jalur 2 = 5 + 5 = 10 > 8!
        # Maka di CPM jalur kritis adalah A->B, di PERT beralih ke C->D!
        data = [
            {"id": "A", "predecessors": [], "duration": 4, "a": 4, "m": 4, "b": 4},
            {"id": "B", "predecessors": ["A"], "duration": 4, "a": 4, "m": 4, "b": 4},
            {"id": "C", "predecessors": [], "duration": 3, "a": 3, "m": 3, "b": 15},
            {"id": "D", "predecessors": ["C"], "duration": 4, "a": 4, "m": 4, "b": 10},
        ]
        res = analisis_pert(data, target=10.0)
        assert res["cpm_reguler"]["jalur_kritis"] == [["A", "B"]]
        assert res["jalur_kritis_pert"] == [["C", "D"]]
        assert res["jalur_sama"] is False
        assert res["penjelasan_perbedaan"] is not None
        assert "berbeda" in res["penjelasan_perbedaan"].lower()


# ============================================================
# 7. Error Handling
# ============================================================

class TestErrorHandlingPert:
    def test_aktivitas_kosong(self):
        with pytest.raises(ValueError, match="Tidak ada aktivitas"):
            analisis_pert([], target=10.0)


class TestKurvaNormalPert:
    def test_kurva_normal_terbentuk(self):
        from viz.pert_chart import buat_kurva_pert_figure, render_kurva_pert_html_div

        data = [
            {"id": "A", "predecessors": [], "duration": 3, "a": 2, "m": 3, "b": 5},
            {"id": "B", "predecessors": ["A"], "duration": 4, "a": 3, "m": 4, "b": 6},
        ]
        res = analisis_pert(data, target=8.0)
        fig = buat_kurva_pert_figure(res, time_unit="hari")
        assert len(fig.data) == 2
        assert "Kurva Distribusi Normal PERT" in fig.layout.title.text
        html = render_kurva_pert_html_div(fig)
        assert "plotly" in html.lower()

    def test_kurva_kasus_varians_nol(self):
        from viz.pert_chart import buat_kurva_pert_figure

        data = [
            {"id": "A", "predecessors": [], "duration": 4, "a": 4, "m": 4, "b": 4},
        ]
        res = analisis_pert(data, target=5.0)
        fig = buat_kurva_pert_figure(res, time_unit="hari")
        assert len(fig.data) == 0
        assert len(fig.layout.annotations) >= 1
