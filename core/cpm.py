"""
core/cpm.py — Algoritma Critical Path Method (CPM).

Modul ini berisi:
- Forward pass: menghitung ES (Early Start) dan EF (Early Finish)
- Backward pass: menghitung LS (Late Start) dan LF (Late Finish)
- Slack (float/total float) dan identifikasi aktivitas kritis
- Pencarian semua jalur kritis

Fungsi hitung_cpm() dipakai untuk:
- CPM murni (durasi = durasi tetap integer)
- PERT (durasi = TE = expected time)
- Simulasi skenario (durasi yang dimodifikasi)

Semua komentar dalam bahasa Indonesia.
"""

from typing import List, Dict, Any, Optional, Tuple
from core.models import bangun_graf, urutan_topologis, cari_aktivitas_awal, cari_aktivitas_akhir
import networkx as nx


# Epsilon untuk perbandingan bilangan desimal (dipakai saat PERT)
EPSILON = 1e-9


def hitung_cpm(activities: List[Dict[str, Any]],
               durasi_override: Optional[Dict[str, float]] = None
               ) -> Dict[str, Any]:
    """
    Hitung CPM: forward pass, backward pass, slack, dan jalur kritis.

    Fungsi ini dipakai untuk CPM, PERT (durasi = TE), dan simulasi.

    Parameter:
        activities: daftar dict aktivitas, masing-masing punya 'id', 'predecessors', 'duration'
        durasi_override: dict {id_aktivitas: durasi} untuk mengganti durasi default.
                         Digunakan oleh PERT (durasi = TE) dan simulasi skenario.

    Return:
        dict berisi:
        - 'hasil': dict {id_aktivitas: {ES, EF, LS, LF, slack, kritis}}
        - 'durasi_proyek': float, durasi total proyek
        - 'jalur_kritis': list of list, semua jalur kritis
        - 'aktivitas_kritis': list of str, ID aktivitas kritis
        - 'urutan': list of str, urutan topologis

    Raise:
        ValueError jika graf memiliki siklus atau tidak ada aktivitas.

    Rumus:
        Forward pass:
            ES[i] = max(EF[p] untuk setiap predecessor p, batas mulai, atau 0)
            EF[i] = ES[i] + durasi[i]
        Backward pass:
            LF[i] = min(LS[s] untuk setiap successor s), atau durasi_proyek jika tanpa successor
            LS[i] = LF[i] - durasi[i]
        Slack:
            slack[i] = LS[i] - ES[i]   (sama dengan LF[i] - EF[i])
        Kritis:
            aktivitas kritis jika |slack[i]| < epsilon
    """
    if not activities:
        raise ValueError("Tidak ada aktivitas untuk dihitung.")

    # --- Persiapan ---
    # Buat mapping ID → aktivitas untuk akses cepat
    act_map = {act["id"]: act for act in activities}

    # schedule_shift is a legacy predecessor lag; schedule_start is a start-time constraint.
    durasi = {}
    raw_shift = {}
    schedule_start = {}
    for act in activities:
        aid = act["id"]
        if durasi_override and aid in durasi_override:
            durasi[aid] = float(durasi_override[aid])
        else:
            durasi[aid] = float(act["duration"])
        raw_shift[aid] = float(act.get("schedule_shift", 0.0) or 0.0)
        start = act.get("schedule_start")
        schedule_start[aid] = None if start is None else float(start)

    # Urutan topologis (raise ValueError jika ada siklus)
    urutan = urutan_topologis(activities)

    # Bangun mapping predecessor dan successor
    predecessors = {act["id"]: list(act.get("predecessors", [])) for act in activities}
    successors = {act["id"]: [] for act in activities}
    for act in activities:
        for pred in act.get("predecessors", []):
            if pred in successors:
                successors[pred].append(act["id"])

    # --- Forward Pass ---
    # Respect predecessor completion, legacy lags, and any requested start-time constraint.
    # EF[i] = ES[i] + durasi[i]
    ES = {}
    EF = {}
    effective_shift = {}
    for aid in urutan:
        preds = predecessors[aid]
        if not preds:
            base_es = 0.0
        else:
            # Nilai terbesar dari EF semua predecessor
            base_es = max(EF[p] for p in preds)
        shift_val = raw_shift[aid]
        # Jaga agar ES tidak bernilai negatif (misal pada PERT saat TE < durasi CPM)
        if base_es + shift_val < 0.0:
            shift_val = -base_es
        effective_shift[aid] = shift_val
        ES[aid] = base_es + shift_val
        if schedule_start[aid] is not None:
            ES[aid] = max(ES[aid], schedule_start[aid])
        # EF = ES + durasi
        EF[aid] = ES[aid] + durasi[aid]

    # --- Durasi Proyek ---
    # Durasi proyek = nilai terbesar dari EF seluruh aktivitas
    durasi_proyek = max(EF.values())

    # --- Backward Pass ---
    # LF[i] = min(LS[s] - legacy lag[s] for successors), or project duration at the end.
    # LS[i] = LF[i] - durasi[i]
    LS = {}
    LF = {}
    for aid in reversed(urutan):
        succs = successors[aid]
        if not succs:
            # Aktivitas akhir: LF = durasi proyek
            LF[aid] = durasi_proyek
        else:
            # LF = nilai terkecil dari (LS[s] - shift[s]) semua successor
            LF[aid] = min(LS[s] - effective_shift[s] for s in succs)
        # LS = LF - durasi
        LS[aid] = LF[aid] - durasi[aid]

    # --- Slack dan Status Kritis ---
    # Slack = LS - ES (sama dengan LF - EF)
    # Aktivitas kritis: slack ≈ 0 (|slack| < epsilon)
    hasil = {}
    aktivitas_kritis = []
    for aid in urutan:
        slack = LS[aid] - ES[aid]
        kritis = abs(slack) < EPSILON
        if kritis:
            aktivitas_kritis.append(aid)
        hasil[aid] = {
            "ES": ES[aid],
            "EF": EF[aid],
            "LS": LS[aid],
            "LF": LF[aid],
            "slack": slack,
            "kritis": kritis,
        }

    # --- Cari Semua Jalur Kritis ---
    jalur_kritis = _cari_semua_jalur_kritis(
        activities, hasil, ES, EF, durasi, durasi_proyek, effective_shift
    )

    return {
        "hasil": hasil,
        "durasi_proyek": durasi_proyek,
        "jalur_kritis": jalur_kritis,
        "aktivitas_kritis": aktivitas_kritis,
        "urutan": urutan,
    }


def _cari_semua_jalur_kritis(activities: List[Dict[str, Any]],
                              hasil: Dict[str, Dict],
                              ES: Dict[str, float],
                              EF: Dict[str, float],
                              durasi: Dict[str, float],
                              durasi_proyek: float,
                              effective_shift: Optional[Dict[str, float]] = None
                              ) -> List[List[str]]:
    """
    Cari semua jalur kritis menggunakan DFS pada subgraf aktivitas kritis.

    Jalur kritis = rantai aktivitas dengan slack 0, dari aktivitas awal kritis
    ke aktivitas akhir kritis, di mana setiap sisi memenuhi
    EF[predecessor] + shift[successor] = ES[successor].

    Setiap jalur diverifikasi: jumlah (durasi + shift) harus sama dengan durasi proyek.

    Parameter:
        activities: daftar aktivitas
        hasil: dict hasil CPM per aktivitas
        ES, EF: dict Early Start / Early Finish
        durasi: dict durasi per aktivitas
        durasi_proyek: durasi total proyek
        effective_shift: dict pergeseran jadwal efektif per aktivitas (opsional)

    Return:
        List of list of str: setiap list berisi ID aktivitas pada satu jalur kritis.
    """
    if effective_shift is None:
        effective_shift = {act["id"]: 0.0 for act in activities}

    # Filter hanya aktivitas kritis
    kritis_ids = {aid for aid, h in hasil.items() if h["kritis"]}

    if not kritis_ids:
        return []

    # Bangun mapping successor kritis
    # Hanya sisi di mana EF[pred] + shift[succ] ≈ ES[succ] (tersambung langsung)
    predecessors = {act["id"]: list(act.get("predecessors", [])) for act in activities}
    successors_kritis = {aid: [] for aid in kritis_ids}

    for act in activities:
        aid = act["id"]
        if aid not in kritis_ids:
            continue
        for pred in predecessors[aid]:
            if pred in kritis_ids and abs((EF[pred] + effective_shift.get(aid, 0.0)) - ES[aid]) < EPSILON:
                successors_kritis[pred].append(aid)

    # Cari aktivitas awal kritis (tanpa predecessor kritis yang terhubung)
    awal_kritis = set(kritis_ids)
    for aid in kritis_ids:
        for pred in predecessors.get(aid, []):
            if pred in kritis_ids and abs((EF[pred] + effective_shift.get(aid, 0.0)) - ES[aid]) < EPSILON:
                awal_kritis.discard(aid)

    # Cari aktivitas akhir kritis (tanpa successor kritis)
    akhir_kritis = {aid for aid in kritis_ids if not successors_kritis[aid]}

    # DFS dari setiap aktivitas awal kritis ke aktivitas akhir kritis
    semua_jalur = []

    def dfs(node: str, jalur_saat_ini: List[str]):
        """Telusuri semua jalur dari node ke aktivitas akhir kritis."""
        jalur_saat_ini.append(node)

        if node in akhir_kritis:
            # Simpan salinan jalur
            semua_jalur.append(list(jalur_saat_ini))
        else:
            for succ in successors_kritis[node]:
                dfs(succ, jalur_saat_ini)

        jalur_saat_ini.pop()

    for start in sorted(awal_kritis):
        dfs(start, [])

    # --- Verifikasi: durasi + shift setiap jalur harus sama dengan durasi proyek ---
    for jalur in semua_jalur:
        durasi_jalur = (
            ES[jalur[0]]
            + durasi[jalur[0]]
            + sum(
                durasi[aid] + effective_shift.get(aid, 0.0)
                for aid in jalur[1:]
            )
        )
        if abs(durasi_jalur - durasi_proyek) > EPSILON:
            raise ValueError(
                f"Error internal: durasi jalur kritis {' → '.join(jalur)} "
                f"= {durasi_jalur}, tidak sama dengan durasi proyek = {durasi_proyek}."
            )

    return semua_jalur


def format_hasil_cpm(activities: List[Dict[str, Any]],
                     hasil_cpm: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Format hasil CPM menjadi daftar dict untuk ditampilkan di tabel.

    Kolom: ID, nama, durasi, ES, EF, LS, LF, slack, status kritis.

    Parameter:
        activities: daftar aktivitas asli (untuk nama dan durasi)
        hasil_cpm: output dari hitung_cpm()

    Return:
        List of dict dengan kunci: id, name, duration, ES, EF, LS, LF, slack, kritis
    """
    act_map = {act["id"]: act for act in activities}
    hasil = hasil_cpm["hasil"]
    urutan = hasil_cpm["urutan"]

    tabel = []
    for aid in urutan:
        act = act_map[aid]
        h = hasil[aid]
        tabel.append({
            "id": aid,
            "name": act.get("name", ""),
            "duration": act.get("duration", 0),
            "ES": h["ES"],
            "EF": h["EF"],
            "LS": h["LS"],
            "LF": h["LF"],
            "slack": h["slack"],
            "kritis": h["kritis"],
        })

    return tabel


def format_jalur_kritis(jalur_kritis: List[List[str]],
                        durasi_proyek: float) -> List[Dict[str, Any]]:
    """
    Format jalur kritis untuk ditampilkan di UI.

    Return:
        List of dict dengan kunci: jalur (str), durasi (float)
    """
    result = []
    for jalur in jalur_kritis:
        result.append({
            "jalur": " → ".join(jalur),
            "durasi": durasi_proyek,
        })
    return result
