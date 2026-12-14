"""
tests/test_cpm.py — Tes algoritma CPM: forward/backward pass, slack, jalur kritis.

Data uji utama (dari soal):
    A(3,-), B(4,A), C(3,A), D(5,B)
    Hasil: A(0,3,0,3,0), B(3,7,3,7,0), C(3,6,4,7,1), D(7,12,7,12,0)
    Durasi proyek: 12
    Jalur kritis: A → B → D
"""

import pytest
from core.cpm import hitung_cpm, format_hasil_cpm, format_jalur_kritis, EPSILON


# ============================================================
# Data uji: soal UAS A(3,-), B(4,A), C(3,A), D(5,B)
# ============================================================

DATA_SOAL = [
    # Data soal UAS: A(3,-), B(4,A), C(3,A), D(5,B,C)
    # Catatan: D bergantung pada B DAN C agar hasil C(3,6,4,7,1) benar.
    # Jika D hanya bergantung B, maka C tanpa successor → LF=12, slack=6.
    {"id": "A", "name": "Aktivitas A", "predecessors": [], "duration": 3,
     "a": 2, "m": 3, "b": 5},
    {"id": "B", "name": "Aktivitas B", "predecessors": ["A"], "duration": 4,
     "a": 3, "m": 4, "b": 6},
    {"id": "C", "name": "Aktivitas C", "predecessors": ["A"], "duration": 3,
     "a": 2, "m": 3, "b": 5},
    {"id": "D", "name": "Aktivitas D", "predecessors": ["B", "C"], "duration": 5,
     "a": 4, "m": 5, "b": 7},
]


class TestHitungCPMDataSoal:
    """Tes CPM dengan data soal UAS."""

    def setup_method(self):
        """Hitung CPM sekali untuk semua tes di kelas ini."""
        self.result = hitung_cpm(DATA_SOAL)
        self.hasil = self.result["hasil"]

    def test_durasi_proyek(self):
        """Durasi proyek harus 12."""
        assert self.result["durasi_proyek"] == 12.0

    # --- Aktivitas A: ES=0, EF=3, LS=0, LF=3, slack=0 ---
    def test_A_ES(self):
        assert self.hasil["A"]["ES"] == 0.0

    def test_A_EF(self):
        assert self.hasil["A"]["EF"] == 3.0

    def test_A_LS(self):
        assert self.hasil["A"]["LS"] == 0.0

    def test_A_LF(self):
        assert self.hasil["A"]["LF"] == 3.0

    def test_A_slack(self):
        assert abs(self.hasil["A"]["slack"]) < EPSILON

    def test_A_kritis(self):
        assert self.hasil["A"]["kritis"] is True

    # --- Aktivitas B: ES=3, EF=7, LS=3, LF=7, slack=0 ---
    def test_B_ES(self):
        assert self.hasil["B"]["ES"] == 3.0

    def test_B_EF(self):
        assert self.hasil["B"]["EF"] == 7.0

    def test_B_LS(self):
        assert self.hasil["B"]["LS"] == 3.0

    def test_B_LF(self):
        assert self.hasil["B"]["LF"] == 7.0

    def test_B_slack(self):
        assert abs(self.hasil["B"]["slack"]) < EPSILON

    def test_B_kritis(self):
        assert self.hasil["B"]["kritis"] is True

    # --- Aktivitas C: ES=3, EF=6, LS=4, LF=7, slack=1 ---
    def test_C_ES(self):
        assert self.hasil["C"]["ES"] == 3.0

    def test_C_EF(self):
        assert self.hasil["C"]["EF"] == 6.0

    def test_C_LS(self):
        assert self.hasil["C"]["LS"] == 4.0

    def test_C_LF(self):
        assert self.hasil["C"]["LF"] == 7.0

    def test_C_slack(self):
        assert self.hasil["C"]["slack"] == 1.0

    def test_C_tidak_kritis(self):
        assert self.hasil["C"]["kritis"] is False

    # --- Aktivitas D: ES=7, EF=12, LS=7, LF=12, slack=0 ---
    def test_D_ES(self):
        assert self.hasil["D"]["ES"] == 7.0

    def test_D_EF(self):
        assert self.hasil["D"]["EF"] == 12.0

    def test_D_LS(self):
        assert self.hasil["D"]["LS"] == 7.0

    def test_D_LF(self):
        assert self.hasil["D"]["LF"] == 12.0

    def test_D_slack(self):
        assert abs(self.hasil["D"]["slack"]) < EPSILON

    def test_D_kritis(self):
        assert self.hasil["D"]["kritis"] is True

    # --- Jalur kritis ---
    def test_jalur_kritis_satu(self):
        """Harus ada tepat satu jalur kritis: A → B → D."""
        assert len(self.result["jalur_kritis"]) == 1

    def test_jalur_kritis_isi(self):
        """Jalur kritis harus A → B → D."""
        assert self.result["jalur_kritis"][0] == ["A", "B", "D"]

    def test_aktivitas_kritis(self):
        """Aktivitas kritis: A, B, D."""
        assert set(self.result["aktivitas_kritis"]) == {"A", "B", "D"}

    def test_urutan_topologis_valid(self):
        """Urutan topologis harus menempatkan A sebelum B, C; B sebelum D."""
        urutan = self.result["urutan"]
        assert urutan.index("A") < urutan.index("B")
        assert urutan.index("A") < urutan.index("C")
        assert urutan.index("B") < urutan.index("D")


# ============================================================
# Data uji: dua jalur kritis (paralel)
# ============================================================

DATA_DUA_JALUR_KRITIS = [
    # A(5,-) → B(3,A), C(3,A)
    # B → D(4,B)
    # C → E(4,C)
    # Jalur 1: A→B→D = 5+3+4 = 12
    # Jalur 2: A→C→E = 5+3+4 = 12
    {"id": "A", "name": "A", "predecessors": [], "duration": 5},
    {"id": "B", "name": "B", "predecessors": ["A"], "duration": 3},
    {"id": "C", "name": "C", "predecessors": ["A"], "duration": 3},
    {"id": "D", "name": "D", "predecessors": ["B"], "duration": 4},
    {"id": "E", "name": "E", "predecessors": ["C"], "duration": 4},
]


class TestDuaJalurKritis:
    """Tes graf dengan dua jalur kritis paralel."""

    def setup_method(self):
        self.result = hitung_cpm(DATA_DUA_JALUR_KRITIS)

    def test_durasi_proyek(self):
        assert self.result["durasi_proyek"] == 12.0

    def test_jumlah_jalur_kritis(self):
        """Harus ada dua jalur kritis."""
        assert len(self.result["jalur_kritis"]) == 2

    def test_isi_jalur_kritis(self):
        """Jalur kritis: A→B→D dan A→C→E."""
        jalur_set = {tuple(j) for j in self.result["jalur_kritis"]}
        assert ("A", "B", "D") in jalur_set
        assert ("A", "C", "E") in jalur_set

    def test_semua_aktivitas_kritis(self):
        """Semua 5 aktivitas harus kritis."""
        assert set(self.result["aktivitas_kritis"]) == {"A", "B", "C", "D", "E"}

    def test_semua_slack_nol(self):
        """Semua aktivitas harus memiliki slack 0."""
        for aid, h in self.result["hasil"].items():
            assert abs(h["slack"]) < EPSILON, f"{aid} slack = {h['slack']}"


# ============================================================
# Data uji: multi aktivitas awal dan akhir
# ============================================================

DATA_MULTI_AWAL_AKHIR = [
    # Dua aktivitas awal: A(4), B(6)
    # C(3, A,B) — menunggu kedua selesai
    # D(2, A) — hanya dari A
    # Aktivitas akhir: C dan D
    # Forward: A: ES=0,EF=4; B: ES=0,EF=6; C: ES=6,EF=9; D: ES=4,EF=6
    # Durasi proyek = 9
    # Backward: C: LF=9,LS=6; D: LF=9,LS=7; B: LF=6,LS=0; A: LF=min(LS_C,LS_D)=min(6,7)=6, LS=2
    # Slack: A=2, B=0, C=0, D=3
    # Jalur kritis: B → C
    {"id": "A", "name": "A", "predecessors": [], "duration": 4},
    {"id": "B", "name": "B", "predecessors": [], "duration": 6},
    {"id": "C", "name": "C", "predecessors": ["A", "B"], "duration": 3},
    {"id": "D", "name": "D", "predecessors": ["A"], "duration": 2},
]


class TestMultiAwalAkhir:
    """Tes graf dengan beberapa aktivitas awal dan akhir."""

    def setup_method(self):
        self.result = hitung_cpm(DATA_MULTI_AWAL_AKHIR)
        self.hasil = self.result["hasil"]

    def test_durasi_proyek(self):
        assert self.result["durasi_proyek"] == 9.0

    def test_A_nilai(self):
        """A: ES=0, EF=4, LS=2, LF=6, slack=2."""
        h = self.hasil["A"]
        assert h["ES"] == 0.0
        assert h["EF"] == 4.0
        assert h["LS"] == 2.0
        assert h["LF"] == 6.0
        assert h["slack"] == 2.0
        assert h["kritis"] is False

    def test_B_nilai(self):
        """B: ES=0, EF=6, LS=0, LF=6, slack=0."""
        h = self.hasil["B"]
        assert h["ES"] == 0.0
        assert h["EF"] == 6.0
        assert abs(h["slack"]) < EPSILON
        assert h["kritis"] is True

    def test_C_nilai(self):
        """C: ES=6, EF=9, LS=6, LF=9, slack=0."""
        h = self.hasil["C"]
        assert h["ES"] == 6.0
        assert h["EF"] == 9.0
        assert abs(h["slack"]) < EPSILON
        assert h["kritis"] is True

    def test_D_nilai(self):
        """D: ES=4, EF=6, LS=7, LF=9, slack=3."""
        h = self.hasil["D"]
        assert h["ES"] == 4.0
        assert h["EF"] == 6.0
        assert h["slack"] == 3.0
        assert h["kritis"] is False

    def test_jalur_kritis(self):
        """Jalur kritis: B → C."""
        assert len(self.result["jalur_kritis"]) == 1
        assert self.result["jalur_kritis"][0] == ["B", "C"]


# ============================================================
# Data uji: satu aktivitas
# ============================================================

class TestSatuAktivitas:
    """Tes dengan satu aktivitas saja."""

    def test_satu_aktivitas(self):
        activities = [
            {"id": "X", "name": "Satu-satunya", "predecessors": [], "duration": 7}
        ]
        result = hitung_cpm(activities)
        assert result["durasi_proyek"] == 7.0
        assert result["hasil"]["X"]["ES"] == 0.0
        assert result["hasil"]["X"]["EF"] == 7.0
        assert result["hasil"]["X"]["LS"] == 0.0
        assert result["hasil"]["X"]["LF"] == 7.0
        assert abs(result["hasil"]["X"]["slack"]) < EPSILON
        assert result["jalur_kritis"] == [["X"]]


# ============================================================
# Tes durasi override (untuk PERT dan simulasi)
# ============================================================

class TestDurasiOverride:
    """Tes penggunaan durasi_override untuk mengganti durasi default."""

    def test_override_mengubah_hasil(self):
        """Mengganti durasi B dari 4 ke 2 memindahkan jalur kritis ke A→C→D."""
        # Data soal: A(3), B(4→2), C(3), D(5, [B,C])
        # Jalur A→B→D = 3+2+5 = 10
        # Jalur A→C→D = 3+3+5 = 11
        # Durasi proyek menjadi 11, jalur kritis beralih ke A→C→D
        override = {"B": 2.0}
        result = hitung_cpm(DATA_SOAL, durasi_override=override)
        assert result["durasi_proyek"] == 11.0
        assert result["jalur_kritis"] == [["A", "C", "D"]]
        assert result["hasil"]["B"]["kritis"] is False
        assert result["hasil"]["C"]["kritis"] is True

    def test_override_desimal(self):
        """Override dengan nilai desimal (untuk PERT TE)."""
        override = {"A": 3.17, "B": 4.17, "C": 3.17, "D": 5.17}
        result = hitung_cpm(DATA_SOAL, durasi_override=override)
        # A→B→D = 3.17 + 4.17 + 5.17 = 12.51
        expected = 3.17 + 4.17 + 5.17
        assert abs(result["durasi_proyek"] - expected) < EPSILON


# ============================================================
# Tes error handling
# ============================================================

class TestErrorHandling:
    """Tes penanganan error."""

    def test_daftar_kosong_raise(self):
        """Daftar aktivitas kosong harus raise ValueError."""
        with pytest.raises(ValueError, match="Tidak ada aktivitas"):
            hitung_cpm([])

    def test_siklus_raise(self):
        """Graf dengan siklus harus raise ValueError (dari urutan_topologis)."""
        activities = [
            {"id": "A", "name": "A", "predecessors": ["B"], "duration": 3},
            {"id": "B", "name": "B", "predecessors": ["A"], "duration": 4},
        ]
        with pytest.raises(ValueError, match="siklus"):
            hitung_cpm(activities)


# ============================================================
# Tes format output
# ============================================================

class TestFormatHasil:
    """Tes fungsi format output."""

    def test_format_hasil_cpm(self):
        """format_hasil_cpm harus menghasilkan list dict dengan kolom lengkap."""
        result = hitung_cpm(DATA_SOAL)
        tabel = format_hasil_cpm(DATA_SOAL, result)
        assert len(tabel) == 4
        # Cek kolom yang harus ada
        for row in tabel:
            assert "id" in row
            assert "name" in row
            assert "duration" in row
            assert "ES" in row
            assert "EF" in row
            assert "LS" in row
            assert "LF" in row
            assert "slack" in row
            assert "kritis" in row

    def test_format_hasil_urutan(self):
        """Tabel harus dalam urutan topologis."""
        result = hitung_cpm(DATA_SOAL)
        tabel = format_hasil_cpm(DATA_SOAL, result)
        ids = [row["id"] for row in tabel]
        assert ids.index("A") < ids.index("B")
        assert ids.index("B") < ids.index("D")

    def test_format_jalur_kritis(self):
        """format_jalur_kritis harus menghasilkan daftar dengan jalur dan durasi."""
        result = hitung_cpm(DATA_SOAL)
        formatted = format_jalur_kritis(result["jalur_kritis"], result["durasi_proyek"])
        assert len(formatted) == 1
        assert formatted[0]["jalur"] == "A → B → D"
        assert formatted[0]["durasi"] == 12.0


# ============================================================
# Tes graf kompleks: diamond + merge
# ============================================================

DATA_DIAMOND = [
    # S → A(3), B(5)
    # A → C(2)
    # B → C(2)
    # C → E(4)
    # Jalur: S→A→C→E = 2+3+2+4 = 11; S→B→C→E = 2+5+2+4 = 13
    # Durasi proyek = 13, jalur kritis: S→B→C→E
    {"id": "S", "name": "Start", "predecessors": [], "duration": 2},
    {"id": "A", "name": "A", "predecessors": ["S"], "duration": 3},
    {"id": "B", "name": "B", "predecessors": ["S"], "duration": 5},
    {"id": "C", "name": "C", "predecessors": ["A", "B"], "duration": 2},
    {"id": "E", "name": "End", "predecessors": ["C"], "duration": 4},
]


class TestDiamond:
    """Tes graf diamond (merge node)."""

    def setup_method(self):
        self.result = hitung_cpm(DATA_DIAMOND)
        self.hasil = self.result["hasil"]

    def test_durasi_proyek(self):
        assert self.result["durasi_proyek"] == 13.0

    def test_jalur_kritis(self):
        assert self.result["jalur_kritis"] == [["S", "B", "C", "E"]]

    def test_C_ES(self):
        """C menunggu B (EF=7) dan A (EF=5), jadi ES=7."""
        assert self.hasil["C"]["ES"] == 7.0

    def test_A_slack(self):
        """A: ES=2, EF=5, LS=4, LF=7, slack=2."""
        assert self.hasil["A"]["slack"] == 2.0
        assert self.hasil["A"]["kritis"] is False

    def test_B_kritis(self):
        assert self.hasil["B"]["kritis"] is True


# ============================================================
# Tes verifikasi jalur kritis
# ============================================================

class TestVerifikasiJalurKritis:
    """Tes bahwa durasi setiap jalur kritis = durasi proyek."""

    def _verify(self, activities):
        result = hitung_cpm(activities)
        for jalur in result["jalur_kritis"]:
            durasi_jalur = sum(
                next(a["duration"] for a in activities if a["id"] == aid)
                for aid in jalur
            )
            assert abs(durasi_jalur - result["durasi_proyek"]) < EPSILON

    def test_verifikasi_data_soal(self):
        self._verify(DATA_SOAL)

    def test_verifikasi_dua_jalur(self):
        self._verify(DATA_DUA_JALUR_KRITIS)

    def test_verifikasi_multi_awal(self):
        self._verify(DATA_MULTI_AWAL_AKHIR)

    def test_verifikasi_diamond(self):
        self._verify(DATA_DIAMOND)
