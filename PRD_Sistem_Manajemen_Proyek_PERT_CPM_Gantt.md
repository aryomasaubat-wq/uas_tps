# PRD — Sistem Manajemen Proyek Berbasis PERT, CPM, dan Gantt Chart

UAS Teknik Pemodelan & Simulasi · Program Studi Teknologi Informasi · Universitas Timor
Versi 1.0 · 9 November 2026 · Batas pengumpulan: paling lambat minggu ke-2 Desember 2026

## 1. Ringkasan

Aplikasi web berbasis Flask untuk merencanakan, menganalisis, memvisualisasikan, dan mensimulasikan jadwal proyek dengan metode CPM (Critical Path Method), PERT (Program Evaluation and Review Technique), dan Gantt Chart. Pengguna memasukkan data proyek dan aktivitas beserta predecessor-nya. Sistem lalu menghitung ES, EF, LS, LF, slack, jalur kritis, durasi proyek, expected time, varians, dan probabilitas target. Hasilnya ditampilkan sebagai tabel, jaringan AON, dan Gantt Chart interaktif.

Fitur simulasi memungkinkan pengguna mengubah durasi aktivitas dalam skenario bernama. Sistem menghitung ulang seluruh hasil dan membandingkannya dengan jadwal awal.

### 1.1 Tujuan produk

- Memenuhi seluruh ketentuan soal UAS (Tahap 1–9, struktur menu, pengujian, dan validasi).
- Menghasilkan perhitungan otomatis yang konsisten dengan perhitungan manual.
- Menjadi alat bantu keputusan: pengguna dapat melihat dampak perubahan durasi terhadap jadwal dan jalur kritis.

### 1.2 Di luar lingkup

- Login dan multi-pengguna.
- Kalender, hari kerja, dan hari libur (skala waktu hanya angka relatif).
- Impor data dari CSV atau Excel.
- Deploy online dan Docker (aplikasi dijalankan lokal).
- Resource leveling, biaya proyek, dan crashing berbiaya.
- Hubungan ketergantungan selain Finish-to-Start (tidak ada SS, FF, SF, dan lag).

## 2. Keputusan Teknis

| Aspek | Keputusan |
|---|---|
| Bahasa dan framework | Python 3 + Flask, UI dengan HTML/CSS/JS (template Jinja2) |
| Penyimpanan | JSON, satu file per proyek di folder `data/projects/` |
| Perhitungan | Python murni (algoritma ditulis sendiri) + NetworkX untuk graf, deteksi siklus, dan layout |
| Visualisasi | Plotly (Gantt Chart dan jaringan AON) |
| Ekspor laporan | PDF dan Excel (.xlsx) |
| Ekspor Gantt Chart | PNG dan HTML interaktif |
| Tampilan | Sidebar kiri 9 menu, mode terang dan gelap |
| Skala waktu | Angka relatif (hari atau minggu ke-0, 1, 2, ...) |
| Tipe durasi | Durasi CPM bilangan bulat; a, m, b, dan TE PERT boleh desimal |
| Target PERT | Satu target, diambil dari target penyelesaian proyek |
| Simulasi | Skenario tersimpan di JSON proyek |
| Pengujian | pytest + halaman Validasi di aplikasi |
| Akses | Tanpa login |
| Menjalankan | Lokal: `python app.py` atau `flask run` |

Library pendukung yang diusulkan: `pandas` (tabel), `openpyxl` (Excel), `reportlab` (PDF), `kaleido` (ekspor gambar Plotly), `pytest`. Teknologi lain di luar daftar yang disarankan soal perlu persetujuan dosen.

## 3. Pengguna dan Skenario Utama

Pengguna: mahasiswa anggota kelompok (3–4 orang) dan dosen penguji yang menjalankan demo.

Skenario utama:

1. Membuat proyek baru, lalu mengisi 10–20 aktivitas dengan predecessor, durasi CPM, dan a, m, b.
2. Melihat tabel CPM, jalur kritis, jaringan AON, Gantt Chart, dan analisis PERT.
3. Membuat tiga skenario simulasi (nonkritis diperpanjang, kritis diperpanjang, kritis dipercepat), lalu membandingkannya dengan jadwal awal.
4. Memeriksa kecocokan hasil sistem dengan hitungan manual di halaman Validasi.
5. Mengekspor laporan PDF atau Excel dan gambar Gantt Chart.

## 4. Struktur Menu dan Halaman

| Menu | Isi utama |
|---|---|
| Dashboard | Ringkasan proyek aktif: jumlah aktivitas, durasi proyek, jumlah aktivitas kritis, jalur kritis, ringkasan probabilitas PERT |
| Manajemen Proyek | Daftar proyek; buat, ubah, hapus, pilih proyek aktif |
| Data Aktivitas | Form dan tabel aktivitas; pilih predecessor; validasi |
| Analisis CPM | Tabel ES, EF, LS, LF, slack, status kritis; durasi proyek |
| Analisis PERT | Tabel TE, varians, standar deviasi; jalur kritis PERT; TEp, σp, Z, probabilitas; interpretasi |
| Jaringan Proyek | Diagram AON dengan penanda aktivitas kritis |
| Gantt Chart | Gantt interaktif; tombol ekspor PNG dan HTML |
| Simulasi | Pembuatan skenario, hasil perhitungan ulang, perbandingan jadwal |
| Laporan | Pratinjau dan ekspor PDF atau Excel |
| Validasi | Input hasil manual dan perbandingan dengan hasil sistem |

Halaman Validasi adalah tambahan di luar sembilan menu minimal.

Sidebar menampilkan proyek aktif. Menu analisis yang membutuhkan data (CPM, PERT, Jaringan, Gantt, Simulasi, Laporan) menampilkan pesan arahan bila belum ada proyek atau aktivitas.

## 5. Kebutuhan Fungsional

### 5.1 Manajemen proyek (Tahap 1)

- **FR-01** Form proyek berisi ID proyek (unik), nama, deskripsi, tanggal mulai, target penyelesaian, dan satuan waktu (hari atau minggu).
- **FR-02** Validasi: ID dan nama wajib diisi; ID unik; target penyelesaian berupa angka positif dalam satuan waktu proyek; satuan hanya "hari" atau "minggu".
- **FR-03** Tanggal mulai disimpan sebagai informasi proyek. Jadwal tetap memakai angka relatif.
- **FR-04** Pengguna dapat membuat, mengubah, menghapus (dengan konfirmasi), dan memilih proyek aktif. Setiap proyek tersimpan di satu file JSON.
- **FR-05** Dashboard menampilkan informasi proyek aktif dan ringkasan hasil analisis.

### 5.2 Aktivitas dan predecessor (Tahap 2)

- **FR-06** Form aktivitas berisi ID unik, nama, predecessor (multi-pilih dari aktivitas yang ada), durasi CPM, serta a, m, b.
- **FR-07** Validasi input:
  - ID unik dan tidak kosong.
  - Durasi CPM bilangan bulat dan lebih besar dari 0 (durasi negatif ditolak; durasi 0 ditolak kecuali nanti disepakati untuk milestone).
  - a, m, b angka tidak negatif dengan syarat a ≤ m ≤ b.
  - Predecessor harus berupa ID yang ada dan tidak boleh sama dengan ID aktivitas itu sendiri.
- **FR-08** Pencegahan siklus: setiap simpan atau ubah ditolak bila graf menjadi siklik. Pesan error menampilkan rute siklusnya (misal A → B → C → A).
- **FR-09** Aktivitas tanpa predecessor dianggap aktivitas awal; aktivitas tanpa successor dianggap aktivitas akhir. Sistem mendukung lebih dari satu aktivitas awal atau akhir.
- **FR-10** Menghapus aktivitas yang menjadi predecessor aktivitas lain meminta konfirmasi, lalu referensinya dihapus dari aktivitas tersebut.
- **FR-11** Tabel aktivitas menampilkan semua kolom, dengan aksi ubah dan hapus.
- **FR-12** Jumlah aktivitas dibatasi 10–20 sebagai peringatan (bukan penghalang) agar sesuai ketentuan soal.

### 5.3 Perhitungan CPM (Tahap 3)

- **FR-13** Forward pass: ES = maksimum EF seluruh predecessor (ES = 0 untuk aktivitas awal); EF = ES + D.
- **FR-14** Backward pass: LF = minimum LS seluruh successor (LF = durasi proyek untuk aktivitas akhir); LS = LF − D.
- **FR-15** Slack = LS − ES (sama dengan LF − EF). Aktivitas dengan slack 0 adalah aktivitas kritis.
- **FR-16** Durasi proyek = maksimum EF seluruh aktivitas.
- **FR-17** Tabel hasil: ID, nama, durasi, ES, EF, LS, LF, slack, status kritis.

### 5.4 Perhitungan PERT (Tahap 4)

- **FR-18** Per aktivitas: TE = (a + 4m + b) / 6; varians = ((b − a) / 6)²; standar deviasi = √varians.
- **FR-19** Jalur kritis PERT ditentukan dengan menjalankan forward dan backward pass memakai TE sebagai durasi. Hasil ini terpisah dari jalur kritis CPM.
- **FR-20** TEp = durasi proyek hasil perhitungan dengan TE. Varians proyek = jumlah varians aktivitas pada jalur kritis PERT; σp = √varians proyek.
- **FR-21** Z = (T − TEp) / σp dengan T = target penyelesaian proyek. Probabilitas = Φ(Z) dari distribusi normal standar, dihitung dengan `math.erf`, tanpa tabel statistik.
- **FR-22** Bila σp = 0: probabilitas = 100% jika T ≥ TEp, selain itu 0%. Sistem menampilkan catatan khusus untuk kasus ini.
- **FR-23** Bila ada lebih dari satu jalur kritis PERT, varians proyek diambil dari jalur dengan varians terbesar (pendekatan konservatif). Semua jalur tetap ditampilkan dan pilihan ini dijelaskan di UI.
- **FR-24** Sistem membandingkan jalur kritis CPM dan PERT. Bila berbeda, halaman menampilkan kedua jalur dan penjelasan singkat penyebab (durasi CPM berbeda dari TE).
- **FR-25** Halaman PERT memuat teks interpretasi otomatis (misal "probabilitas selesai ≤ T adalah X%") serta asumsi dan keterbatasan: distribusi normal total durasi, aktivitas independen, hanya jalur kritis yang dihitung, dan jalur hampir-kritis diabaikan.

### 5.5 Jalur kritis dan jaringan (Tahap 5)

- **FR-26** Sistem menemukan semua jalur kritis, yaitu rantai aktivitas slack 0 dari aktivitas awal ke aktivitas akhir. Tiap jalur ditampilkan beserta durasinya.
- **FR-27** Pemeriksaan otomatis: durasi setiap jalur kritis harus sama dengan durasi proyek. Ketidaksesuaian ditampilkan sebagai error internal.
- **FR-28** Diagram AON (Plotly + layout NetworkX): aktivitas sebagai simpul berlabel ID dan durasi, ketergantungan sebagai panah, aktivitas kritis diberi warna dan penanda khusus. Hover menampilkan ES, EF, LS, LF, dan slack.

### 5.6 Gantt Chart (Tahap 6)

- **FR-29** Gantt Chart dibangun otomatis dari hasil CPM: Start = ES, Finish = EF, Durasi = EF − ES.
- **FR-30** Menampilkan nama aktivitas, waktu mulai, waktu selesai, durasi, urutan aktivitas (urutan topologis), skala waktu numerik, aktivitas paralel pada baris berbeda, dan pembeda warna aktivitas kritis. Ada legenda dan hover berisi detail.
- **FR-31** Gantt Chart diperbarui otomatis ketika data aktivitas atau skenario berubah. Tidak ada gambar statis.
- **FR-32** Ekspor Gantt Chart: PNG dan HTML interaktif.

### 5.7 Simulasi (Tahap 7)

- **FR-33** Pengguna membuat skenario dengan nama, tipe, dan daftar perubahan. Setiap perubahan berisi ID aktivitas, field (durasi CPM, a, m, atau b), nilai lama, dan nilai baru.
- **FR-34** Tipe skenario yang disediakan: (1) perpanjang aktivitas nonkritis, (2) perpanjang aktivitas kritis, (3) percepat aktivitas kritis, dan (4) kustom. Tipe hanya sebagai label dan template awal; sistem tidak membatasi isi perubahan.
- **FR-35** Skenario disimpan di JSON proyek (hanya daftar perubahan). Hasil dihitung ulang setiap skenario dibuka, sehingga selalu konsisten dengan data terbaru.
- **FR-36** Setiap perubahan memicu perhitungan ulang ES, EF, LS, LF, slack, jalur kritis, durasi proyek, dan Gantt Chart. Perubahan a, m, atau b juga memperbarui hasil PERT.
- **FR-37** Data dasar proyek tidak berubah oleh simulasi. Skenario dapat diubah, diduplikasi, dan dihapus.
- **FR-38** Minimal tiga skenario contoh (satu per jenis di atas) disiapkan untuk demo dan laporan.

### 5.8 Perbandingan jadwal (Tahap 8)

- **FR-39** Sistem membandingkan jadwal awal dan skenario: durasi proyek (selisih), jalur kritis (sebelum dan sesudah), jumlah aktivitas kritis, perubahan ES/EF per aktivitas, dan perubahan slack per aktivitas.
- **FR-40** Sistem menandai aktivitas yang berubah status (nonkritis menjadi kritis atau sebaliknya) dan menampilkan Gantt Chart awal dan skenario berdampingan.
- **FR-41** Analisis sensitivitas: untuk setiap aktivitas, sistem menghitung perubahan durasi proyek bila durasi aktivitas itu ditambah 1 satuan. Hasilnya diurutkan sebagai dasar menentukan aktivitas paling berpengaruh.
- **FR-42** Ringkasan otomatis berbentuk teks (misal "Durasi proyek bertambah 3 hari; aktivitas X menjadi kritis") untuk membantu analisis dan rekomendasi.

### 5.9 Laporan (Tahap 9)

- **FR-43** Ekspor PDF dan Excel berisi: informasi proyek, daftar aktivitas dan predecessor, hasil CPM, hasil PERT, jalur kritis, Gantt Chart, hasil simulasi, perbandingan jadwal, serta kesimpulan dan rekomendasi.
- **FR-44** Laporan selalu dibangun dari hasil analisis yang sedang dihitung saat itu (bukan data yang diketik ulang). Pengguna dapat memilih skenario mana yang dimasukkan.
- **FR-45** Kolom kesimpulan dan rekomendasi berupa teks yang dapat diedit pengguna sebelum ekspor.
- **FR-46** File Excel memiliki sheet terpisah: Proyek, Aktivitas, CPM, PERT, Jalur Kritis, Simulasi, Perbandingan.

### 5.10 Validasi (tambahan)

- **FR-47** Halaman Validasi menerima hasil hitungan manual per aktivitas (ES, EF, LS, LF, slack), durasi proyek, TEp, σp, dan Z.
- **FR-48** Sistem membandingkan input manual dengan hasil sistem. Toleransi default 0,01 dan dapat diubah. Hasilnya berupa tabel selisih dengan penanda cocok atau tidak cocok.
- **FR-49** Hasil validasi tersimpan di JSON proyek dan dapat dimasukkan ke laporan sebagai bukti pengujian.

## 6. Model Data

Satu proyek = satu file `data/projects/<project_id>.json`.

```json
{
  "project": {
    "id": "PRJ-001",
    "name": "...",
    "description": "...",
    "start_date": "2026-11-16",
    "target": 30,
    "time_unit": "hari"
  },
  "activities": [
    {
      "id": "A",
      "name": "Analisis kebutuhan",
      "predecessors": [],
      "duration": 3,
      "a": 2, "m": 3, "b": 5
    }
  ],
  "scenarios": [
    {
      "id": "S1",
      "name": "Skenario 1 - Nonkritis diperpanjang",
      "type": "noncritical_extend",
      "changes": [
        { "activity_id": "C", "field": "duration", "old": 3, "new": 5 }
      ]
    }
  ],
  "validations": [],
  "report_notes": { "conclusion": "", "recommendation": "" }
}
```

Aturan penyimpanan: tulis atomik (file sementara lalu rename) agar JSON tidak rusak bila aplikasi berhenti saat menyimpan. Nama file diambil dari ID proyek yang sudah disanitasi.

## 7. Spesifikasi Algoritma

### 7.1 Urutan topologis dan deteksi siklus

Gunakan algoritma Kahn (atau `networkx.is_directed_acyclic_graph`). Bila ada siklus, ambil rutenya dengan `networkx.find_cycle` untuk pesan error. Urutan topologis dipakai untuk forward pass, backward pass (urutan terbalik), dan urutan baris Gantt Chart.

### 7.2 CPM

```
fungsi hitung_cpm(aktivitas, durasi):
  untuk i menurut urutan topologis:
    ES[i] = max(EF[p] untuk p di predecessor[i]), atau 0 jika tidak ada
    EF[i] = ES[i] + durasi[i]
  D = max(EF)
  untuk i menurut urutan topologis terbalik:
    LF[i] = min(LS[s] untuk s di successor[i]), atau D jika tidak ada
    LS[i] = LF[i] - durasi[i]
    slack[i] = LS[i] - ES[i]
  kritis[i] = (|slack[i]| < epsilon)
```

Fungsi yang sama dipakai untuk CPM (durasi tetap), PERT (durasi = TE), dan setiap skenario simulasi, sehingga hasilnya konsisten. Epsilon = 1e-9 untuk membandingkan nilai desimal pada PERT.

### 7.3 Semua jalur kritis

Bentuk subgraf dari aktivitas kritis, lalu telusuri dengan DFS dari setiap aktivitas awal kritis ke setiap aktivitas akhir kritis. Hanya sisi dengan EF predecessor = ES successor yang valid. Jumlahkan durasi tiap jalur dan pastikan sama dengan durasi proyek (FR-27).

### 7.4 PERT

```
TE = (a + 4m + b) / 6
varians = ((b - a) / 6) ^ 2
sigma = sqrt(varians)
TEp, jalur_kritis_PERT = hitung_cpm(durasi = TE)
varians_proyek = jumlah varians aktivitas pada jalur kritis PERT
sigma_p = sqrt(varians_proyek)
Z = (T - TEp) / sigma_p
P = 0.5 * (1 + erf(Z / sqrt(2)))
```

### 7.5 Simulasi dan perbandingan

Salin data dasar, terapkan perubahan skenario pada salinan, jalankan CPM dan PERT, lalu bandingkan dengan hasil dasar per aktivitas dan per proyek. Data dasar tidak pernah dimodifikasi.

## 8. Antarmuka Server (Flask)

| Rute | Fungsi |
|---|---|
| `GET /` | Dashboard |
| `GET/POST /projects`, `POST /projects/<id>/select`, `DELETE /projects/<id>` | Manajemen proyek |
| `GET/POST /activities`, `PUT/DELETE /activities/<id>` | Data aktivitas |
| `GET /cpm` | Analisis CPM |
| `GET /pert` | Analisis PERT |
| `GET /network` | Jaringan proyek |
| `GET /gantt`, `GET /gantt/export?format=png\|html` | Gantt Chart dan ekspor |
| `GET/POST /simulation`, `PUT/DELETE /simulation/<id>`, `GET /simulation/<id>/compare` | Simulasi dan perbandingan |
| `GET /report`, `GET /report/export?format=pdf\|xlsx` | Laporan |
| `GET/POST /validation` | Validasi hasil manual |

Halaman yang berat visualisasi memakai endpoint JSON (misal `/api/gantt`) sehingga grafik dapat diperbarui tanpa memuat ulang seluruh halaman.

## 9. Kebutuhan Non-Fungsional

- **Kebenaran**: hasil sistem harus sama dengan hitungan manual dalam toleransi 0,01.
- **Kinerja**: analisis penuh untuk 20 aktivitas selesai di bawah 1 detik; halaman dimuat di bawah 2 detik pada laptop biasa.
- **Kemudahan pakai**: pesan error berbahasa Indonesia dan spesifik (menyebut ID aktivitas yang bermasalah); form menyimpan isian saat validasi gagal.
- **Tampilan**: responsif sampai lebar laptop 1280 px; mode terang dan gelap, pilihan tersimpan di browser; warna kritis dan nonkritis tetap terbedakan di kedua mode.
- **Keandalan**: penyimpanan atomik; JSON rusak atau tidak valid ditangani dengan pesan jelas, tidak membuat aplikasi crash.
- **Keterpeliharaan**: logika perhitungan terpisah dari Flask (modul `core/`) sehingga bisa diuji tanpa server; kode berkomentar sehingga setiap anggota dapat menjelaskannya.
- **Portabilitas**: berjalan di Windows, macOS, dan Linux dengan `pip install -r requirements.txt`.

## 10. Pengujian dan Validasi

### 10.1 Pengujian otomatis (pytest)

| Area | Kasus uji |
|---|---|
| Input proyek | Data valid tersimpan; ID duplikat ditolak; field kosong ditolak; target non-angka ditolak |
| Input aktivitas | Data valid; ID duplikat ditolak; durasi negatif ditolak; a > m atau m > b ditolak |
| Predecessor | ID tidak ada ditolak; self-reference ditolak; predecessor valid diterima |
| Siklus | A→B→A ditolak; siklus panjang ditolak; graf tanpa siklus diterima |
| CPM | Data contoh soal (A–D) menghasilkan tabel yang sama dengan contoh keluaran; multi aktivitas awal dan akhir; dua jalur kritis |
| PERT | TE, varians, σ pada nilai uji; Z dan probabilitas; kasus σp = 0; perbedaan jalur kritis CPM dan PERT |
| Jalur kritis | Durasi setiap jalur sama dengan durasi proyek |
| Gantt | Start = ES, Finish = EF, durasi = EF − ES; jumlah batang sama dengan jumlah aktivitas |
| Simulasi | Tiga skenario: nonkritis (durasi proyek tetap, slack berkurang), kritis diperpanjang (durasi proyek naik), kritis dipercepat (durasi turun atau jalur lain menjadi kritis); data dasar tidak berubah |
| Ekspor | File PDF dan Excel terbentuk, tidak kosong, dan isinya sesuai hasil analisis aktif |

Data contoh soal untuk uji CPM: A(3, -), B(4, A), C(3, A), D(5, B). Hasil yang diharapkan: A (0, 3, 0, 3, slack 0); B (3, 7, 3, 7, slack 0); C (3, 6, 4, 7, slack 1); D (7, 12, 7, 12, slack 0); durasi proyek 12.

### 10.2 Validasi dengan hasil manual

Hitungan manual studi kasus dikerjakan di kertas atau Excel. Hasilnya dimasukkan lewat halaman Validasi dan dibandingkan otomatis. Bila ada selisih, kelompok menjelaskan penyebabnya dan memperbaiki implementasi, lalu hasilnya didokumentasikan di laporan.

## 11. Struktur Proyek

```
pm-app/
  app.py                  # titik masuk Flask
  requirements.txt
  core/
    models.py             # struktur data, validasi
    cpm.py                # forward/backward pass, slack, jalur kritis
    pert.py               # TE, varians, Z, probabilitas
    simulation.py         # skenario dan perbandingan
    storage.py            # baca/tulis JSON atomik
  viz/
    gantt.py              # Plotly Gantt
    network.py            # Plotly AON + layout NetworkX
  reports/
    pdf_report.py
    excel_report.py
  templates/              # Jinja2 (base + 10 halaman)
  static/                 # CSS (tema terang/gelap), JS
  data/projects/          # 1 file JSON per proyek
  tests/                  # pytest
  docs/                   # dokumentasi penggunaan
```

## 12. Data Studi Kasus

Studi kasus akan diisi oleh kelompok (belum ditentukan di PRD ini). Syaratnya: 10–20 aktivitas, durasi dan predecessor jelas, berbeda dari kelompok lain, serta minimal satu aktivitas nonkritis dan satu jalur paralel agar ketiga skenario simulasi bermakna. Setiap aktivitas perlu durasi CPM dan estimasi a, m, b. Data akan dimasukkan sebagai proyek contoh bawaan untuk demo.

## 13. Rencana Kerja

Batas akhir: minggu ke-2 Desember 2026 (sekitar 4 minggu dari tanggal PRD ini).

| Minggu | Target |
|---|---|
| 1 (9–15 Nov) | Finalisasi studi kasus dan data; hitungan manual CPM dan PERT; kerangka Flask, penyimpanan JSON, Manajemen Proyek, Data Aktivitas dengan validasi dan deteksi siklus |
| 2 (16–22 Nov) | Modul CPM dan PERT, jalur kritis, tabel hasil; unit test inti |
| 3 (23–29 Nov) | Jaringan AON, Gantt Chart, Dashboard, tema terang/gelap |
| 4 (30 Nov–6 Des) | Simulasi, perbandingan, halaman Validasi, laporan PDF dan Excel |
| 5 (7–13 Des) | Pengujian akhir, laporan Bab I–V, dokumentasi, video demo, slide presentasi, pengumpulan |

Luaran yang dikumpulkan: aplikasi, source code (ZIP atau repository), laporan akhir PDF, data proyek, dokumentasi penggunaan, video demo, slide presentasi, dan bukti pengujian.

## 14. Pemetaan ke Rubrik Penilaian

| Komponen (bobot) | Dipenuhi oleh |
|---|---|
| Identifikasi masalah dan pemodelan (10%) | Studi kasus, model data, jaringan AON, Bab I dan III |
| Implementasi CPM (20%) | FR-13 sampai FR-17, FR-26, FR-27; `core/cpm.py` |
| Implementasi PERT (20%) | FR-18 sampai FR-25; `core/pert.py` |
| Aplikasi dan algoritma (15%) | Seluruh menu, validasi input, deteksi siklus, penyimpanan JSON |
| Gantt Chart (10%) | FR-29 sampai FR-32 |
| Pengujian, simulasi, analisis (10%) | Bagian 10, FR-33 sampai FR-42, FR-47 sampai FR-49 |
| Laporan dan dokumentasi (5%) | FR-43 sampai FR-46, struktur Bab I–V, dokumentasi penggunaan |
| Presentasi dan penguasaan materi (10%) | Kode berkomentar, logika terpisah di `core/`, tiap anggota memahami algoritma |

## 15. Risiko dan Hal yang Perlu Diputuskan

- **Ekspor PNG** memerlukan `kaleido`; instalasinya kadang bermasalah di beberapa sistem. Cadangan: render Gantt Chart dengan Matplotlib hanya untuk ekspor gambar ke PDF.
- **Beberapa jalur kritis PERT**: pilihan varians terbesar (FR-23) adalah keputusan desain. Kelompok perlu menjelaskannya saat presentasi.
- **Durasi 0**: saat ini ditolak. Bila studi kasus memakai milestone, aturan ini perlu dilonggarkan.
- **Target penyelesaian** harus dalam satuan yang sama dengan durasi (angka relatif). Perlu dipastikan saat studi kasus disusun.
- **Studi kasus** belum tersedia; fitur simulasi baru dapat diuji penuh setelah data final.
- **Persetujuan teknologi**: `reportlab`, `openpyxl`, `kaleido` di luar daftar yang disarankan soal. Sebaiknya dikonfirmasi ke dosen (atau memakai Matplotlib/Pandas sebagai alternatif yang sudah disarankan).
