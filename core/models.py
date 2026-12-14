"""
core/models.py — Struktur data, validasi proyek dan aktivitas, deteksi siklus.

Modul ini terpisah dari Flask agar bisa diuji secara independen.
Semua pesan error dalam bahasa Indonesia.
"""

import re
import networkx as nx
from typing import List, Dict, Any, Optional, Tuple


# ============================================================
# Konstanta
# ============================================================

SATUAN_WAKTU_VALID = ("hari", "minggu")

# Batas jumlah aktivitas (peringatan, bukan penghalang)
AKTIVITAS_MIN_REKOMENDASI = 10
AKTIVITAS_MAX_REKOMENDASI = 20


# ============================================================
# Validasi Proyek
# ============================================================

def validasi_proyek(data: Dict[str, Any],
                    id_proyek_lain: Optional[List[str]] = None) -> List[str]:
    """
    Validasi data proyek. Mengembalikan daftar pesan error.
    Daftar kosong berarti data valid.

    Parameter:
        data: dict dengan kunci id, name, description, start_date, target, time_unit
        id_proyek_lain: daftar ID proyek yang sudah ada (untuk cek duplikat)

    Return:
        List[str]: daftar pesan error (kosong jika valid)
    """
    errors = []

    # ID wajib dan unik
    project_id = data.get("id", "").strip()
    if not project_id:
        errors.append("ID proyek wajib diisi.")
    elif id_proyek_lain and project_id in id_proyek_lain:
        errors.append(f"ID proyek '{project_id}' sudah digunakan.")

    # Nama wajib
    name = data.get("name", "").strip()
    if not name:
        errors.append("Nama proyek wajib diisi.")

    # Target penyelesaian: angka positif
    target = data.get("target")
    if target is None or target == "":
        errors.append("Target penyelesaian wajib diisi.")
    else:
        try:
            target_num = float(target)
            if target_num <= 0:
                errors.append("Target penyelesaian harus berupa angka positif.")
        except (ValueError, TypeError):
            errors.append(f"Target penyelesaian '{target}' bukan angka yang valid.")

    # Satuan waktu
    time_unit = data.get("time_unit", "").strip().lower()
    if time_unit not in SATUAN_WAKTU_VALID:
        errors.append(
            f"Satuan waktu '{time_unit}' tidak valid. "
            f"Pilihan: {', '.join(SATUAN_WAKTU_VALID)}."
        )

    return errors


def sanitasi_id_file(project_id: str) -> str:
    """
    Sanitasi ID proyek menjadi nama file yang aman.
    Hanya alfanumerik, strip, dan underscore yang diizinkan.
    """
    # Ganti karakter tidak aman dengan underscore
    safe = re.sub(r'[^\w\-]', '_', project_id.strip())
    # Hapus underscore berulang
    safe = re.sub(r'_+', '_', safe).strip('_')
    if not safe:
        safe = "proyek"
    return safe


def buat_proyek_baru(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Buat struktur data proyek baru yang lengkap.
    Asumsi: data sudah divalidasi.
    """
    return {
        "project": {
            "id": data["id"].strip(),
            "name": data["name"].strip(),
            "description": data.get("description", "").strip(),
            "start_date": data.get("start_date", ""),
            "target": float(data["target"]),
            "time_unit": data.get("time_unit", "hari").strip().lower(),
        },
        "activities": [],
        "scenarios": [],
        "report_notes": {"conclusion": "", "recommendation": ""},
    }


# ============================================================
# Validasi Aktivitas
# ============================================================

def validasi_aktivitas(data: Dict[str, Any],
                       id_aktivitas_lain: List[str],
                       edit_id: Optional[str] = None) -> List[str]:
    """
    Validasi data satu aktivitas. Mengembalikan daftar pesan error.

    Parameter:
        data: dict dengan kunci id, name, predecessors, duration, a, m, b
        id_aktivitas_lain: daftar ID aktivitas yang sudah ada di proyek
        edit_id: jika sedang mengedit, ID asli aktivitas (agar tidak dianggap duplikat)

    Return:
        List[str]: daftar pesan error (kosong jika valid)
    """
    errors = []

    # --- ID aktivitas ---
    act_id = data.get("id", "").strip()
    if not act_id:
        errors.append("ID aktivitas wajib diisi.")
    else:
        # Cek duplikat (kecuali jika edit dan ID tidak berubah)
        existing = set(id_aktivitas_lain)
        if edit_id and edit_id in existing:
            existing.discard(edit_id)
        if act_id in existing:
            errors.append(f"ID aktivitas '{act_id}' sudah digunakan.")

    # --- Nama aktivitas ---
    name = data.get("name", "").strip()
    if not name:
        errors.append("Nama aktivitas wajib diisi.")

    # --- Durasi CPM: bilangan bulat > 0 ---
    duration = data.get("duration")
    if duration is None or duration == "":
        errors.append("Durasi CPM wajib diisi.")
    else:
        try:
            dur_val = int(duration)
            if dur_val <= 0:
                errors.append(
                    f"Durasi CPM aktivitas '{act_id}' harus bilangan bulat positif "
                    f"(diterima: {duration})."
                )
        except (ValueError, TypeError):
            errors.append(
                f"Durasi CPM aktivitas '{act_id}' harus bilangan bulat "
                f"(diterima: '{duration}')."
            )

    # --- a, m, b: angka >= 0, a ≤ m ≤ b ---
    a_val = _parse_angka_non_negatif(data.get("a"), "a", act_id, errors)
    m_val = _parse_angka_non_negatif(data.get("m"), "m", act_id, errors)
    b_val = _parse_angka_non_negatif(data.get("b"), "b", act_id, errors)

    if a_val is not None and m_val is not None and b_val is not None:
        if a_val > m_val:
            errors.append(
                f"Aktivitas '{act_id}': nilai a ({a_val}) tidak boleh "
                f"lebih besar dari m ({m_val})."
            )
        if m_val > b_val:
            errors.append(
                f"Aktivitas '{act_id}': nilai m ({m_val}) tidak boleh "
                f"lebih besar dari b ({b_val})."
            )

    # --- Predecessor ---
    predecessors = data.get("predecessors", [])
    if isinstance(predecessors, str):
        # Bisa berupa string koma-separated dari form
        predecessors = [p.strip() for p in predecessors.split(",") if p.strip()]

    for pred in predecessors:
        if pred == act_id:
            errors.append(
                f"Aktivitas '{act_id}' tidak boleh menjadi predecessor dirinya sendiri."
            )
        elif pred not in id_aktivitas_lain:
            errors.append(
                f"Predecessor '{pred}' pada aktivitas '{act_id}' tidak ditemukan."
            )

    return errors


def _parse_angka_non_negatif(value, field_name: str, act_id: str,
                              errors: List[str]) -> Optional[float]:
    """
    Parse dan validasi angka non-negatif untuk field a, m, atau b.
    Menambahkan error ke list jika tidak valid.
    Mengembalikan float atau None.
    """
    if value is None or value == "":
        errors.append(
            f"Nilai {field_name} pada aktivitas '{act_id}' wajib diisi."
        )
        return None
    try:
        val = float(value)
        if val < 0:
            errors.append(
                f"Nilai {field_name} pada aktivitas '{act_id}' tidak boleh negatif "
                f"(diterima: {value})."
            )
            return None
        return val
    except (ValueError, TypeError):
        errors.append(
            f"Nilai {field_name} pada aktivitas '{act_id}' harus berupa angka "
            f"(diterima: '{value}')."
        )
        return None


def buat_aktivitas(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Buat dict aktivitas yang sudah dinormalisasi.
    Asumsi: data sudah divalidasi.
    """
    predecessors = data.get("predecessors", [])
    if isinstance(predecessors, str):
        predecessors = [p.strip() for p in predecessors.split(",") if p.strip()]

    a_val = float(data["a"])
    m_val = float(data["m"])
    b_val = float(data["b"])

    return {
        "id": data["id"].strip(),
        "name": data["name"].strip(),
        "predecessors": predecessors,
        "duration": int(data["duration"]),
        "a": int(round(a_val)) if abs(a_val - round(a_val)) < 1e-9 else a_val,
        "m": int(round(m_val)) if abs(m_val - round(m_val)) < 1e-9 else m_val,
        "b": int(round(b_val)) if abs(b_val - round(b_val)) < 1e-9 else b_val,
    }


# ============================================================
# Deteksi Siklus
# ============================================================

def bangun_graf(activities: List[Dict[str, Any]]) -> nx.DiGraph:
    """
    Bangun graf berarah (directed graph) dari daftar aktivitas.
    Node = ID aktivitas, edge = predecessor → aktivitas.

    Parameter:
        activities: daftar dict aktivitas (masing-masing punya 'id' dan 'predecessors')

    Return:
        nx.DiGraph
    """
    G = nx.DiGraph()
    for act in activities:
        G.add_node(act["id"])
    for act in activities:
        for pred in act.get("predecessors", []):
            # Edge dari predecessor ke aktivitas (pred harus selesai dulu)
            G.add_edge(pred, act["id"])
    return G


def deteksi_siklus(activities: List[Dict[str, Any]]) -> Optional[str]:
    """
    Deteksi apakah graf aktivitas memiliki siklus.

    Return:
        None jika tidak ada siklus.
        String pesan error berisi rute siklus jika ada.
        Contoh: "Siklus terdeteksi: A → B → C → A"
    """
    G = bangun_graf(activities)

    if nx.is_directed_acyclic_graph(G):
        return None

    # Ambil rute siklus untuk pesan error
    try:
        cycle_edges = nx.find_cycle(G, orientation="original")
        # cycle_edges = [(u, v, direction), ...]
        # Bangun rute: ambil node pertama dari setiap edge
        nodes_in_cycle = [edge[0] for edge in cycle_edges]
        # Tambahkan node pertama di akhir untuk menunjukkan siklus lengkap
        nodes_in_cycle.append(nodes_in_cycle[0])
        rute = " → ".join(nodes_in_cycle)
        return f"Siklus terdeteksi: {rute}"
    except nx.NetworkXNoCycle:
        return None


def cek_siklus_setelah_perubahan(activities_existing: List[Dict[str, Any]],
                                  aktivitas_baru: Dict[str, Any],
                                  edit_id: Optional[str] = None) -> Optional[str]:
    """
    Cek apakah menambah/mengubah satu aktivitas akan menyebabkan siklus.

    Parameter:
        activities_existing: daftar aktivitas yang sudah ada
        aktivitas_baru: aktivitas yang akan ditambahkan atau diubah
        edit_id: jika mengedit, ID asli aktivitas yang sedang diubah

    Return:
        None jika aman (tidak ada siklus).
        String pesan error jika akan menyebabkan siklus.
    """
    # Buat salinan daftar aktivitas
    activities_copy = []
    for act in activities_existing:
        if edit_id and act["id"] == edit_id:
            # Ganti dengan data baru
            continue
        activities_copy.append(act)

    # Tambahkan aktivitas baru
    activities_copy.append(aktivitas_baru)

    return deteksi_siklus(activities_copy)


def urutan_topologis(activities: List[Dict[str, Any]]) -> List[str]:
    """
    Mengembalikan urutan topologis ID aktivitas.
    Digunakan untuk forward pass, backward pass, dan urutan Gantt Chart.

    Raise:
        ValueError jika graf memiliki siklus.
    """
    G = bangun_graf(activities)
    try:
        return list(nx.topological_sort(G))
    except nx.NetworkXUnfeasible:
        raise ValueError("Tidak dapat mengurutkan: graf memiliki siklus.")


def cari_aktivitas_awal(activities: List[Dict[str, Any]]) -> List[str]:
    """
    Cari aktivitas awal (tanpa predecessor).
    """
    return [act["id"] for act in activities if not act.get("predecessors")]


def cari_aktivitas_akhir(activities: List[Dict[str, Any]]) -> List[str]:
    """
    Cari aktivitas akhir (tanpa successor).
    """
    all_ids = {act["id"] for act in activities}
    # Kumpulkan semua yang menjadi predecessor aktivitas lain
    has_successor = set()
    for act in activities:
        for pred in act.get("predecessors", []):
            has_successor.add(pred)
    return [aid for aid in all_ids if aid not in has_successor]


def hapus_referensi_predecessor(activities: List[Dict[str, Any]],
                                 id_dihapus: str) -> List[str]:
    """
    Hapus referensi predecessor id_dihapus dari semua aktivitas.

    Return:
        Daftar ID aktivitas yang terpengaruh (predecessor-nya dihapus).
    """
    terpengaruh = []
    for act in activities:
        if id_dihapus in act.get("predecessors", []):
            act["predecessors"] = [
                p for p in act["predecessors"] if p != id_dihapus
            ]
            terpengaruh.append(act["id"])
    return terpengaruh


def peringatan_jumlah_aktivitas(count: int) -> Optional[str]:
    """
    Peringatan jumlah aktivitas.
    Hanya peringatan, bukan penghalang.
    """
    if count < AKTIVITAS_MIN_REKOMENDASI:
        return (
            f"Jumlah aktivitas ({count}) kurang dari rekomendasi minimum "
            f"({AKTIVITAS_MIN_REKOMENDASI}). Disarankan menambah aktivitas."
        )
    elif count > AKTIVITAS_MAX_REKOMENDASI:
        return (
            f"Jumlah aktivitas ({count}) melebihi rekomendasi maksimum "
            f"({AKTIVITAS_MAX_REKOMENDASI}). Pertimbangkan untuk menyederhanakan."
        )
    return None
