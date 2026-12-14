# Sistem Manajemen Proyek — PERT, CPM, dan Gantt Chart

UAS Teknik Pemodelan & Simulasi · Universitas Timor · 2026

## Deskripsi

Aplikasi web berbasis Flask untuk merencanakan, menganalisis, memvisualisasikan,
dan mensimulasikan jadwal proyek dengan metode **CPM** (Critical Path Method),
**PERT** (Program Evaluation and Review Technique), dan **Gantt Chart**.

## Fitur Utama

- Manajemen proyek dan aktivitas dengan validasi lengkap
- Perhitungan CPM: forward/backward pass, slack, jalur kritis
- Perhitungan PERT: TE, varians, Z, probabilitas penyelesaian
- Jaringan AON interaktif (Plotly + NetworkX)
- Gantt Chart interaktif dengan ekspor PNG dan HTML
- Simulasi skenario dan perbandingan jadwal
- Laporan PDF dan Excel
- Mode terang dan gelap

## Struktur Folder

```
├── app.py                  # Titik masuk Flask
├── requirements.txt        # Daftar library
├── pytest.ini              # Konfigurasi pytest
├── core/                   # Logika perhitungan (terpisah dari Flask)
│   ├── models.py           # Struktur data dan validasi
│   ├── cpm.py              # Algoritma CPM
│   ├── pert.py             # Algoritma PERT
│   ├── simulation.py       # Simulasi skenario
│   └── storage.py          # Baca/tulis JSON atomik
├── viz/                    # Visualisasi
│   ├── gantt.py            # Plotly Gantt Chart
│   └── network.py          # Plotly AON + NetworkX
├── reports/                # Ekspor laporan
│   ├── pdf_report.py       # PDF (reportlab)
│   └── excel_report.py     # Excel (openpyxl)
├── templates/              # Template Jinja2
├── static/                 # CSS, JS
│   ├── css/style.css
│   └── js/main.js
├── data/projects/          # 1 file JSON per proyek
├── tests/                  # Pengujian pytest
└── docs/                   # Dokumentasi
```

## Cara Menjalankan

```bash
# 1. Install dependensi
pip install -r requirements.txt

# 2. Jalankan aplikasi
python app.py

# 3. Buka di browser
# http://localhost:5000

# 4. Jalankan tes
pytest
```

## Teknologi

| Komponen      | Teknologi             |
| ------------- | --------------------- |
| Backend       | Python 3 + Flask      |
| Frontend      | Jinja2, HTML, CSS, JS |
| Visualisasi   | Plotly                |
| Graf          | NetworkX              |
| Data          | pandas, JSON          |
| Laporan PDF   | reportlab             |
| Laporan Excel | openpyxl              |
| Ekspor gambar | kaleido               |
| Pengujian     | pytest                |
