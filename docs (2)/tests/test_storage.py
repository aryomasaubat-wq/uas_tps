"""
tests/test_storage.py — Tes penyimpanan JSON atomik.
"""

import os
import json
import tempfile
import pytest
from core.storage import (
    simpan_proyek,
    muat_proyek,
    hapus_proyek,
    daftar_proyek,
    proyek_ada,
)
from core.models import buat_proyek_baru


@pytest.fixture
def tmp_data_dir(tmp_path):
    """Folder sementara untuk tes penyimpanan."""
    return str(tmp_path)


@pytest.fixture
def sample_project():
    """Data proyek contoh."""
    return buat_proyek_baru({
        "id": "PRJ-TEST",
        "name": "Proyek Uji",
        "description": "Deskripsi uji coba",
        "start_date": "2026-11-16",
        "target": 30,
        "time_unit": "hari",
    })


class TestSimpanDanMuatProyek:
    """Tes simpan dan muat proyek."""

    def test_simpan_dan_muat(self, tmp_data_dir, sample_project):
        """Data yang disimpan harus bisa dimuat kembali identik."""
        simpan_proyek(sample_project, data_dir=tmp_data_dir)
        loaded = muat_proyek("PRJ-TEST", data_dir=tmp_data_dir)
        assert loaded["project"]["id"] == "PRJ-TEST"
        assert loaded["project"]["name"] == "Proyek Uji"
        assert loaded["project"]["target"] == 30.0
        assert loaded["activities"] == []

    def test_simpan_overwrite(self, tmp_data_dir, sample_project):
        """Simpan ulang harus menimpa file lama."""
        simpan_proyek(sample_project, data_dir=tmp_data_dir)
        sample_project["project"]["name"] = "Proyek Diubah"
        simpan_proyek(sample_project, data_dir=tmp_data_dir)
        loaded = muat_proyek("PRJ-TEST", data_dir=tmp_data_dir)
        assert loaded["project"]["name"] == "Proyek Diubah"

    def test_simpan_dengan_aktivitas(self, tmp_data_dir, sample_project):
        """Proyek dengan aktivitas harus tersimpan lengkap."""
        sample_project["activities"] = [
            {"id": "A", "name": "Akt A", "predecessors": [],
             "duration": 3, "a": 2.0, "m": 3.0, "b": 5.0},
            {"id": "B", "name": "Akt B", "predecessors": ["A"],
             "duration": 4, "a": 3.0, "m": 4.0, "b": 6.0},
        ]
        simpan_proyek(sample_project, data_dir=tmp_data_dir)
        loaded = muat_proyek("PRJ-TEST", data_dir=tmp_data_dir)
        assert len(loaded["activities"]) == 2
        assert loaded["activities"][0]["id"] == "A"
        assert loaded["activities"][1]["predecessors"] == ["A"]

    def test_simpan_tanpa_id_raise(self, tmp_data_dir):
        """Simpan data tanpa project.id harus raise ValueError."""
        data = {"project": {"id": ""}}
        with pytest.raises(ValueError, match="ID"):
            simpan_proyek(data, data_dir=tmp_data_dir)

    def test_muat_file_tidak_ada_raise(self, tmp_data_dir):
        """Muat proyek yang tidak ada harus raise FileNotFoundError."""
        with pytest.raises(FileNotFoundError, match="tidak ditemukan"):
            muat_proyek("TIDAK-ADA", data_dir=tmp_data_dir)

    def test_muat_json_rusak_raise(self, tmp_data_dir):
        """Muat file JSON rusak harus raise ValueError."""
        # Buat file JSON rusak
        filepath = os.path.join(tmp_data_dir, "RUSAK.json")
        with open(filepath, 'w') as f:
            f.write("{invalid json")
        with pytest.raises(ValueError, match="rusak"):
            muat_proyek("RUSAK", data_dir=tmp_data_dir)

    def test_file_json_valid(self, tmp_data_dir, sample_project):
        """File yang disimpan harus berisi JSON valid."""
        path = simpan_proyek(sample_project, data_dir=tmp_data_dir)
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        assert isinstance(data, dict)
        assert "project" in data


class TestHapusProyek:
    """Tes penghapusan proyek."""

    def test_hapus_berhasil(self, tmp_data_dir, sample_project):
        """Hapus proyek yang ada harus mengembalikan True."""
        simpan_proyek(sample_project, data_dir=tmp_data_dir)
        assert hapus_proyek("PRJ-TEST", data_dir=tmp_data_dir) is True
        assert not proyek_ada("PRJ-TEST", data_dir=tmp_data_dir)

    def test_hapus_tidak_ada(self, tmp_data_dir):
        """Hapus proyek yang tidak ada harus mengembalikan False."""
        assert hapus_proyek("TIDAK-ADA", data_dir=tmp_data_dir) is False


class TestDaftarProyek:
    """Tes daftar proyek."""

    def test_daftar_kosong(self, tmp_data_dir):
        """Folder kosong harus mengembalikan list kosong."""
        assert daftar_proyek(data_dir=tmp_data_dir) == []

    def test_daftar_dengan_proyek(self, tmp_data_dir):
        """Daftar harus berisi info proyek yang tersimpan."""
        for i in range(3):
            data = buat_proyek_baru({
                "id": f"PRJ-{i:03d}",
                "name": f"Proyek {i}",
                "description": "",
                "start_date": "",
                "target": 10 + i,
                "time_unit": "hari",
            })
            simpan_proyek(data, data_dir=tmp_data_dir)

        result = daftar_proyek(data_dir=tmp_data_dir)
        assert len(result) == 3
        ids = {p["id"] for p in result}
        assert ids == {"PRJ-000", "PRJ-001", "PRJ-002"}

    def test_daftar_skip_file_rusak(self, tmp_data_dir, sample_project):
        """File JSON rusak harus dilewati tanpa error."""
        simpan_proyek(sample_project, data_dir=tmp_data_dir)
        # Tambah file rusak
        with open(os.path.join(tmp_data_dir, "rusak.json"), 'w') as f:
            f.write("bukan json")
        result = daftar_proyek(data_dir=tmp_data_dir)
        assert len(result) == 1  # Hanya proyek valid


class TestProyekAda:
    """Tes pengecekan keberadaan proyek."""

    def test_ada(self, tmp_data_dir, sample_project):
        simpan_proyek(sample_project, data_dir=tmp_data_dir)
        assert proyek_ada("PRJ-TEST", data_dir=tmp_data_dir) is True

    def test_tidak_ada(self, tmp_data_dir):
        assert proyek_ada("TIDAK-ADA", data_dir=tmp_data_dir) is False


class TestAtomikSimpan:
    """Tes bahwa penyimpanan bersifat atomik."""

    def test_tidak_ada_file_tmp_tersisa(self, tmp_data_dir, sample_project):
        """Setelah simpan berhasil, tidak boleh ada file .tmp tersisa."""
        simpan_proyek(sample_project, data_dir=tmp_data_dir)
        files = os.listdir(tmp_data_dir)
        tmp_files = [f for f in files if f.endswith(".tmp")]
        assert tmp_files == []

    def test_simpan_ulang_atomik(self, tmp_data_dir, sample_project):
        """Simpan ulang harus menggantikan file lama secara atomik."""
        simpan_proyek(sample_project, data_dir=tmp_data_dir)
        sample_project["project"]["name"] = "Versi 2"
        simpan_proyek(sample_project, data_dir=tmp_data_dir)

        loaded = muat_proyek("PRJ-TEST", data_dir=tmp_data_dir)
        assert loaded["project"]["name"] == "Versi 2"

        # Pastikan hanya ada 1 file JSON
        json_files = [f for f in os.listdir(tmp_data_dir) if f.endswith(".json")]
        assert len(json_files) == 1
