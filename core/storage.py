"""
core/storage.py — Baca/tulis JSON atomik, satu file per proyek.

Penyimpanan atomik: tulis ke file sementara, lalu rename.
Ini mencegah korupsi data jika aplikasi berhenti saat menyimpan.
"""

import os
import json
import tempfile
from typing import Dict, Any, List, Optional

from core.models import sanitasi_id_file


# Folder penyimpanan default
_BASE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         'data', 'projects')


def _get_data_dir() -> str:
    """Ambil dan pastikan folder data/projects/ tersedia."""
    os.makedirs(_BASE_DIR, exist_ok=True)
    return _BASE_DIR


def _path_proyek(project_id: str, data_dir: Optional[str] = None) -> str:
    """Dapatkan path file JSON untuk proyek tertentu."""
    folder = data_dir or _get_data_dir()
    filename = sanitasi_id_file(project_id) + ".json"
    return os.path.join(folder, filename)


def simpan_proyek(data: Dict[str, Any], data_dir: Optional[str] = None) -> str:
    """
    Simpan data proyek ke file JSON secara atomik.
    Langkah: tulis ke file sementara → rename ke file tujuan.

    Parameter:
        data: dict lengkap proyek (project, activities, scenarios, dll.)
        data_dir: folder tujuan (opsional, default data/projects/)

    Return:
        Path file yang disimpan.

    Raise:
        ValueError jika data tidak memiliki project.id
        IOError jika gagal menyimpan
    """
    project_id = data.get("project", {}).get("id", "")
    if not project_id:
        raise ValueError("Data proyek tidak memiliki ID (project.id kosong).")

    folder = data_dir or _get_data_dir()
    os.makedirs(folder, exist_ok=True)
    filepath = _path_proyek(project_id, folder)

    # Tulis ke file sementara di folder yang sama (agar rename atomik)
    try:
        fd, tmp_path = tempfile.mkstemp(
            suffix=".tmp",
            prefix="proj_",
            dir=folder
        )
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        # Pada Windows, file tujuan harus dihapus dulu sebelum rename
        if os.path.exists(filepath):
            os.replace(tmp_path, filepath)
        else:
            os.rename(tmp_path, filepath)

        return filepath

    except Exception as e:
        # Bersihkan file sementara jika masih ada
        if 'tmp_path' in locals() and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        raise IOError(f"Gagal menyimpan proyek '{project_id}': {e}")


def muat_proyek(project_id: str, data_dir: Optional[str] = None) -> Dict[str, Any]:
    """
    Muat data proyek dari file JSON.

    Parameter:
        project_id: ID proyek
        data_dir: folder sumber (opsional)

    Return:
        dict data proyek

    Raise:
        FileNotFoundError jika file tidak ditemukan
        ValueError jika JSON rusak atau tidak valid
    """
    filepath = _path_proyek(project_id, data_dir)

    if not os.path.exists(filepath):
        raise FileNotFoundError(
            f"File proyek '{project_id}' tidak ditemukan di {filepath}."
        )

    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"File proyek '{project_id}' rusak atau tidak valid: {e}"
        )

    return data


def hapus_proyek(project_id: str, data_dir: Optional[str] = None) -> bool:
    """
    Hapus file JSON proyek.

    Return:
        True jika berhasil dihapus, False jika file tidak ada.
    """
    filepath = _path_proyek(project_id, data_dir)
    if os.path.exists(filepath):
        os.remove(filepath)
        return True
    return False


def daftar_proyek(data_dir: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Daftar semua proyek yang tersimpan.
    Membaca setiap file JSON dan mengambil info ringkas.

    Return:
        List of dict berisi id, name, description, jumlah aktivitas.
    """
    folder = data_dir or _get_data_dir()
    if not os.path.isdir(folder):
        return []

    projects = []
    for filename in sorted(os.listdir(folder)):
        if not filename.endswith(".json"):
            continue
        filepath = os.path.join(folder, filename)
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            project_info = data.get("project", {})
            projects.append({
                "id": project_info.get("id", ""),
                "name": project_info.get("name", ""),
                "description": project_info.get("description", ""),
                "activity_count": len(data.get("activities", [])),
                "time_unit": project_info.get("time_unit", "hari"),
                "target": project_info.get("target", 0),
            })
        except (json.JSONDecodeError, OSError):
            # File rusak, lewati tapi jangan crash
            continue

    return projects


def proyek_ada(project_id: str, data_dir: Optional[str] = None) -> bool:
    """Cek apakah file proyek sudah ada."""
    filepath = _path_proyek(project_id, data_dir)
    return os.path.exists(filepath)
