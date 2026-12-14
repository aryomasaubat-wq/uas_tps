# Dokumentasi Penggunaan

Sistem Manajemen Proyek berbasis PERT, CPM, dan Gantt Chart
UAS Teknik Pemodelan & Simulasi · Universitas Timor · 2026

## Menjalankan aplikasi

```bash
pip install -r requirements.txt
python app.py
```

Buka `http://localhost:5000`. Tidak ada login. Semua data tersimpan sebagai file JSON di `data/projects/`.

Jalankan pengujian:

```bash
pytest
```

## Alur kerja singkat

1. **Manajemen Proyek** — buat proyek (ID unik, nama, target penyelesaian, satuan hari/minggu). Proyek yang baru dibuat langsung menjadi proyek aktif (ditampilkan di sidebar).
2. **Data Aktivitas** — isi 10–20 aktivitas: ID, nama, predecessor, durasi CPM (bilangan bulat > 0), serta a, m, b dengan syarat a ≤ m ≤ b. Siklus ketergantungan ditolak.
3. **Dashboard / CPM / PERT** — lihat durasi proyek, slack, jalur kritis, TEp, Z, dan probabilitas target.
4. **Jaringan Proyek** — diagram AON dengan unduhan PNG, SVG, atau HTML interaktif. **Gantt Chart** — batang dari ES ke EF; ekspor PNG atau HTML.
5. **Simulasi** — geser waktu mulai atau ubah durasi aktivitas. Perubahan waktu mulai menghitung ulang slack predecessor dan jadwal penerus dengan tetap menghormati dependensi. Data dasar tidak berubah. Bandingkan Gantt awal vs skenario.
6. **Laporan** — tulis kesimpulan/rekomendasi, pilih skenario, unduh PDF atau Excel.

## Menu

| Menu             | Kegunaan                                         |
| ---------------- | ------------------------------------------------ |
| Dashboard        | Ringkasan KPI proyek aktif                       |
| Manajemen Proyek | Buat, ubah, hapus, pilih proyek aktif            |
| Data Aktivitas   | CRUD aktivitas dan predecessor                   |
| Analisis CPM     | Tabel ES, EF, LS, LF, slack, jalur kritis        |
| Analisis PERT    | TE, varians, Z, probabilitas, perbandingan jalur |
| Jaringan Proyek  | Diagram AON interaktif                           |
| Gantt Chart      | Jadwal batang + ekspor                           |
| Simulasi         | Skenario, perbandingan, sensitivitas (+1 satuan) |
| Laporan          | Pratinjau + ekspor PDF/Excel                     |

Ganti tema terang/gelap dari tombol di bawah sidebar. Pilihan tersimpan di browser.

## Simulasi

Tipe skenario (nonkritis diperpanjang, kritis diperpanjang, kritis dipercepat, kustom) hanya label. Isi perubahan bebas, asalkan durasi tetap bilangan bulat > 0 dan a ≤ m ≤ b tetap berlaku setelah perubahan.

Proyek contoh `PP-01` sudah berisi tiga skenario:

- **S1** — H dari 3 menjadi 4 (memakai slack; durasi proyek tetap)
- **S2** — J dari 4 menjadi 6 (jalur kritis memanjang)
- **S3** — J dari 4 menjadi 2 (jalur kritis dipercepat)

## Laporan Excel

Sheet: Proyek, Aktivitas, CPM, PERT, Jalur Kritis, Simulasi, Perbandingan.

PDF berisi bagian yang sama plus gambar Gantt bila ekspor PNG berhasil.

## Catatan

- Skala waktu bersifat relatif (hari/minggu ke-0, 1, 2, ...), bukan kalender kerja.
- Hubungan ketergantungan hanya Finish-to-Start tanpa lag.
- Bila ada beberapa jalur kritis PERT, varians proyek diambil dari jalur dengan varians terbesar.
