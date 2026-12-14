"""
core/simulation.py — Simulasi skenario dan perbandingan jadwal.

Skenario hanya menyimpan daftar perubahan. Setiap kali dibuka, perubahan
diterapkan pada salinan data dasar, lalu CPM dan PERT dihitung ulang.
Data dasar proyek tidak pernah diubah oleh simulasi.
"""

from __future__ import annotations

import copy
from typing import Any, Dict, List, Optional

from core.cpm import EPSILON, format_hasil_cpm, format_jalur_kritis, hitung_cpm
from core.pert import analisis_pert


TIPE_SKENARIO = {
    "noncritical_extend": "Perpanjang aktivitas nonkritis",
    "critical_extend": "Perpanjang aktivitas kritis",
    "critical_crash": "Percepat aktivitas kritis",
    "custom": "Kustom",
}

FIELD_VALID = ("duration", "a", "m", "b")

FIELD_LABELS = {
    "duration": "durasi CPM",
    "a": "a (optimis)",
    "m": "m (paling mungkin)",
    "b": "b (pesimis)",
}


def label_tipe(tipe: str) -> str:
    return TIPE_SKENARIO.get(tipe, tipe or "Kustom")


def id_skenario_berikutnya(scenarios: List[Dict[str, Any]], prefix: str = "S") -> str:
    angka = []
    for sc in scenarios:
        sid = str(sc.get("id", ""))
        if sid.startswith(prefix):
            try:
                angka.append(int(sid[len(prefix):]))
            except ValueError:
                continue
    return f"{prefix}{max(angka, default=0) + 1}"


def validasi_skenario(
    data: Dict[str, Any],
    activities: List[Dict[str, Any]],
    id_lain: Optional[List[str]] = None,
    edit_id: Optional[str] = None,
) -> List[str]:
    """Validasi nama, tipe, dan daftar perubahan skenario."""
    errors: List[str] = []
    nama = str(data.get("name", "")).strip()
    if not nama:
        errors.append("Nama skenario wajib diisi.")

    sid = str(data.get("id", "")).strip()
    if sid and id_lain:
        existing = set(id_lain)
        if edit_id:
            existing.discard(edit_id)
        if sid in existing:
            errors.append(f"ID skenario '{sid}' sudah digunakan.")

    tipe = str(data.get("type", "custom")).strip()
    if tipe not in TIPE_SKENARIO:
        errors.append("Tipe skenario tidak dikenali.")

    act_map = {act["id"]: act for act in activities}
    changes = data.get("changes") or []
    if not changes:
        errors.append("Skenario harus memiliki minimal satu perubahan.")
        return errors

    for i, ch in enumerate(changes, start=1):
        aid = str(ch.get("activity_id", "")).strip()
        field = str(ch.get("field", "")).strip()
        if aid not in act_map:
            errors.append(f"Perubahan #{i}: aktivitas '{aid or '(kosong)'}' tidak ditemukan.")
            continue
        if field not in FIELD_VALID:
            errors.append(
                f"Perubahan #{i} pada {aid}: field harus salah satu dari duration, a, m, atau b."
            )
            continue
        try:
            nilai = float(ch.get("new"))
        except (TypeError, ValueError):
            errors.append(f"Perubahan #{i} pada {aid}: nilai baru harus berupa angka.")
            continue
        if field == "duration":
            if nilai <= 0 or abs(nilai - round(nilai)) > EPSILON:
                errors.append(
                    f"Perubahan #{i} pada {aid}: durasi CPM harus bilangan bulat lebih besar dari 0."
                )
        elif nilai < 0:
            errors.append(f"Perubahan #{i} pada {aid}: nilai {field} tidak boleh negatif.")

    if errors:
        return errors

    try:
        salinan = terapkan_perubahan(activities, changes)
    except ValueError as e:
        errors.append(str(e))
        return errors

    for act in salinan:
        a, m, b = float(act["a"]), float(act["m"]), float(act["b"])
        if not (a <= m <= b):
            errors.append(
                f"Setelah perubahan, aktivitas {act['id']} tidak memenuhi a ≤ m ≤ b "
                f"(a={a}, m={m}, b={b})."
            )
    return errors


def buat_skenario(data: Dict[str, Any], activities: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Bangun dict skenario; nilai lama diisi dari data dasar jika belum ada."""
    act_map = {act["id"]: act for act in activities}
    changes = []
    for ch in data.get("changes") or []:
        aid = str(ch.get("activity_id", "")).strip()
        field = str(ch.get("field", "")).strip()
        nilai_baru = ch.get("new")
        if field == "duration":
            nilai_baru = int(float(nilai_baru))
        else:
            nilai_baru = float(nilai_baru)
        nilai_lama = ch.get("old")
        if nilai_lama is None and aid in act_map:
            nilai_lama = act_map[aid].get(field)
        changes.append({
            "activity_id": aid,
            "field": field,
            "old": nilai_lama,
            "new": nilai_baru,
        })
    return {
        "id": str(data.get("id", "")).strip(),
        "name": str(data.get("name", "")).strip(),
        "type": str(data.get("type", "custom")).strip() or "custom",
        "changes": changes,
    }


def terapkan_perubahan(
    activities: List[Dict[str, Any]],
    changes: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Salin daftar aktivitas lalu terapkan perubahan. Data asli tidak diubah.
    """
    salinan = copy.deepcopy(activities)
    indeks = {act["id"]: i for i, act in enumerate(salinan)}
    for ch in changes:
        aid = ch.get("activity_id")
        field = ch.get("field")
        if aid not in indeks:
            raise ValueError(f"Aktivitas '{aid}' tidak ada pada data dasar.")
        if field not in FIELD_VALID:
            raise ValueError(f"Field '{field}' tidak didukung untuk simulasi.")
        nilai = ch.get("new")
        if field == "duration":
            salinan[indeks[aid]][field] = int(float(nilai))
        else:
            salinan[indeks[aid]][field] = float(nilai)
    return salinan


def hitung_skenario(
    activities: List[Dict[str, Any]],
    scenario: Dict[str, Any],
    target: float,
) -> Dict[str, Any]:
    """Hitung CPM dan PERT untuk satu skenario pada salinan data."""
    modified = terapkan_perubahan(activities, scenario.get("changes") or [])
    hasil_cpm = hitung_cpm(modified)
    hasil_pert = analisis_pert(modified, target=target, hasil_cpm_awal=hasil_cpm)
    return {
        "activities": modified,
        "cpm": hasil_cpm,
        "pert": hasil_pert,
        "tabel_cpm": format_hasil_cpm(modified, hasil_cpm),
        "jalur_formatted": format_jalur_kritis(
            hasil_cpm["jalur_kritis"], hasil_cpm["durasi_proyek"]
        ),
    }


def bandingkan_jadwal(
    activities: List[Dict[str, Any]],
    cpm_awal: Dict[str, Any],
    cpm_skenario: Dict[str, Any],
    time_unit: str = "hari",
) -> Dict[str, Any]:
    """Bandingkan jadwal awal vs skenario."""
    durasi_awal = cpm_awal["durasi_proyek"]
    durasi_baru = cpm_skenario["durasi_proyek"]
    selisih_durasi = durasi_baru - durasi_awal

    jalur_awal = [" → ".join(j) for j in cpm_awal["jalur_kritis"]]
    jalur_baru = [" → ".join(j) for j in cpm_skenario["jalur_kritis"]]

    act_map = {act["id"]: act for act in activities}
    urutan = cpm_awal.get("urutan") or [act["id"] for act in activities]
    per_aktivitas = []
    berubah_status = []

    for aid in urutan:
        h0 = cpm_awal["hasil"][aid]
        h1 = cpm_skenario["hasil"][aid]
        status_awal = h0["kritis"]
        status_baru = h1["kritis"]
        row = {
            "id": aid,
            "name": act_map.get(aid, {}).get("name", ""),
            "ES_awal": h0["ES"],
            "ES_baru": h1["ES"],
            "delta_ES": h1["ES"] - h0["ES"],
            "EF_awal": h0["EF"],
            "EF_baru": h1["EF"],
            "delta_EF": h1["EF"] - h0["EF"],
            "slack_awal": h0["slack"],
            "slack_baru": h1["slack"],
            "delta_slack": h1["slack"] - h0["slack"],
            "kritis_awal": status_awal,
            "kritis_baru": status_baru,
            "status_berubah": status_awal != status_baru,
        }
        per_aktivitas.append(row)
        if status_awal != status_baru:
            if status_baru:
                arah = "nonkritis menjadi kritis"
            else:
                arah = "kritis menjadi nonkritis"
            berubah_status.append({"id": aid, "arah": arah})

    ringkasan = buat_ringkasan_otomatis(
        selisih_durasi=selisih_durasi,
        time_unit=time_unit,
        jalur_awal=jalur_awal,
        jalur_baru=jalur_baru,
        berubah_status=berubah_status,
        jumlah_kritis_awal=len(cpm_awal["aktivitas_kritis"]),
        jumlah_kritis_baru=len(cpm_skenario["aktivitas_kritis"]),
    )

    return {
        "durasi_awal": durasi_awal,
        "durasi_baru": durasi_baru,
        "selisih_durasi": selisih_durasi,
        "jalur_awal": jalur_awal,
        "jalur_baru": jalur_baru,
        "jalur_berubah": set(jalur_awal) != set(jalur_baru),
        "jumlah_kritis_awal": len(cpm_awal["aktivitas_kritis"]),
        "jumlah_kritis_baru": len(cpm_skenario["aktivitas_kritis"]),
        "per_aktivitas": per_aktivitas,
        "berubah_status": berubah_status,
        "ringkasan": ringkasan,
    }


def buat_ringkasan_otomatis(
    selisih_durasi: float,
    time_unit: str,
    jalur_awal: List[str],
    jalur_baru: List[str],
    berubah_status: List[Dict[str, str]],
    jumlah_kritis_awal: int,
    jumlah_kritis_baru: int,
) -> str:
    """Teks ringkas untuk analisis dan rekomendasi."""
    bagian: List[str] = []
    if abs(selisih_durasi) < EPSILON:
        bagian.append(f"Durasi proyek tetap {time_unit} yang sama.")
    elif selisih_durasi > 0:
        bagian.append(f"Durasi proyek bertambah { _fmt_angka(selisih_durasi) } {time_unit}.")
    else:
        bagian.append(f"Durasi proyek berkurang { _fmt_angka(abs(selisih_durasi)) } {time_unit}.")

    if set(jalur_awal) != set(jalur_baru):
        bagian.append(
            "Jalur kritis berubah dari "
            + ("; ".join(jalur_awal) or "-")
            + " menjadi "
            + ("; ".join(jalur_baru) or "-")
            + "."
        )
    else:
        bagian.append("Jalur kritis tidak berubah.")

    if berubah_status:
        detil = "; ".join(f"{x['id']} {x['arah']}" for x in berubah_status)
        bagian.append(f"Perubahan status: {detil}.")
    else:
        bagian.append("Tidak ada aktivitas yang berubah status kritis.")

    if jumlah_kritis_awal != jumlah_kritis_baru:
        bagian.append(
            f"Jumlah aktivitas kritis berubah dari {jumlah_kritis_awal} menjadi {jumlah_kritis_baru}."
        )

    if selisih_durasi > EPSILON:
        bagian.append(
            "Rekomendasi: tinjau aktivitas yang menjadi kritis atau yang paling berpengaruh "
            "pada analisis sensitivitas sebelum menerima perpanjangan ini."
        )
    elif selisih_durasi < -EPSILON:
        bagian.append(
            "Rekomendasi: percepatan ini memangkas jadwal; pastikan sumber daya mencukupi "
            "untuk durasi baru pada aktivitas yang dipersingkat."
        )
    else:
        bagian.append(
            "Rekomendasi: durasi proyek aman, tetapi slack yang berkurang memperkecil "
            "cadangan waktu bila ada gangguan."
        )
    return " ".join(bagian)


def analisis_sensitivitas(activities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Untuk setiap aktivitas, tambah durasi 1 satuan lalu hitung perubahan durasi proyek.
    Diurutkan dari dampak terbesar.
    """
    dasar = hitung_cpm(activities)
    durasi_dasar = dasar["durasi_proyek"]
    hasil = []
    for act in activities:
        aid = act["id"]
        durasi_baru = float(act["duration"]) + 1.0
        cpm = hitung_cpm(activities, durasi_override={aid: durasi_baru})
        delta = cpm["durasi_proyek"] - durasi_dasar
        hasil.append({
            "id": aid,
            "name": act.get("name", ""),
            "kritis": dasar["hasil"][aid]["kritis"],
            "slack": dasar["hasil"][aid]["slack"],
            "durasi_proyek_baru": cpm["durasi_proyek"],
            "delta_durasi": delta,
        })
    hasil.sort(key=lambda r: (-r["delta_durasi"], r["id"]))
    return hasil


def duplikasi_skenario(scenario: Dict[str, Any], new_id: str) -> Dict[str, Any]:
    salinan = copy.deepcopy(scenario)
    salinan["id"] = new_id
    nama = scenario.get("name", "Skenario")
    salinan["name"] = f"{nama} (salinan)"
    return salinan


def _fmt_angka(nilai: float) -> str:
    if abs(nilai - round(nilai)) < EPSILON:
        return str(int(round(nilai)))
    return f"{nilai:.2f}"
