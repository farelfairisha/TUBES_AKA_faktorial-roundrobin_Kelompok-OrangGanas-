# Analisis Kompleksitas Algoritma: Faktorial Iteratif vs Rekursif untuk Penjadwalan Single Round-Robin (Dataset FIFA)

Aplikasi web (Streamlit) untuk membandingkan *running time* algoritma faktorial **iteratif** dan **rekursif** pada studi kasus penjadwalan turnamen single round-robin berbasis dataset FIFA. Dibuat untuk Tugas Besar Analisis Kompleksitas Algoritma (Semester Ganjil 2026/2027, Topik 88) oleh Kelompok OrangGanas.

## Studi Kasus

Pada turnamen single round-robin dengan `n` tim, setiap tim bertemu satu kali dengan tiap tim lain, sehingga total pertandingan adalah `M = n(n-1)/2`. Sebelum jadwal disusun, `n` tim ditempatkan ke dalam `n` slot awal (seeding). Banyaknya kemungkinan penempatan tersebut adalah `n!`. Contoh: 4 tim menghasilkan `4! = 24` susunan, sedangkan 20 tim menghasilkan `20! = 2.432.902.008.176.640.000`.

Dataset yang dipakai adalah `FIFA17_official_data.csv` (Kaggle oleh bryanb) dengan 17.560 baris pemain dan 63 kolom. Setelah pembersihan diperoleh **632 klub** dan **160 negara** unik. Dataset menjadi acuan skala `n` dan sumber nama tim untuk pratinjau jadwal, sedangkan perhitungan `n!` sendiri tidak memakai isi dataset.

## Fitur

- **Antarmuka utama**: ringkasan dataset FIFA dan tiga tab (simulasi tim, benchmark, teori).
- **Pilihan algoritma**: `Iteratif`, `Rekursif`, atau `Bandingkan Keduanya`.
- **Input ukuran `n`**: jumlah tim pada tab simulasi, serta preset atau daftar `n` kustom pada tab benchmark (0 sampai 5000).
- **Tabel perbandingan**: running time iteratif dan rekursif beserta rasio rekursif/iteratif, dengan tombol unduh CSV.
- **Grafik running time interaktif**: skala linear atau logaritmik, dan zoom pada `n` ≤ 32.
- **Pratinjau jadwal round-robin** (metode lingkaran) untuk `n` ≤ 12, serta penanda `RecursionError` saat rekursi terlalu dalam.

## Metode Pengukuran

- **Perangkat**: Windows 11, prosesor Intel64 Family 6 Model 140, Python 3.13.17.
- **Timer**: `time.perf_counter_ns()`.
- **Ukuran masukan**: 20 titik, yaitu 0, 1, 2, 4, 8, 12, 16, 20, 24, 32, 64, 100, 150, 200, 300, 500, 750, 1000, 1500, 2000.
- **Batch**: 25 batch per titik `n`; tiap batch menjalankan fungsi berulang kali (500x untuk `n` ≤ 32, hingga 5x untuk `n` > 1000). Nilai yang dilaporkan adalah median per panggilan.
- **Pengendalian gangguan**: warm-up sebelum pengukuran dan garbage collector dimatikan sementara.
- **Batas rekursi**: default 1000, dinaikkan menjadi 5000 untuk pengujian `n` ≥ 1000.
- `math.factorial()` tidak dipakai pada kedua algoritma, hanya pada uji kebenaran.

## Ringkasan Hasil

| Algoritma | Waktu (model RAM) | Memori tambahan |
|-----------|-------------------|-----------------|
| Faktorial iteratif | Θ(n) | O(1) |
| Faktorial rekursif | Θ(n) | O(n) |

| Rentang `n` | Rata-rata rasio rekursif/iteratif |
|-------------|-----------------------------------|
| 0 sampai 3 | 0,51x (kurang andal, dekat resolusi timer) |
| 4 sampai 32 | 3,05x |
| 33 sampai 300 | 3,33x |
| di atas 300 | 1,98x |

- Rekursif lebih lambat pada seluruh 17 titik uji dengan `n` ≥ 4. Pada `n` = 20 waktunya 1,524 µs (iteratif) berbanding 5,573 µs (rekursif), dan pada `n` = 2000 menjadi 1.213,740 µs berbanding 1.747,160 µs (rasio 1,44x).
- Selisih berasal dari overhead pemanggilan fungsi dan pemeriksaan validitas masukan di setiap panggilan rekursif. Kontribusi masing-masing tidak diukur terpisah.
- Eksponen pertumbuhan empiris (`n` ≥ 200) adalah 1,78 untuk iteratif dan 1,43 untuk rekursif. Nilai ini di atas 1 karena biaya perkalian *big integer* ikut membesar (Θ(n² log n) pada model biaya bit).
- Rekursif mengalami `RecursionError` pada `n` = 997 dengan batas default Python; iteratif tidak dibatasi stack.
- Untuk jumlah tim pada kompetisi nyata (sampai puluhan tim), keduanya selesai dalam hitungan mikrodetik.

## Struktur File

- `app.py` — aplikasi web Streamlit.
- `algorithms.py` — algoritma iteratif dan rekursif, pengukuran waktu, generator jadwal, dan unit test.
- `preprocess.py` — pembersihan dataset dan pembuatan ringkasan klub dan negara.
- `benchmark.py` — eksperimen untuk laporan (CSV, tiga grafik, ringkasan).
- `requirements.txt` — daftar dependensi.
- `data/` — tempat `FIFA17_official_data.csv` serta berkas hasil `preprocess.py` (`clubs_summary.csv`, `nations_summary.csv`, `dataset_stats.json`).
- `output/` — hasil `benchmark.py` (`benchmark_results.csv`, `grafik_skala_penuh.png`, `grafik_zoom_fifa.png`, `grafik_skala_log.png`, `ringkasan_eksperimen.txt`).
- `Laporan_Tugas_Besar_AKA_Faktorial_Iteratif_vs_Rekursif_Round-Robin_FIFA.docx` — laporan lengkap.

## Cara Menjalankan Secara Lokal

Prasyarat: Python 3.10 atau lebih baru.

1. Unduh atau *clone* repositori:
   ```bash
   git clone https://github.com/<username>/<nama-repositori>.git
   cd <nama-repositori>
   ```
2. Pasang dependensi (disarankan memakai *virtual environment*):
   ```bash
   pip install -r requirements.txt
   ```
3. Unduh dataset dari [Kaggle](https://www.kaggle.com/datasets/bryanb/fifa-player-stats-database), buat folder `data/`, lalu letakkan `FIFA17_official_data.csv` di dalamnya.
4. Jalankan prapemrosesan satu kali:
   ```bash
   python preprocess.py
   ```
5. Jalankan aplikasi:
   ```bash
   streamlit run app.py
   ```
   Lalu buka `http://localhost:8501` di peramban.

Untuk mengulang eksperimen laporan, jalankan `python benchmark.py`. Untuk menguji kebenaran algoritma, jalankan `python algorithms.py`.

> Angka waktu mutlak bergantung pada komputer dan versi Python. Pola pertumbuhan dan perbandingan relatifnya diharapkan serupa.

## Anggota Kelompok (OrangGanas)

| NIM | Nama |
|-----|------|
| 108072500083 | Treastanteano Richard Zylgwyn Feehely |
| 108072500086 | Muhammad Farel Fairisha Fuad |
| 108072500186 | Arvin Fadhillah Faqih Aryaguna |

## Referensi

- Bryanb. (t.t.). [FIFA Player Stats Database](https://www.kaggle.com/datasets/bryanb/fifa-player-stats-database) [Data set]. Kaggle. Berkas `FIFA17_official_data.csv`, diunduh Desember 2026.
- Materi kuliah Analisis Kompleksitas Algoritma, Semester Ganjil 2026/2027, S1 Informatika Telkom University Surabaya.