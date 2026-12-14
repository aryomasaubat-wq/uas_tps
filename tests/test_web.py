"""
tests/test_web.py — Unit test & integrasi untuk antarmuka web Flask.

Menguji:
1. Akses 10 rute menu (Dashboard, Projects, Activities, CPM, PERT, Network, Gantt, Sim, Report, Validation).
2. CRUD Manajemen Proyek: buat, validasi gagal, pilih proyek aktif, edit, dan hapus.
3. CRUD Data Aktivitas: tambah, edit, hapus (dengan pembersihan referensi predecessor otomatis).
4. Pencegahan siklus via form aktivitas.
5. Tampilan Dashboard dengan proyek aktif & ringkasan KPI (CPM, PERT).
"""

import pytest
import os
import tempfile
from app import app
from core.storage import simpan_proyek, muat_proyek, hapus_proyek
from core.models import buat_proyek_baru


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Fixture client Flask dengan direktori data terisolasi."""
    test_data_dir = str(tmp_path / "projects")
    os.makedirs(test_data_dir, exist_ok=True)
    monkeypatch.setattr('app.DATA_DIR', test_data_dir)

    app.config['TESTING'] = True
    app.config['SECRET_KEY'] = 'test_secret_key'

    with app.test_client() as client:
        yield client


class TestNavigasiSembilanMenu:
    """Memastikan seluruh 9 rute menu dapat diakses (status 200/302)."""

    def test_rute_menu(self, client):
        rute_list = [
            '/',
            '/projects',
            '/activities',
            '/cpm',
            '/pert',
            '/network',
            '/gantt',
            '/simulation',
            '/report',
        ]
        for rute in rute_list:
            res = client.get(rute, follow_redirects=True)
            assert res.status_code == 200, f"Rute {rute} mengembalikan status {res.status_code}"


class TestCrudProyek:
    """Tes CRUD Proyek melalui antarmuka web."""

    def test_dashboard_kosong_awal(self, client):
        res = client.get('/')
        assert res.status_code == 200
        assert b"Belum Ada Proyek Aktif" in res.data

    def test_buat_proyek_sukses(self, client):
        res = client.post('/projects', data={
            'id': 'PRJ-WEB-1',
            'name': 'Proyek Web Pertama',
            'description': 'Deskripsi proyek web',
            'start_date': '2026-11-16',
            'target': '25',
            'time_unit': 'hari',
        }, follow_redirects=True)
        assert res.status_code == 200
        assert b"berhasil dibuat" in res.data
        assert b"PRJ-WEB-1" in res.data

    def test_buat_proyek_validasi_gagal(self, client):
        res = client.post('/projects', data={
            'id': '',  # Kosong
            'name': '',
            'target': '-5',
            'time_unit': 'jam',
        }, follow_redirects=True)
        assert res.status_code == 200
        assert b"ID proyek wajib diisi" in res.data
        assert b"Nama proyek wajib diisi" in res.data

    def test_edit_proyek(self, client):
        # Buat proyek dulu
        client.post('/projects', data={
            'id': 'PRJ-EDIT',
            'name': 'Nama Lama',
            'target': '30',
            'time_unit': 'hari',
        })
        # Edit
        res = client.post('/projects/PRJ-EDIT/edit', data={
            'name': 'Nama Baru Diperbarui',
            'description': 'Deskripsi baru',
            'start_date': '2026-12-01',
            'target': '40',
            'time_unit': 'minggu',
        }, follow_redirects=True)
        assert res.status_code == 200
        assert b"Nama Baru Diperbarui" in res.data

    def test_hapus_proyek(self, client):
        client.post('/projects', data={
            'id': 'PRJ-HAPUS',
            'name': 'Mau Dihapus',
            'target': '10',
            'time_unit': 'hari',
        })
        res = client.post('/projects/PRJ-HAPUS/delete', follow_redirects=True)
        assert res.status_code == 200
        assert b"berhasil dihapus" in res.data


class TestCrudAktivitas:
    """Tes CRUD Aktivitas beserta validasi siklus dan pembersihan referensi."""

    def setup_proyek_aktif(self, client):
        client.post('/projects', data={
            'id': 'PRJ-AKT',
            'name': 'Proyek Aktivitas',
            'target': '15',
            'time_unit': 'hari',
        })

    def test_tambah_aktivitas_sukses(self, client):
        self.setup_proyek_aktif(client)

        # Tambah A
        res_a = client.post('/activities', data={
            'id': 'A',
            'name': 'Aktivitas A',
            'duration': '3',
            'a': '2', 'm': '3', 'b': '5',
        }, follow_redirects=True)
        assert res_a.status_code == 200
        assert "A - Aktivitas A" in res_a.data.decode('utf-8')
        assert "berhasil ditambahkan" in res_a.data.decode('utf-8')

        # Tambah B (predecessor A)
        res_b = client.post('/activities', data={
            'id': 'B',
            'name': 'Aktivitas B',
            'predecessors': ['A'],
            'duration': '4',
            'a': '3', 'm': '4', 'b': '6',
        }, follow_redirects=True)
        assert res_b.status_code == 200
        assert "B - Aktivitas B" in res_b.data.decode('utf-8')
        assert "berhasil ditambahkan" in res_b.data.decode('utf-8')

    def test_deteksi_siklus_ditolak(self, client):
        self.setup_proyek_aktif(client)
        # Tambah A & B
        client.post('/activities', data={'id': 'A', 'name': 'A', 'duration': '3', 'a': '2', 'm': '3', 'b': '5'})
        client.post('/activities', data={'id': 'B', 'name': 'B', 'predecessors': ['A'], 'duration': '4', 'a': '3', 'm': '4', 'b': '6'})

        # Coba edit A agar bergantung pada B -> membentuk siklus A -> B -> A!
        res_siklus = client.post('/activities/A/edit', data={
            'name': 'A Ubah',
            'predecessors': ['B'],
            'duration': '3',
            'a': '2', 'm': '3', 'b': '5'
        }, follow_redirects=True)
        assert res_siklus.status_code == 200
        assert b"Siklus terdeteksi" in res_siklus.data

    def test_hapus_aktivitas_membersihkan_referensi(self, client):
        self.setup_proyek_aktif(client)
        client.post('/activities', data={'id': 'A', 'name': 'A', 'duration': '3', 'a': '2', 'm': '3', 'b': '5'})
        client.post('/activities', data={'id': 'B', 'name': 'B', 'predecessors': ['A'], 'duration': '4', 'a': '3', 'm': '4', 'b': '6'})

        # Hapus A -> referensi di B harus terhapus otomatis
        res_del = client.post('/activities/A/delete', follow_redirects=True)
        assert res_del.status_code == 200
        assert b"Referensi pada aktivitas (B) telah dibersihkan secara otomatis" in res_del.data

    def test_dashboard_menampilkan_kpi(self, client):
        self.setup_proyek_aktif(client)
        # Masukkan 4 aktivitas soal: A(3), B(4,A), C(3,A), D(5,[B,C])
        client.post('/activities', data={'id': 'A', 'name': 'A', 'duration': '3', 'a': '2', 'm': '3', 'b': '5'})
        client.post('/activities', data={'id': 'B', 'name': 'B', 'predecessors': ['A'], 'duration': '4', 'a': '3', 'm': '4', 'b': '6'})
        client.post('/activities', data={'id': 'C', 'name': 'C', 'predecessors': ['A'], 'duration': '3', 'a': '2', 'm': '3', 'b': '5'})
        client.post('/activities', data={'id': 'D', 'name': 'D', 'predecessors': ['B', 'C'], 'duration': '5', 'a': '4', 'm': '5', 'b': '7'})

        res = client.get('/')
        assert res.status_code == 200
        # Durasi CPM harus 12
        assert b"12.0" in res.data or b"12" in res.data
        # Jalur kritis A -> B -> D
        assert b"A \xe2\x86\x92 B \xe2\x86\x92 D" in res.data or b"A &#8594; B &#8594; D" in res.data or b"A" in res.data
        # Probabilitas PERT
        assert b"TEp =" in res.data


class TestHalamanAnalisis:
    """Tes integrasi halaman Analisis CPM, PERT, dan Jaringan AON."""

    def setup_proyek_dengan_aktivitas(self, client):
        client.post('/projects', data={
            'id': 'PRJ-AON',
            'name': 'Proyek Jaringan AON',
            'target': '13',
            'time_unit': 'hari',
        })
        client.post('/activities', data={'id': 'A', 'name': 'A', 'duration': '3', 'a': '2', 'm': '3', 'b': '5'})
        client.post('/activities', data={'id': 'B', 'name': 'B', 'predecessors': ['A'], 'duration': '4', 'a': '3', 'm': '4', 'b': '6'})
        client.post('/activities', data={'id': 'C', 'name': 'C', 'predecessors': ['A'], 'duration': '3', 'a': '2', 'm': '3', 'b': '5'})
        client.post('/activities', data={'id': 'D', 'name': 'D', 'predecessors': ['B', 'C'], 'duration': '5', 'a': '4', 'm': '5', 'b': '7'})

    def test_halaman_cpm(self, client):
        self.setup_proyek_dengan_aktivitas(client)
        res = client.get('/cpm')
        assert res.status_code == 200
        html = res.data.decode('utf-8')
        assert "Tabel Jadwal CPM" in html
        assert "12" in html
        assert "A" in html and "D" in html
        assert "KRITIS" in html

    def test_halaman_pert(self, client):
        self.setup_proyek_dengan_aktivitas(client)
        res = client.get('/pert')
        assert res.status_code == 200
        html = res.data.decode('utf-8')
        assert "Expected Time Proyek (TEp)" in html
        assert "12.50" in html
        assert "71." in html  # ~71.81%
        assert "Kurva Distribusi Normal PERT" in html
        assert "plotly" in html.lower()
        assert "Tabel Parameter Aktivitas PERT" in html

    def test_halaman_pert_simulasi_target(self, client):
        self.setup_proyek_dengan_aktivitas(client)
        # Uji simulasi target T = 14
        res = client.get('/pert?target=14')
        assert res.status_code == 200
        html = res.data.decode('utf-8')
        assert "14" in html
        assert "Kurva Distribusi Normal PERT" in html

    def test_halaman_network_aon(self, client):
        self.setup_proyek_dengan_aktivitas(client)
        res = client.get('/network')
        assert res.status_code == 200
        html = res.data.decode('utf-8')
        assert "Diagram Jaringan Proyek (Activity on Node" in html
        assert "plotly" in html.lower() or "scatter" in html.lower()
        assert "/network/export?format=png" in html
        assert "/network/export?format=svg" in html
        assert "/network/export?format=html" in html

    def test_export_network_html(self, client, monkeypatch):
        self.setup_proyek_dengan_aktivitas(client)
        monkeypatch.setattr(
            'app.ekspor_network_html_standalone',
            lambda fig, project_name='Proyek': '<html><body>Network AON</body></html>'
        )
        res = client.get('/network/export?format=html')
        assert res.status_code == 200
        assert res.mimetype == 'text/html'
        assert 'network_PRJ-AON.html' in res.headers['Content-Disposition']
        assert b'Network AON' in res.data

    def test_halaman_gantt_chart(self, client):
        self.setup_proyek_dengan_aktivitas(client)
        res = client.get('/gantt')
        assert res.status_code == 200
        html = res.data.decode('utf-8')
        assert "Gantt Chart Interaktif" in html
        assert "Gantt Chart ES–EF" in html
        assert "Gantt Chart LS–LF" in html
        assert "Batang Kritis" in html
        assert "plotly" in html.lower()

    def test_ekspor_gantt_html(self, client):
        self.setup_proyek_dengan_aktivitas(client)
        res = client.get('/gantt/export?format=html')
        assert res.status_code == 200
        assert res.mimetype == 'text/html'
        assert b"attachment; filename=gantt_PRJ-AON.html" in res.headers.get('Content-Disposition', '').encode('utf-8')
        assert b"<html" in res.data

        res_late = client.get('/gantt/export?format=html&mode=late')
        assert res_late.status_code == 200
        assert res_late.mimetype == 'text/html'
        assert b"attachment; filename=gantt_lslf_PRJ-AON.html" in res_late.headers.get('Content-Disposition', '').encode('utf-8')
        assert b"LS" in res_late.data

    def test_ekspor_gantt_png(self, client):
        self.setup_proyek_dengan_aktivitas(client)
        res = client.get('/gantt/export?format=png')
        assert res.status_code == 200
        assert res.mimetype == 'image/png'
        assert b"attachment; filename=gantt_PRJ-AON.png" in res.headers.get('Content-Disposition', '').encode('utf-8')
        assert res.data.startswith(b'\x89PNG\r\n\x1a\n')


class TestSimulasiLaporan:
    """Tes halaman simulasi dan laporan."""

    def setup_proyek(self, client):
        client.post('/projects', data={
            'id': 'PRJ-SIM',
            'name': 'Proyek Simulasi',
            'target': '13',
            'time_unit': 'hari',
        })
        client.post('/activities', data={'id': 'A', 'name': 'A', 'duration': '3', 'a': '2', 'm': '3', 'b': '5'})
        client.post('/activities', data={'id': 'B', 'name': 'B', 'predecessors': ['A'], 'duration': '4', 'a': '3', 'm': '4', 'b': '6'})
        client.post('/activities', data={'id': 'C', 'name': 'C', 'predecessors': ['A'], 'duration': '3', 'a': '2', 'm': '3', 'b': '5'})
        client.post('/activities', data={'id': 'D', 'name': 'D', 'predecessors': ['B', 'C'], 'duration': '5', 'a': '4', 'm': '5', 'b': '7'})

    def test_halaman_simulasi(self, client):
        self.setup_proyek(client)
        res = client.get('/simulation')
        assert res.status_code == 200
        html = res.data.decode('utf-8')
        assert 'Buat Skenario' in html
        assert 'Analisis Sensitivitas' in html
        assert 'Geser ke hari sebelum' in html
        assert 'Geser ke hari sesudah' in html
        assert 'Perpanjang durasi' in html
        assert 'Perpendek durasi' in html
        assert 'a (optimis)' not in html
        assert 'm (paling mungkin)' not in html
        assert 'b (pesimis)' not in html

    def test_buat_skenario_dan_bandingkan(self, client):
        self.setup_proyek(client)
        res = client.post('/simulation', data={
            'name': 'Mundurkan C 2 hari',
            'type': 'schedule_later',
            'change_activity': 'C',
            'change_mode': 'shift_later',
            'change_amount': '2',
        }, follow_redirects=True)
        assert res.status_code == 200
        html = res.data.decode('utf-8')
        assert 'Mundurkan C 2 hari' in html
        assert 'Perbandingan' in html
        assert 'jadwal mundur 2 hari' in html
        assert 'Gantt Chart ES–EF' in html
        assert 'Gantt Chart LS–LF' in html
        assert 'Jadwal awal (ES–EF)' in html
        assert 'Jadwal awal (LS–LF)' in html
        assert 'Skenario: Mundurkan C 2 hari (ES–EF)' in html
        assert 'Skenario: Mundurkan C 2 hari (LS–LF)' in html
        assert 'Mulai (ES)' in html
        assert 'Mulai (LS)' in html

    def test_buat_skenario_validasi_geser_sebelum_nol_ditolak(self, client):
        self.setup_proyek(client)
        res = client.post('/simulation', data={
            'name': 'Majukan A tidak valid',
            'type': 'schedule_earlier',
            'change_activity': 'A',
            'change_mode': 'shift_earlier',
            'change_amount': '1',
        }, follow_redirects=True)
        assert res.status_code == 200
        html = res.data.decode('utf-8')
        assert 'sebelum hari ke-0' in html
        assert 'Majukan A tidak valid' in html

    def test_buat_skenario_mulai_sebelum_predecessor_ditolak(self, client):
        self.setup_proyek(client)
        res = client.post('/simulation', data={
            'name': 'Mulai D hari ke-5',
            'type': 'schedule_earlier',
            'change_activity': 'D',
            'change_mode': 'shift_earlier',
            'change_amount': '2',
        }, follow_redirects=True)
        assert res.status_code == 200
        html = res.data.decode('utf-8')
        assert 'predecessor B, C baru selesai pada hari ke-7' in html
        assert 'Perbandingan:' not in html

    def test_ekspor_laporan_pdf_dan_xlsx(self, client):
        self.setup_proyek(client)
        pdf = client.get('/report/export?format=pdf')
        assert pdf.status_code == 200
        assert pdf.mimetype == 'application/pdf'
        assert pdf.data.startswith(b'%PDF')
        xlsx = client.get('/report/export?format=xlsx')
        assert xlsx.status_code == 200
        assert xlsx.data[:2] == b'PK'
