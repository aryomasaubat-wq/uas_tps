"""
tests/test_models.py — Tes validasi proyek, aktivitas, dan deteksi siklus.
"""

import pytest
from core.models import (
    validasi_proyek,
    validasi_aktivitas,
    buat_proyek_baru,
    buat_aktivitas,
    bangun_graf,
    deteksi_siklus,
    cek_siklus_setelah_perubahan,
    urutan_topologis,
    cari_aktivitas_awal,
    cari_aktivitas_akhir,
    hapus_referensi_predecessor,
    peringatan_jumlah_aktivitas,
    sanitasi_id_file,
)


# ============================================================
# Tes Validasi Proyek
# ============================================================

class TestValidasiProyek:
    """Tes untuk validasi data proyek."""

    def test_proyek_valid(self):
        """Data proyek yang lengkap dan benar harus lolos validasi."""
        data = {
            "id": "PRJ-001",
            "name": "Proyek Test",
            "description": "Deskripsi",
            "start_date": "2026-11-16",
            "target": 30,
            "time_unit": "hari",
        }
        errors = validasi_proyek(data)
        assert errors == []

    def test_id_kosong_ditolak(self):
        """ID proyek kosong harus ditolak."""
        data = {"id": "", "name": "Test", "target": 30, "time_unit": "hari"}
        errors = validasi_proyek(data)
        assert any("ID proyek wajib diisi" in e for e in errors)

    def test_nama_kosong_ditolak(self):
        """Nama proyek kosong harus ditolak."""
        data = {"id": "P1", "name": "", "target": 30, "time_unit": "hari"}
        errors = validasi_proyek(data)
        assert any("Nama proyek wajib diisi" in e for e in errors)

    def test_id_duplikat_ditolak(self):
        """ID proyek yang sudah ada harus ditolak."""
        data = {"id": "PRJ-001", "name": "Test", "target": 30, "time_unit": "hari"}
        errors = validasi_proyek(data, id_proyek_lain=["PRJ-001"])
        assert any("sudah digunakan" in e for e in errors)

    def test_target_negatif_ditolak(self):
        """Target penyelesaian negatif harus ditolak."""
        data = {"id": "P1", "name": "Test", "target": -5, "time_unit": "hari"}
        errors = validasi_proyek(data)
        assert any("angka positif" in e for e in errors)

    def test_target_nol_ditolak(self):
        """Target penyelesaian nol harus ditolak."""
        data = {"id": "P1", "name": "Test", "target": 0, "time_unit": "hari"}
        errors = validasi_proyek(data)
        assert any("angka positif" in e for e in errors)

    def test_target_bukan_angka_ditolak(self):
        """Target penyelesaian bukan angka harus ditolak."""
        data = {"id": "P1", "name": "Test", "target": "abc", "time_unit": "hari"}
        errors = validasi_proyek(data)
        assert any("bukan angka" in e for e in errors)

    def test_target_kosong_ditolak(self):
        """Target penyelesaian kosong harus ditolak."""
        data = {"id": "P1", "name": "Test", "target": "", "time_unit": "hari"}
        errors = validasi_proyek(data)
        assert any("Target penyelesaian wajib diisi" in e for e in errors)

    def test_satuan_waktu_tidak_valid(self):
        """Satuan waktu selain 'hari' atau 'minggu' harus ditolak."""
        data = {"id": "P1", "name": "Test", "target": 30, "time_unit": "jam"}
        errors = validasi_proyek(data)
        assert any("tidak valid" in e for e in errors)

    def test_satuan_minggu_valid(self):
        """Satuan waktu 'minggu' harus diterima."""
        data = {"id": "P1", "name": "Test", "target": 4, "time_unit": "minggu"}
        errors = validasi_proyek(data)
        assert errors == []

    def test_banyak_error_sekaligus(self):
        """Beberapa field salah sekaligus menghasilkan beberapa error."""
        data = {"id": "", "name": "", "target": -1, "time_unit": "detik"}
        errors = validasi_proyek(data)
        assert len(errors) >= 3


class TestBuatProyekBaru:
    """Tes pembuatan struktur proyek baru."""

    def test_struktur_lengkap(self):
        """Proyek baru harus memiliki semua kunci yang diperlukan."""
        data = {
            "id": "PRJ-001", "name": "Test", "description": "Desc",
            "start_date": "2026-11-16", "target": 30, "time_unit": "hari"
        }
        proyek = buat_proyek_baru(data)
        assert "project" in proyek
        assert "activities" in proyek
        assert "scenarios" in proyek
        assert "report_notes" in proyek
        assert proyek["project"]["id"] == "PRJ-001"
        assert proyek["project"]["target"] == 30.0
        assert proyek["activities"] == []


class TestSanitasiId:
    """Tes sanitasi ID proyek untuk nama file."""

    def test_id_normal(self):
        assert sanitasi_id_file("PRJ-001") == "PRJ-001"

    def test_id_dengan_spasi(self):
        assert sanitasi_id_file("Proyek Satu") == "Proyek_Satu"

    def test_id_karakter_khusus(self):
        result = sanitasi_id_file("test/proyek\\1")
        assert "/" not in result
        assert "\\" not in result


# ============================================================
# Tes Validasi Aktivitas
# ============================================================

class TestValidasiAktivitas:
    """Tes untuk validasi data aktivitas."""

    def test_aktivitas_valid(self):
        """Aktivitas dengan data lengkap dan benar harus lolos."""
        data = {
            "id": "A", "name": "Aktivitas A",
            "predecessors": [], "duration": 3,
            "a": 2, "m": 3, "b": 5,
        }
        errors = validasi_aktivitas(data, [])
        assert errors == []

    def test_aktivitas_dengan_predecessor_valid(self):
        """Aktivitas dengan predecessor yang ada harus lolos."""
        data = {
            "id": "B", "name": "Aktivitas B",
            "predecessors": ["A"], "duration": 4,
            "a": 3, "m": 4, "b": 6,
        }
        errors = validasi_aktivitas(data, ["A"])
        assert errors == []

    def test_id_kosong_ditolak(self):
        """ID aktivitas kosong harus ditolak."""
        data = {"id": "", "name": "Test", "predecessors": [],
                "duration": 3, "a": 2, "m": 3, "b": 5}
        errors = validasi_aktivitas(data, [])
        assert any("ID aktivitas wajib diisi" in e for e in errors)

    def test_id_duplikat_ditolak(self):
        """ID aktivitas duplikat harus ditolak."""
        data = {"id": "A", "name": "Test", "predecessors": [],
                "duration": 3, "a": 2, "m": 3, "b": 5}
        errors = validasi_aktivitas(data, ["A"])
        assert any("sudah digunakan" in e for e in errors)

    def test_id_duplikat_saat_edit_boleh(self):
        """Saat edit, ID yang sama dengan diri sendiri boleh."""
        data = {"id": "A", "name": "Test Baru", "predecessors": [],
                "duration": 5, "a": 3, "m": 5, "b": 7}
        errors = validasi_aktivitas(data, ["A", "B"], edit_id="A")
        # Seharusnya tidak ada error duplikat
        assert not any("sudah digunakan" in e for e in errors)

    def test_nama_kosong_ditolak(self):
        """Nama aktivitas kosong harus ditolak."""
        data = {"id": "A", "name": "", "predecessors": [],
                "duration": 3, "a": 2, "m": 3, "b": 5}
        errors = validasi_aktivitas(data, [])
        assert any("Nama aktivitas wajib diisi" in e for e in errors)

    def test_durasi_negatif_ditolak(self):
        """Durasi CPM negatif harus ditolak."""
        data = {"id": "A", "name": "Test", "predecessors": [],
                "duration": -3, "a": 2, "m": 3, "b": 5}
        errors = validasi_aktivitas(data, [])
        assert any("bilangan bulat positif" in e for e in errors)

    def test_durasi_nol_ditolak(self):
        """Durasi CPM nol harus ditolak."""
        data = {"id": "A", "name": "Test", "predecessors": [],
                "duration": 0, "a": 2, "m": 3, "b": 5}
        errors = validasi_aktivitas(data, [])
        assert any("bilangan bulat positif" in e for e in errors)

    def test_durasi_desimal_ditolak(self):
        """Durasi CPM desimal harus ditolak (harus bilangan bulat)."""
        data = {"id": "A", "name": "Test", "predecessors": [],
                "duration": "3.5", "a": 2, "m": 3, "b": 5}
        errors = validasi_aktivitas(data, [])
        assert any("bilangan bulat" in e for e in errors)

    def test_durasi_bukan_angka_ditolak(self):
        """Durasi CPM bukan angka harus ditolak."""
        data = {"id": "A", "name": "Test", "predecessors": [],
                "duration": "abc", "a": 2, "m": 3, "b": 5}
        errors = validasi_aktivitas(data, [])
        assert any("bilangan bulat" in e for e in errors)

    def test_a_negatif_ditolak(self):
        """Nilai a negatif harus ditolak."""
        data = {"id": "A", "name": "Test", "predecessors": [],
                "duration": 3, "a": -1, "m": 3, "b": 5}
        errors = validasi_aktivitas(data, [])
        assert any("tidak boleh negatif" in e for e in errors)

    def test_a_lebih_besar_dari_m_ditolak(self):
        """a > m harus ditolak."""
        data = {"id": "A", "name": "Test", "predecessors": [],
                "duration": 3, "a": 5, "m": 3, "b": 7}
        errors = validasi_aktivitas(data, [])
        assert any("a (5.0) tidak boleh lebih besar dari m (3.0)" in e for e in errors)

    def test_m_lebih_besar_dari_b_ditolak(self):
        """m > b harus ditolak."""
        data = {"id": "A", "name": "Test", "predecessors": [],
                "duration": 3, "a": 2, "m": 8, "b": 5}
        errors = validasi_aktivitas(data, [])
        assert any("m (8.0) tidak boleh lebih besar dari b (5.0)" in e for e in errors)

    def test_predecessor_tidak_ada_ditolak(self):
        """Predecessor yang tidak ada harus ditolak."""
        data = {"id": "B", "name": "Test", "predecessors": ["X"],
                "duration": 3, "a": 2, "m": 3, "b": 5}
        errors = validasi_aktivitas(data, ["A"])
        assert any("tidak ditemukan" in e for e in errors)

    def test_self_reference_ditolak(self):
        """Aktivitas merujuk dirinya sendiri sebagai predecessor harus ditolak."""
        data = {"id": "A", "name": "Test", "predecessors": ["A"],
                "duration": 3, "a": 2, "m": 3, "b": 5}
        errors = validasi_aktivitas(data, ["A"])
        assert any("dirinya sendiri" in e for e in errors)

    def test_predecessor_string_comma_separated(self):
        """Predecessor sebagai string koma-separated harus diparse."""
        data = {"id": "C", "name": "Test", "predecessors": "A, B",
                "duration": 3, "a": 2, "m": 3, "b": 5}
        errors = validasi_aktivitas(data, ["A", "B"])
        assert errors == []

    def test_a_m_b_desimal_valid(self):
        """Nilai a, m, b desimal harus diterima."""
        data = {"id": "A", "name": "Test", "predecessors": [],
                "duration": 3, "a": 1.5, "m": 3.2, "b": 5.8}
        errors = validasi_aktivitas(data, [])
        assert errors == []


class TestBuatAktivitas:
    """Tes pembuatan dict aktivitas."""

    def test_format_benar(self):
        data = {"id": "A", "name": "Test", "predecessors": [],
                "duration": 3, "a": 2, "m": 3, "b": 5}
        act = buat_aktivitas(data)
        assert act["id"] == "A"
        assert act["duration"] == 3
        assert isinstance(act["duration"], int)
        assert isinstance(act["a"], (int, float))

    def test_predecessors_dari_string(self):
        data = {"id": "C", "name": "Test", "predecessors": "A, B",
                "duration": 3, "a": 2, "m": 3, "b": 5}
        act = buat_aktivitas(data)
        assert act["predecessors"] == ["A", "B"]


# ============================================================
# Tes Deteksi Siklus
# ============================================================

class TestDeteksiSiklus:
    """Tes deteksi siklus pada graf aktivitas."""

    def test_tanpa_siklus(self):
        """Graf tanpa siklus harus mengembalikan None."""
        activities = [
            {"id": "A", "predecessors": []},
            {"id": "B", "predecessors": ["A"]},
            {"id": "C", "predecessors": ["A"]},
            {"id": "D", "predecessors": ["B"]},
        ]
        assert deteksi_siklus(activities) is None

    def test_siklus_pendek_a_b_a(self):
        """Siklus A→B→A harus terdeteksi."""
        activities = [
            {"id": "A", "predecessors": ["B"]},
            {"id": "B", "predecessors": ["A"]},
        ]
        result = deteksi_siklus(activities)
        assert result is not None
        assert "Siklus terdeteksi" in result

    def test_siklus_panjang(self):
        """Siklus A→B→C→A harus terdeteksi."""
        activities = [
            {"id": "A", "predecessors": ["C"]},
            {"id": "B", "predecessors": ["A"]},
            {"id": "C", "predecessors": ["B"]},
        ]
        result = deteksi_siklus(activities)
        assert result is not None
        assert "Siklus terdeteksi" in result
        # Pesan harus mengandung tanda panah dan node
        assert "→" in result

    def test_graf_linear_tanpa_siklus(self):
        """Graf linear A→B→C→D harus aman."""
        activities = [
            {"id": "A", "predecessors": []},
            {"id": "B", "predecessors": ["A"]},
            {"id": "C", "predecessors": ["B"]},
            {"id": "D", "predecessors": ["C"]},
        ]
        assert deteksi_siklus(activities) is None

    def test_satu_aktivitas_tanpa_siklus(self):
        """Satu aktivitas tanpa predecessor harus aman."""
        activities = [{"id": "A", "predecessors": []}]
        assert deteksi_siklus(activities) is None

    def test_daftar_kosong_tanpa_siklus(self):
        """Daftar aktivitas kosong harus aman."""
        assert deteksi_siklus([]) is None


class TestCekSiklusSetelahPerubahan:
    """Tes cek siklus sebelum menambah/mengubah aktivitas."""

    def test_tambah_aman(self):
        """Menambah aktivitas tanpa membentuk siklus harus aman."""
        existing = [
            {"id": "A", "predecessors": []},
            {"id": "B", "predecessors": ["A"]},
        ]
        baru = {"id": "C", "predecessors": ["B"]}
        assert cek_siklus_setelah_perubahan(existing, baru) is None

    def test_tambah_membentuk_siklus(self):
        """Menambah aktivitas yang membentuk siklus harus terdeteksi."""
        existing = [
            {"id": "A", "predecessors": ["C"]},  # A bergantung C (belum ada)
            {"id": "B", "predecessors": ["A"]},
        ]
        # Menambah C yang bergantung B → A→C dan C→B→A = siklus
        baru = {"id": "C", "predecessors": ["B"]}
        result = cek_siklus_setelah_perubahan(existing, baru)
        assert result is not None

    def test_edit_aman(self):
        """Mengubah predecessor tanpa membentuk siklus harus aman."""
        existing = [
            {"id": "A", "predecessors": []},
            {"id": "B", "predecessors": ["A"]},
            {"id": "C", "predecessors": ["A"]},
        ]
        # Ubah C agar bergantung B (bukan A)
        baru = {"id": "C", "predecessors": ["B"]}
        assert cek_siklus_setelah_perubahan(existing, baru, edit_id="C") is None


# ============================================================
# Tes Urutan Topologis dan Helper
# ============================================================

class TestUrutanTopologis:
    """Tes urutan topologis."""

    def test_urutan_data_soal(self):
        """Data soal: A→B→D, A→C. Urutan harus valid."""
        activities = [
            {"id": "A", "predecessors": []},
            {"id": "B", "predecessors": ["A"]},
            {"id": "C", "predecessors": ["A"]},
            {"id": "D", "predecessors": ["B"]},
        ]
        order = urutan_topologis(activities)
        assert order.index("A") < order.index("B")
        assert order.index("A") < order.index("C")
        assert order.index("B") < order.index("D")

    def test_siklus_raise_error(self):
        """Graf dengan siklus harus raise ValueError."""
        activities = [
            {"id": "A", "predecessors": ["B"]},
            {"id": "B", "predecessors": ["A"]},
        ]
        with pytest.raises(ValueError, match="siklus"):
            urutan_topologis(activities)


class TestAktivitasAwalAkhir:
    """Tes pencarian aktivitas awal dan akhir."""

    def test_aktivitas_awal(self):
        activities = [
            {"id": "A", "predecessors": []},
            {"id": "B", "predecessors": ["A"]},
            {"id": "C", "predecessors": ["A"]},
            {"id": "D", "predecessors": ["B"]},
        ]
        awal = cari_aktivitas_awal(activities)
        assert awal == ["A"]

    def test_aktivitas_akhir(self):
        activities = [
            {"id": "A", "predecessors": []},
            {"id": "B", "predecessors": ["A"]},
            {"id": "C", "predecessors": ["A"]},
            {"id": "D", "predecessors": ["B"]},
        ]
        akhir = cari_aktivitas_akhir(activities)
        assert set(akhir) == {"C", "D"}

    def test_multi_awal(self):
        """Mendukung lebih dari satu aktivitas awal."""
        activities = [
            {"id": "A", "predecessors": []},
            {"id": "B", "predecessors": []},
            {"id": "C", "predecessors": ["A", "B"]},
        ]
        awal = cari_aktivitas_awal(activities)
        assert set(awal) == {"A", "B"}

    def test_multi_akhir(self):
        """Mendukung lebih dari satu aktivitas akhir."""
        activities = [
            {"id": "A", "predecessors": []},
            {"id": "B", "predecessors": ["A"]},
            {"id": "C", "predecessors": ["A"]},
        ]
        akhir = cari_aktivitas_akhir(activities)
        assert set(akhir) == {"B", "C"}


class TestHapusReferensiPredecessor:
    """Tes penghapusan referensi predecessor."""

    def test_hapus_referensi(self):
        activities = [
            {"id": "A", "predecessors": []},
            {"id": "B", "predecessors": ["A"]},
            {"id": "C", "predecessors": ["A"]},
        ]
        terpengaruh = hapus_referensi_predecessor(activities, "A")
        assert set(terpengaruh) == {"B", "C"}
        assert activities[1]["predecessors"] == []
        assert activities[2]["predecessors"] == []

    def test_hapus_tanpa_referensi(self):
        activities = [
            {"id": "A", "predecessors": []},
            {"id": "B", "predecessors": []},
        ]
        terpengaruh = hapus_referensi_predecessor(activities, "A")
        assert terpengaruh == []


class TestPeringatanJumlahAktivitas:
    """Tes peringatan jumlah aktivitas."""

    def test_dalam_rentang(self):
        assert peringatan_jumlah_aktivitas(15) is None

    def test_kurang_dari_minimum(self):
        result = peringatan_jumlah_aktivitas(5)
        assert result is not None
        assert "kurang dari" in result

    def test_lebih_dari_maksimum(self):
        result = peringatan_jumlah_aktivitas(25)
        assert result is not None
        assert "melebihi" in result

    def test_batas_bawah(self):
        assert peringatan_jumlah_aktivitas(10) is None

    def test_batas_atas(self):
        assert peringatan_jumlah_aktivitas(20) is None
