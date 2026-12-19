# Tugas Besar Analisis Kompleksitas Algoritma (Topik 88)

**Perbandingan Efisiensi Algoritma Faktorial Iteratif dan Rekursif pada Penghitungan Susunan Jadwal Round-Robin (Dataset FIFA)**

Semester Ganjil 2026/2027 | Kelompok: OrangGanas

| Nama | NIM |
| --- | --- |
| Trestanteano | (lengkapi NIM) |
| Muhammad Farel Fairisha Fuad | 108072500086 |
| Arvin Fadhillah Faqih Aryaguna | 108072500186 |

---

## 1. Ringkasan Proyek

Proyek ini membandingkan dua cara menghitung **n!** dari sisi efisiensi waktu:

| Algoritma | Fungsi | Waktu | Ruang tambahan |
| --- | --- | --- | --- |
| Iteratif | `factorial_iterative(n)` | Θ(n) perkalian | O(1) |
| Rekursif | `factorial_recursive(n)` | Θ(n) perkalian | O(n) (call stack) |

**Studi kasus.** Pada turnamen single round-robin dengan n tim, n! adalah banyaknya cara menempatkan n tim pada n slot jadwal (misalnya dengan metode lingkaran). Angka ini **bukan** jumlah seluruh jadwal round-robin yang berbeda, karena sebagian penempatan menghasilkan jadwal yang sama. Jumlah tim berasal dari dataset **FIFA 17** (berkas `FIFA17_official_data.csv`, Kaggle): 17.560 pemain, 63 kolom, 632 klub, dan 160 negara.

**Catatan penting.** Python memakai bilangan bulat berpresisi tak terbatas, sehingga untuk n besar biaya satu perkalian ikut naik. Kedua algoritma tetap Θ(n) dalam jumlah perkalian, tetapi waktu nyata tumbuh lebih cepat dari linear. Pengujian menunjukkan eksponen pertumbuhan sekitar 1,78 (iteratif) dan 1,43 (rekursif) untuk n ≥ 200.

---

## 2. Struktur Proyek

```
.
├── app.py                 # Aplikasi web (Streamlit) untuk demo
├── algorithms.py          # Algoritma inti, pengukuran waktu, jadwal round-robin, unit test
├── preprocess.py          # Membersihkan dataset dan membuat ringkasan klub/negara
├── benchmark.py           # Eksperimen untuk laporan (CSV, grafik, ringkasan)
├── requirements.txt       # Daftar dependensi
├── data/                  # Tempat dataset (dibuat oleh pengguna)
│   ├── FIFA17_official_data.csv      # Dataset mentah dari Kaggle (diletakkan manual)
│   ├── clubs_summary.csv             # Dibuat preprocess.py
│   ├── nations_summary.csv           # Dibuat preprocess.py
│   └── dataset_stats.json            # Dibuat preprocess.py
└── output/                # Dibuat benchmark.py
    ├── benchmark_results.csv
    ├── grafik_skala_penuh.png
    ├── grafik_zoom_fifa.png
    ├── grafik_skala_log.png
    └── ringkasan_eksperimen.txt
```

---

## 3. Instalasi

Prasyarat: Python 3.10 atau lebih baru.

```bash
# 1. (Disarankan) buat virtual environment
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

# 2. Pasang dependensi
pip install -r requirements.txt
```

---

## 4. Menjalankan Proyek (urutan yang benar)

### Langkah 1. Siapkan dataset

1. Unduh dataset dari Kaggle: <https://www.kaggle.com/datasets/bryanb/fifa-player-stats-database>
2. Buat folder `data/` di dalam folder proyek.
3. Letakkan `FIFA17_official_data.csv` di dalam folder `data/`.

### Langkah 2. Prapemrosesan

```bash
python preprocess.py
```

Hasil: `clubs_summary.csv`, `nations_summary.csv`, dan `dataset_stats.json` di folder `data/`. Angka yang tercetak di terminal (jumlah klub dan negara) dipakai untuk Bab 1 laporan.

### Langkah 3. (Opsional) Uji kebenaran algoritma

```bash
python algorithms.py
```

Skrip ini membandingkan hasil iteratif, rekursif, dan `math.factorial` pada beberapa nilai n, serta menguji validasi input dan generator jadwal round-robin. Pesan `[SUKSES]` muncul bila semua uji lulus.

### Langkah 4. Eksperimen untuk laporan

```bash
python benchmark.py
```

Skrip mengukur 20 ukuran n (0 sampai 2000), masing-masing 25 trials (median), lalu menyimpan lima berkas di folder `output/`. Berkas-berkas itu menjadi sumber seluruh tabel dan grafik di laporan.

### Langkah 5. Jalankan aplikasi web

```bash
streamlit run app.py
```

Aplikasi terbuka di browser, biasanya di <http://localhost:8501>.

---

## 5. Panduan Demo Aplikasi Web

### Kelima fitur wajib dan lokasinya

| No | Fitur wajib | Lokasi di aplikasi |
| --- | --- | --- |
| 1 | Antarmuka utama | Halaman utama dengan ringkasan dataset dan tiga tab |
| 2 | Pilihan iteratif / rekursif | Sidebar, **Pilih Metode Algoritma**: Bandingkan Keduanya, Iteratif, atau Rekursif |
| 3 | Penentuan ukuran masukan | Tab 1: jumlah tim n. Tab 2: preset laporan atau daftar n kustom |
| 4 | Tabel perbandingan running time | Tab 2, dengan tombol **Unduh Tabel Benchmark (.csv)** |
| 5 | Grafik running time | Tab 2, dengan pilihan skala Linear/Log dan zoom n ≤ 32 |

### Isi tiga tab

- **Simulasi Tim FIFA & Jadwal:** pilih sumber tim (klub atau negara), minimal pemain per tim (default 11), dan jumlah tim n. Aplikasi menampilkan tim teratas, jumlah pertandingan n(n−1)/2, digit n!, waktu eksekusi kedua algoritma, dan pratinjau jadwal round-robin untuk n ≤ 12.
- **Benchmark & Grafik Running Time:** jalankan pengukuran untuk preset laporan atau daftar n sendiri, lalu lihat tabel dan grafik.
- **Ringkasan Teori & Analisis:** ringkasan kompleksitas dan analisis.

### Alur demo yang disarankan (sekitar 5 menit)

1. Tunjukkan ringkasan dataset (632 klub, 160 negara) sebagai asal jumlah tim.
2. Tab 1: pilih n = 8, lalu tunjukkan jumlah pertandingan, nilai 8!, dan pratinjau jadwal.
3. Tab 2: pilih **Bandingkan Keduanya**, jalankan preset laporan, lalu tunjukkan tabel dan grafik (ganti ke skala logaritmik).
4. Tunjukkan batas rekursi: pilih **Default Python (1000)** pada sidebar, jalankan dengan n sekitar 1000, lalu tunjukkan status `RecursionError`.
5. Jelaskan temuan utama (bagian 7) dan batasan pengujian (bagian 8).

### Batas yang perlu diketahui

- Daftar n kustom maksimal **5000**.
- Rekursif hanya diukur sampai n = **2500**. Di atas itu, kolom rekursif berstatus *Dilewati*.
- Pengaturan **Trials** di sidebar (default 30) berbeda dari `benchmark.py` (25). Angka di laporan harus berasal dari **satu sumber**, yaitu hasil `benchmark.py`.

---

## 6. Panduan Penulisan Laporan

Struktur laporan mengikuti deskripsi tugas besar:

| No | Bagian wajib | Isi dan sumber data |
| --- | --- | --- |
| 1 | Judul | Mencantumkan masalah dan algoritma yang dipilih |
| 2 | Nama anggota | Nama dan NIM seluruh anggota |
| 3 | Studi kasus | Konteks round-robin, n!, dan data dari `dataset_stats.json` (keluaran `preprocess.py`) |
| 4 | Deskripsi algoritma | Pseudocode dan kode `factorial_iterative` serta `factorial_recursive` dari `algorithms.py`, beserta analisis Θ(n) |
| 5 | Grafik running time | Tiga berkas `output/grafik_*.png`, dengan keterangan skala dan jumlah trials |
| 6 | Analisis perbandingan | Tabel dari `output/benchmark_results.csv`, rasio rekursif/iteratif, eksponen pertumbuhan, dan batas rekursi |
| 7 | Referensi | Buku, dokumentasi Python, dan dataset Kaggle |

Aturan agar laporan konsisten:

1. Seluruh tabel dan grafik berasal dari **satu kali** menjalankan `benchmark.py`. Jangan mencampur dengan angka dari aplikasi web.
2. Cantumkan spesifikasi perangkat (prosesor, RAM, sistem operasi, versi Python). Informasi ini tertulis di `output/ringkasan_eksperimen.txt`.
3. Jelaskan bahwa waktu rekursif **sudah termasuk pemeriksaan validitas masukan di setiap panggilan**. Versi iteratif memeriksa masukan hanya satu kali.
4. Tafsirkan n sangat kecil (n < 10) dengan hati-hati karena dekat resolusi timer.
5. Jelaskan perbedaan antara Θ(n) pada model operasi satuan dan pertumbuhan nyata akibat bilangan besar.
6. Setelah mengubah kode atau menjalankan ulang `benchmark.py`, perbarui semua tabel, grafik, dan kalimat analisis yang menyebut angka.

### Menyesuaikan rubrik penilaian

| Komponen rubrik | Bobot | Bukti di proyek |
| --- | --- | --- |
| Implementasi algoritma iteratif | 25% | `factorial_iterative`, lulus unit test |
| Implementasi algoritma rekursif | 25% | `factorial_recursive`, lulus unit test, penanganan `RecursionError` |
| Variasi ukuran input | 15% | 20 titik n (0 sampai 2000), kasus dasar n = 0 dan 1, serta skala FIFA nyata (4 sampai 632) |
| Grafik running time | 10% | Tiga grafik beresolusi 300 DPI (penuh, zoom, logaritmik) |
| Analisis perbandingan | 15% | Rasio per rentang n, eksponen pertumbuhan, dan batas rekursi |
| Kualitas presentasi | 10% | Laporan terstruktur dan demo web yang berjalan |

---

## 7. Temuan Utama (dari laporan)

- Jumlah perkalian kedua algoritma sama, yaitu n − 1, sehingga keduanya Θ(n).
- Rekursif lebih lambat daripada iteratif pada seluruh titik uji dengan n ≥ 4. Selisih terbesar sekitar 3 sampai 4 kali pada n menengah, dan mengecil menjadi 1,44 kali pada n = 2000.
- Selisih berasal dari overhead pemanggilan fungsi dan pemeriksaan validitas masukan di setiap panggilan rekursif. Kontribusi masing-masing tidak diukur terpisah.
- Pada n besar, waktu didominasi perkalian bilangan besar sehingga kedua algoritma makin dekat.
- Dengan batas rekursi bawaan Python (1000), versi rekursif gagal sekitar n = 997.
- Untuk skala jadwal nyata (4 sampai 32 tim), keduanya selesai dalam hitungan mikrodetik sehingga selisihnya tidak terasa.

---

## 8. Keterbatasan

- Pengukuran dilakukan pada satu perangkat dan satu versi Python. Angka mutlak akan berbeda di perangkat lain, tetapi pola pertumbuhannya serupa.
- Titik uji n sangat kecil dipengaruhi gangguan sistem dan resolusi timer.
- n! menghitung penempatan tim pada slot, bukan seluruh jadwal round-robin yang berbeda.
- Ukuran masukan maksimal pada benchmark adalah 2000.
- Dataset tidak memiliki kolom liga, sehingga skenario 4, 10, 18, 20, dan 24 tim dipilih sebagai contoh ukuran liga atau grup.

---

## 9. Pemecahan Masalah

| Masalah | Penyebab dan solusi |
| --- | --- |
| `Folder dataset tidak ditemukan` | Buat folder `data/` di dalam folder proyek |
| `Belum ada file CSV dataset` | Letakkan `FIFA17_official_data.csv` di `data/` |
| Aplikasi meminta menjalankan prapemrosesan | Jalankan `python preprocess.py` terlebih dahulu |
| `ModuleNotFoundError` | Aktifkan virtual environment, lalu jalankan `pip install -r requirements.txt` |
| Kolom rekursif berstatus *Dilewati* | n lebih besar dari 2500. Gunakan n yang lebih kecil |
| Status `RecursionError` | Batas rekursi Python terlampaui. Pilih batas **Aman (5000)** di sidebar |
| Angka berbeda tiap kali dijalankan | Hal wajar pada pengukuran waktu. Tutup aplikasi lain dan pasang charger, lalu gunakan satu hasil untuk laporan |

---

## 10. Membuat Aplikasi Dapat Dibuka Online (opsional)

Untuk demo tanpa menjalankan di laptop, aplikasi dapat dipasang di **Streamlit Community Cloud**:

1. Unggah proyek ke repositori GitHub: `app.py`, `algorithms.py`, `requirements.txt`, dan folder `data/` berisi `clubs_summary.csv`, `nations_summary.csv`, dan `dataset_stats.json`.
2. Buka <https://share.streamlit.io>, pilih repositori tersebut, lalu pilih `app.py` sebagai berkas utama.

Berkas CSV mentah tidak wajib diunggah karena aplikasi hanya membaca berkas ringkasan.

---

## 11. Referensi

- Cormen, T. H., Leiserson, C. E., Rivest, R. L., dan Stein, C. (2022). *Introduction to Algorithms* (edisi ke-4). MIT Press.
- Levitin, A. (2012). *Introduction to the Design and Analysis of Algorithms* (edisi ke-3). Pearson.
- Python Software Foundation. (2026). `sys.setrecursionlimit`. Dalam *Python Documentation*. <https://docs.python.org/3/library/sys.html#sys.setrecursionlimit>
- Python Software Foundation. (2026). `time.perf_counter_ns`. Dalam *Python Documentation*. <https://docs.python.org/3/library/time.html#time.perf_counter_ns>
- Bryanb. (t.t.). *FIFA Player Stats Database* [Dataset]. Kaggle. <https://www.kaggle.com/datasets/bryanb/fifa-player-stats-database>
