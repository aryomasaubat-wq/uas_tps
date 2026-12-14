"""
core/pert.py — Algoritma Program Evaluation and Review Technique (PERT).

Modul ini mengimplementasikan:
- Perhitungan TE (Expected Time), varians, dan standar deviasi per aktivitas.
- Forward & Backward pass CPM menggunakan TE sebagai durasi (memakai core.cpm.hitung_cpm).
- Penentuan varians proyek dan standar deviasi proyek (sigma_p) dari jalur kritis PERT.
- Pendekatan konservatif jika terdapat lebih dari satu jalur kritis PERT (varians terbesar).
- Perhitungan nilai Z dan probabilitas penyelesaian proyek menggunakan math.erf.
- Penanganan kasus khusus jika sigma_p = 0.
- Perbandingan jalur kritis CPM vs PERT beserta analisis perbedaannya.
- Teks interpretasi probabilitas serta catatan asumsi dan limitasi PERT.

Semua komentar menggunakan Bahasa Indonesia sesuai standar teknis.
"""

import math
from typing import List, Dict, Any, Optional, Tuple
from core.cpm import hitung_cpm, EPSILON


# ============================================================
# Perhitungan Parameter Aktivitas Tunggal
# ============================================================

def hitung_parameter_aktivitas_pert(a: float, m: float, b: float) -> Dict[str, float]:
    """
    Menghitung estimasi waktu yang diharapkan (TE), varians, dan standar deviasi
    untuk satu aktivitas berdasarkan estimasi waktu 3-titik:
    - a = waktu optimis
    - m = waktu paling mungkin (most likely)
    - b = waktu pesimis

    Rumus:
        TE = (a + 4*m + b) / 6
        varians = ((b - a) / 6) ** 2
        standar_deviasi = sqrt(varians) = (b - a) / 6
    """
    te = (a + 4.0 * m + b) / 6.0
    rentang_per_6 = (b - a) / 6.0
    varians = rentang_per_6 ** 2
    standar_deviasi = rentang_per_6  # karena b >= a >= 0

    return {
        "te": te,
        "varians": varians,
        "standar_deviasi": standar_deviasi,
    }


# ============================================================
# Fungsi Distribusi Normal Standar Φ(Z) menggunakan math.erf
# ============================================================

def hitung_probabilitas_normal(z: float) -> float:
    """
    Menghitung probabilitas kumulatif distribusi normal standar P(Z <= z) = Φ(z).
    Menggunakan fungsi galat bawaan Python math.erf tanpa tabel statistik.

    Rumus:
        Φ(z) = 0.5 * (1 + erf(z / sqrt(2)))
    """
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


# ============================================================
# Analisis Lengkap PERT Proyek
# ============================================================

def analisis_pert(activities: List[Dict[str, Any]],
                 target: float,
                 hasil_cpm_awal: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Menjalankan analisis PERT menyeluruh untuk suatu proyek:
    1. Menghitung TE, varians, dan deviasi standar setiap aktivitas.
    2. Menjalankan hitung_cpm dengan durasi = TE untuk mendapatkan jalur kritis PERT dan TEp.
    3. Menghitung varians proyek dan sigma_p (dengan strategi konservatif bila multi-jalur kritis).
    4. Menghitung nilai Z dan probabilitas tercapainya target.
    5. Menghasilkan teks interpretasi dan membandingkan jalur kritis CPM vs PERT.

    Parameter:
        activities: daftar data aktivitas (harus memuat a, m, b, duration, predecessors)
        target: target waktu penyelesaian proyek (T)
        hasil_cpm_awal: hasil CPM reguler sebelumnya (opsional, jika tidak ada akan dihitung otomatis)

    Return:
        dict berisi hasil lengkap analisis PERT.
    """
    if not activities:
        raise ValueError("Tidak ada aktivitas untuk dianalisis PERT.")

    # 1. Parameter PERT per aktivitas
    tabel_aktivitas = {}
    te_map = {}
    for act in activities:
        aid = act["id"]
        a = float(act.get("a", act.get("duration", 0)))
        m = float(act.get("m", act.get("duration", 0)))
        b = float(act.get("b", act.get("duration", 0)))

        param = hitung_parameter_aktivitas_pert(a, m, b)
        te_map[aid] = param["te"]
        tabel_aktivitas[aid] = {
            "id": aid,
            "name": act.get("name", ""),
            "a": a,
            "m": m,
            "b": b,
            "te": param["te"],
            "varians": param["varians"],
            "standar_deviasi": param["standar_deviasi"],
        }

    # 2. Jalur kritis PERT dihitung menggunakan durasi = TE
    cpm_pert = hitung_cpm(activities, durasi_override=te_map)
    te_proyek = cpm_pert["durasi_proyek"]  # TEp
    jalur_kritis_pert = cpm_pert["jalur_kritis"]
    aktivitas_kritis_pert = cpm_pert["aktivitas_kritis"]

    # 3. Varians Proyek dan Standar Deviasi Proyek
    # Jika terdapat lebih dari 1 jalur kritis, pilih jalur dengan varians terbesar (konservatif)
    info_jalur = []
    varians_terpilih = 0.0
    jalur_terpilih = []

    for jalur in jalur_kritis_pert:
        var_jalur = sum(tabel_aktivitas[aid]["varians"] for aid in jalur)
        info_jalur.append({
            "jalur": jalur,
            "jalur_teks": " → ".join(jalur),
            "varians": var_jalur,
            "sigma": math.sqrt(var_jalur),
        })
        if var_jalur > varians_terpilih or not jalur_terpilih:
            varians_terpilih = var_jalur
            jalur_terpilih = jalur

    varians_proyek = varians_terpilih
    sigma_proyek = math.sqrt(varians_proyek)

    catatan_multi_jalur = None
    if len(jalur_kritis_pert) > 1:
        catatan_multi_jalur = (
            f"Ditemukan {len(jalur_kritis_pert)} jalur kritis PERT alternatif. "
            f"Berdasarkan prinsip manajemen risiko konservatif, varians proyek "
            f"diambil dari jalur dengan varians terbesar yaitu '{' → '.join(jalur_terpilih)}' "
            f"(varians = {varians_proyek:.4f})."
        )

    # 4. Nilai Z dan Probabilitas
    catatan_kasus_khusus = None
    if sigma_proyek < EPSILON:
        # Kasus khusus varians 0: deterministik (misal jika a == m == b pada semua jalur kritis)
        z_score = None
        if target >= te_proyek:
            probabilitas = 1.0  # 100%
            catatan_kasus_khusus = (
                "Standar deviasi proyek bernilai 0 (semua aktivitas kritis memiliki variabilitas 0). "
                "Karena target waktu T >= TEp, probabilitas penyelesaian proyek adalah 100% (pasti tercapai)."
            )
        else:
            probabilitas = 0.0  # 0%
            catatan_kasus_khusus = (
                "Standar deviasi proyek bernilai 0 (semua aktivitas kritis memiliki variabilitas 0). "
                "Karena target waktu T < TEp, probabilitas penyelesaian proyek adalah 0% (tidak mungkin tercapai)."
            )
    else:
        # Rumus standar Z = (T - TEp) / sigma_p
        z_score = (target - te_proyek) / sigma_proyek
        probabilitas = hitung_probabilitas_normal(z_score)

    persentase_probabilitas = probabilitas * 100.0

    # 5. Perbandingan Jalur Kritis CPM vs PERT
    if hasil_cpm_awal is None:
        hasil_cpm_awal = hitung_cpm(activities)

    jalur_cpm = hasil_cpm_awal["jalur_kritis"]
    durasi_cpm = hasil_cpm_awal["durasi_proyek"]

    # Bandingkan himpunan jalur kritis
    set_jalur_cpm = {tuple(j) for j in jalur_cpm}
    set_jalur_pert = {tuple(j) for j in jalur_kritis_pert}
    jalur_sama = (set_jalur_cpm == set_jalur_pert)

    penjelasan_perbedaan = None
    if not jalur_sama:
        cpm_str = ", ".join(" → ".join(j) for j in jalur_cpm)
        pert_str = ", ".join(" → ".join(j) for j in jalur_kritis_pert)
        penjelasan_perbedaan = (
            f"Jalur kritis CPM ({cpm_str}) berbeda dari jalur kritis PERT ({pert_str}). "
            f"Hal ini terjadi karena durasi pada CPM menggunakan estimasi durasi tunggal deterministik, "
            f"sedangkan PERT menggunakan expected time (TE = (a + 4m + b)/6) yang memperhitungkan "
            f"ketidakpastian waktu optimis dan pesimis, sehingga mengakibatkan pergeseran lintasan terpanjang."
        )

    # 6. Teks Interpretasi dan Asumsi
    interpretasi = (
        f"Dengan target penyelesaian sebesar {target:.2f} satuan waktu dan perkiraan rata-rata "
        f"penyelesaian proyek (TEp) sebesar {te_proyek:.2f} satuan waktu (standar deviasi σp = {sigma_proyek:.2f}), "
        f"probabilitas proyek dapat diselesaikan tepat waktu (T ≤ {target:.2f}) adalah {persentase_probabilitas:.2f}%."
    )

    asumsi_dan_keterbatasan = [
        "Distribusi Normal: Total durasi proyek diasumsikan berdistribusi normal berdasarkan Central Limit Theorem (CLT).",
        "Independensi Aktivitas: Seluruh aktivitas pada jalur kritis diasumsikan saling bebas/independen satu sama lain.",
        "Fokus Jalur Kritis: Varians proyek hanya dihitung dari aktivitas di jalur kritis; variabilitas pada jalur non-kritis atau hampir-kritis diabaikan.",
        "Pendekatan Konservatif: Jika terdapat multi-jalur kritis, dipilih jalur dengan ketidakpastian (varians) tertinggi."
    ]

    return {
        "tabel_aktivitas": tabel_aktivitas,
        "te_proyek": te_proyek,
        "varians_proyek": varians_proyek,
        "sigma_proyek": sigma_proyek,
        "target": target,
        "z_score": z_score,
        "probabilitas": probabilitas,
        "persentase_probabilitas": persentase_probabilitas,
        "jalur_kritis_pert": jalur_kritis_pert,
        "jalur_terpilih": jalur_terpilih,
        "semua_info_jalur": info_jalur,
        "aktivitas_kritis_pert": aktivitas_kritis_pert,
        "hasil_cpm_pert": cpm_pert,
        "cpm_reguler": {
            "durasi": durasi_cpm,
            "jalur_kritis": jalur_cpm,
        },
        "jalur_sama": jalur_sama,
        "penjelasan_perbedaan": penjelasan_perbedaan,
        "catatan_multi_jalur": catatan_multi_jalur,
        "catatan_kasus_khusus": catatan_kasus_khusus,
        "interpretasi": interpretasi,
        "asumsi_dan_keterbatasan": asumsi_dan_keterbatasan,
    }
