"""Tes simulasi skenario, perbandingan jadwal, dan sensitivitas."""

import copy
from core.cpm import hitung_cpm
from core.simulation import (
    analisis_sensitivitas, bandingkan_jadwal, buat_skenario, duplikasi_skenario,
    format_perubahan, hitung_skenario, terapkan_perubahan, validasi_skenario,
)
from tests.test_cpm import DATA_SOAL


SC_NONKRITIS = {
    "id": "S1",
    "name": "Nonkritis diperpanjang",
    "type": "noncritical_extend",
    "changes": [{"activity_id": "C", "field": "duration", "old": 3, "new": 4}],
}
SC_KRITIS_PANJANG = {
    "id": "S2",
    "name": "Kritis diperpanjang",
    "type": "critical_extend",
    "changes": [{"activity_id": "B", "field": "duration", "old": 4, "new": 6}],
}
SC_KRITIS_CEPAT = {
    "id": "S3",
    "name": "Kritis dipercepat",
    "type": "critical_crash",
    "changes": [{"activity_id": "D", "field": "duration", "old": 5, "new": 3}],
}


class TestTerapkanPerubahan:
    def test_data_dasar_tidak_berubah(self):
        asli = copy.deepcopy(DATA_SOAL)
        snapshot = copy.deepcopy(asli)
        terapkan_perubahan(asli, SC_NONKRITIS["changes"])
        assert asli == snapshot

    def test_salinan_menerima_nilai_baru(self):
        hasil = terapkan_perubahan(DATA_SOAL, SC_NONKRITIS["changes"])
        c = next(a for a in hasil if a["id"] == "C")
        assert c["duration"] == 4
        c0 = next(a for a in DATA_SOAL if a["id"] == "C")
        assert c0["duration"] == 3


class TestTigaSkenario:
    def setup_method(self):
        self.awal = hitung_cpm(DATA_SOAL)

    def test_nonkritis_durasi_tetap_slack_berkurang(self):
        hasil = hitung_skenario(DATA_SOAL, SC_NONKRITIS, target=13)
        assert hasil["cpm"]["durasi_proyek"] == self.awal["durasi_proyek"] == 12
        slack_awal = self.awal["hasil"]["C"]["slack"]
        slack_baru = hasil["cpm"]["hasil"]["C"]["slack"]
        assert slack_baru < slack_awal
        assert DATA_SOAL[2]["duration"] == 3

    def test_kritis_diperpanjang_durasi_naik(self):
        hasil = hitung_skenario(DATA_SOAL, SC_KRITIS_PANJANG, target=13)
        assert hasil["cpm"]["durasi_proyek"] > self.awal["durasi_proyek"]
        assert hasil["cpm"]["durasi_proyek"] == 14
        assert DATA_SOAL[1]["duration"] == 4

    def test_kritis_dipercepat_durasi_turun(self):
        hasil = hitung_skenario(DATA_SOAL, SC_KRITIS_CEPAT, target=13)
        assert hasil["cpm"]["durasi_proyek"] < self.awal["durasi_proyek"]
        assert hasil["cpm"]["durasi_proyek"] == 10
        assert DATA_SOAL[3]["duration"] == 5


class TestPerbandinganDanSensitivitas:
    def test_ringkasan_dan_status(self):
        awal = hitung_cpm(DATA_SOAL)
        sken = hitung_skenario(DATA_SOAL, SC_NONKRITIS, target=13)
        band = bandingkan_jadwal(DATA_SOAL, awal, sken["cpm"], time_unit="hari")
        assert band["selisih_durasi"] == 0
        assert "ringkasan" in band and len(band["ringkasan"]) > 20
        row_c = next(r for r in band["per_aktivitas"] if r["id"] == "C")
        assert row_c["delta_slack"] < 0
        assert row_c["LS_awal"] == awal["hasil"]["C"]["LS"]
        assert row_c["LF_awal"] == awal["hasil"]["C"]["LF"]
        assert row_c["LS_baru"] == sken["cpm"]["hasil"]["C"]["LS"]
        assert row_c["LF_baru"] == sken["cpm"]["hasil"]["C"]["LF"]

    def test_sensitivitas_aktivitas_kritis_berdampak(self):
        hasil = analisis_sensitivitas(DATA_SOAL)
        by_id = {r["id"]: r for r in hasil}
        assert by_id["B"]["delta_durasi"] == 1
        assert by_id["C"]["delta_durasi"] == 0
        assert hasil[0]["delta_durasi"] >= hasil[-1]["delta_durasi"]


class TestValidasiSkenario:
    def test_nama_kosong_ditolak(self):
        err = validasi_skenario(
            {"name": "", "type": "custom", "changes": SC_NONKRITIS["changes"]},
            DATA_SOAL,
        )
        assert err

    def test_aktivitas_tidak_ada_ditolak(self):
        err = validasi_skenario(
            {
                "name": "X",
                "type": "custom",
                "changes": [{"activity_id": "Z", "field": "duration", "new": 2}],
            },
            DATA_SOAL,
        )
        assert any("tidak ditemukan" in e for e in err)

    def test_buat_dan_duplikasi(self):
        sc = buat_skenario(SC_NONKRITIS, DATA_SOAL)
        assert sc["changes"][0]["old"] == 3
        salinan = duplikasi_skenario(sc, "S9")
        assert salinan["id"] == "S9"
        assert "salinan" in salinan["name"]
        assert sc["id"] == "S1"


class TestPergeseranJadwalDanModeBaru:
    def test_geser_jadwal_maju_sebelum_predecessor_ditolak(self):
        data = {
            "id": "S10",
            "name": "Majukan B 2 hari",
            "type": "schedule_earlier",
            "changes": [{"activity_id": "B", "mode": "shift_earlier", "amount": 2}],
        }
        errors = validasi_skenario(data, DATA_SOAL)
        assert any("predecessor A baru selesai pada hari ke-3" in error for error in errors)
        sc = buat_skenario(data, DATA_SOAL)
        assert sc["changes"][0]["old"] == 3
        assert sc["changes"][0]["new"] == 1
        hasil = hitung_skenario(DATA_SOAL, sc, target=13)
        assert hasil["cpm"]["hasil"]["B"]["ES"] == 3.0
        assert hasil["cpm"]["hasil"]["B"]["EF"] == 7.0
        assert hasil["cpm"]["hasil"]["D"]["ES"] == 7.0
        assert hasil["cpm"]["durasi_proyek"] == 12.0

    def test_geser_jadwal_mundur_mengubah_jalur_kritis(self):
        data = {
            "id": "S11",
            "name": "Mundurkan C 2 hari",
            "type": "schedule_later",
            "changes": [{"activity_id": "C", "mode": "shift_later", "amount": 2}],
        }
        assert validasi_skenario(data, DATA_SOAL) == []
        sc = buat_skenario(data, DATA_SOAL)
        assert sc["changes"][0]["old"] == 3
        assert sc["changes"][0]["new"] == 5
        hasil = hitung_skenario(DATA_SOAL, sc, target=13)
        assert hasil["cpm"]["hasil"]["C"]["ES"] == 5.0
        assert hasil["cpm"]["hasil"]["C"]["EF"] == 8.0
        assert hasil["cpm"]["durasi_proyek"] == 13.0
        assert ["C", "D"] in hasil["cpm"]["jalur_kritis"]
        assert hasil["cpm"]["hasil"]["B"]["kritis"] is False

    def test_mulai_lebih_lambat_memberi_slack_ke_predecessor(self):
        activities = [
            {"id": "A", "predecessors": [], "duration": 3, "a": 3, "m": 3, "b": 3},
            {"id": "G", "predecessors": ["A"], "duration": 2, "a": 2, "m": 2, "b": 2},
            {"id": "H", "predecessors": ["G"], "duration": 4, "a": 4, "m": 4, "b": 4},
            {"id": "J", "predecessors": ["H"], "duration": 2, "a": 2, "m": 2, "b": 2},
            {"id": "K", "predecessors": ["H"], "duration": 1, "a": 1, "m": 1, "b": 1},
            {"id": "L", "predecessors": ["J", "K"], "duration": 3, "a": 3, "m": 3, "b": 3},
        ]
        data = {
            "id": "S15",
            "name": "Mulai H 2 hari lebih lambat",
            "type": "schedule_later",
            "changes": [{"activity_id": "H", "mode": "shift_later", "amount": 2}],
        }

        assert validasi_skenario(data, activities) == []
        scenario = buat_skenario(data, activities)
        hasil = hitung_skenario(activities, scenario, target=20)

        assert hasil["cpm"]["hasil"]["H"]["ES"] == 7.0
        assert hasil["cpm"]["hasil"]["G"]["slack"] == 2.0
        assert hasil["cpm"]["hasil"]["G"]["kritis"] is False
        assert hasil["cpm"]["hasil"]["J"]["ES"] == 11.0
        assert hasil["cpm"]["hasil"]["L"]["ES"] == 13.0

        legacy_scenario = {
            "id": "S16",
            "name": "Skenario lama",
            "changes": [{
                "activity_id": "H",
                "field": "schedule_shift",
                "mode": "shift_later",
                "amount": 2,
                "delta": 2,
                "old": 5,
                "new": 7,
            }],
        }
        legacy_result = hitung_skenario(activities, legacy_scenario, target=20)
        assert legacy_result["cpm"]["hasil"]["G"]["slack"] == 2.0
        assert legacy_result["cpm"]["hasil"]["J"]["ES"] == 11.0

    def test_perpanjang_dan_perpendek_durasi_mode(self):
        data = {
            "id": "S12",
            "name": "Perpanjang C & Perpendek D",
            "type": "custom",
            "changes": [
                {"activity_id": "C", "mode": "extend_duration", "amount": 2},
                {"activity_id": "D", "mode": "shorten_duration", "amount": 1},
            ],
        }
        assert validasi_skenario(data, DATA_SOAL) == []
        sc = buat_skenario(data, DATA_SOAL)
        hasil = hitung_skenario(DATA_SOAL, sc, target=13)
        assert hasil["cpm"]["hasil"]["C"]["EF"] == 8.0
        assert hasil["cpm"]["durasi_proyek"] == 12.0

    def test_kombinasi_geser_dan_durasi_pada_aktivitas_sama(self):
        data = {
            "id": "S13",
            "name": "Geser mundur & perpanjang C",
            "type": "custom",
            "changes": [
                {"activity_id": "C", "mode": "shift_later", "amount": 1},
                {"activity_id": "C", "mode": "extend_duration", "amount": 2},
            ],
        }
        assert validasi_skenario(data, DATA_SOAL) == []
        sc = buat_skenario(data, DATA_SOAL)
        hasil = hitung_skenario(DATA_SOAL, sc, target=13)
        assert hasil["cpm"]["hasil"]["C"]["ES"] == 4.0
        assert hasil["cpm"]["hasil"]["C"]["EF"] == 9.0
        assert hasil["cpm"]["durasi_proyek"] == 14.0

    def test_validasi_menolak_geser_sebelum_hari_nol(self):
        err_a = validasi_skenario(
            {
                "name": "Majukan A",
                "type": "schedule_earlier",
                "changes": [{"activity_id": "A", "mode": "shift_earlier", "amount": 1}],
            },
            DATA_SOAL,
        )
        assert any("sebelum hari ke-0" in e for e in err_a)

        err_c = validasi_skenario(
            {
                "name": "Majukan C terlalu jauh",
                "type": "schedule_earlier",
                "changes": [{"activity_id": "C", "mode": "shift_earlier", "amount": 4}],
            },
            DATA_SOAL,
        )
        assert any("sebelum hari ke-0" in e for e in err_c)

    def test_validasi_menolak_durasi_kurang_dari_satu_dan_angka_tidak_valid(self):
        err_dur = validasi_skenario(
            {
                "name": "Pendekkan C habis",
                "type": "duration_shorten",
                "changes": [{"activity_id": "C", "mode": "shorten_duration", "amount": 3}],
            },
            DATA_SOAL,
        )
        assert any("lebih besar dari 0" in e for e in err_dur)

        err_nol = validasi_skenario(
            {
                "name": "Nol",
                "type": "custom",
                "changes": [{"activity_id": "C", "mode": "shift_later", "amount": 0}],
            },
            DATA_SOAL,
        )
        assert err_nol

    def test_format_perubahan(self):
        sc = buat_skenario(
            {
                "id": "S14",
                "name": "Uji Format",
                "type": "custom",
                "changes": [
                    {"activity_id": "C", "mode": "shift_earlier", "amount": 2},
                    {"activity_id": "D", "mode": "shorten_duration", "amount": 1},
                ],
            },
            DATA_SOAL,
        )
        t0 = format_perubahan(sc["changes"][0], "hari")
        t1 = format_perubahan(sc["changes"][1], "hari")
        assert "jadwal maju 2 hari" in t0
        assert "durasi -1 hari" in t1
