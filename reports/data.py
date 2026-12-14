"""
Mengumpulkan payload laporan dari hasil analisis yang sedang dihitung.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from core.cpm import format_hasil_cpm, format_jalur_kritis, hitung_cpm
from core.pert import analisis_pert
from core.simulation import analisis_sensitivitas, bandingkan_jadwal, hitung_skenario, label_tipe
from viz.gantt import buat_gantt_figure, ekspor_gantt_png_bytes


def kumpulkan_data_laporan(
    proyek: Dict[str, Any],
    scenario_ids: Optional[List[str]] = None,
    include_gantt: bool = True,
) -> Dict[str, Any]:
    activities = proyek.get("activities") or []
    info = proyek["project"]
    target = float(info.get("target", 0) or 0)
    time_unit = info.get("time_unit", "hari")

    cpm = hitung_cpm(activities) if activities else None
    pert = analisis_pert(activities, target=target, hasil_cpm_awal=cpm) if activities else None
    sensitivitas = analisis_sensitivitas(activities) if activities else []

    gantt_png = None
    if include_gantt and activities and cpm:
        try:
            fig = buat_gantt_figure(activities, hasil_cpm=cpm, time_unit=time_unit)
            gantt_png = ekspor_gantt_png_bytes(fig)
        except Exception:
            gantt_png = None

    scenarios_out = []
    all_scenarios = proyek.get("scenarios") or []
    if scenario_ids is None:
        selected = {sc["id"] for sc in all_scenarios}
    else:
        selected = set(scenario_ids)
    for sc in all_scenarios:
        if sc.get("id") not in selected:
            continue
        hasil = hitung_skenario(activities, sc, target=target)
        banding = bandingkan_jadwal(activities, cpm, hasil["cpm"], time_unit=time_unit)
        scenarios_out.append({
            "scenario": sc,
            "tipe_label": label_tipe(sc.get("type", "custom")),
            "cpm": hasil["cpm"],
            "pert": hasil["pert"],
            "tabel_cpm": hasil["tabel_cpm"],
            "perbandingan": banding,
        })

    return {
        "project": info,
        "activities": activities,
        "report_notes": proyek.get("report_notes") or {"conclusion": "", "recommendation": ""},
        "cpm": cpm,
        "pert": pert,
        "tabel_cpm": format_hasil_cpm(activities, cpm) if cpm else [],
        "jalur_kritis": format_jalur_kritis(cpm["jalur_kritis"], cpm["durasi_proyek"]) if cpm else [],
        "sensitivitas": sensitivitas,
        "scenarios": scenarios_out,
        "gantt_png": gantt_png,
        "time_unit": time_unit,
    }
