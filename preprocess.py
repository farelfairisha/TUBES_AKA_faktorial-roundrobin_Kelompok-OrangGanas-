"""
Skrip Prapemrosesan Dataset FIFA (Tugas Besar AKA - Topik 88)
=============================================================
Fungsi utama:
1. Mendeteksi secara otomatis file CSV mentah dataset FIFA di folder `data/`.
2. Membersihkan data kosong pada kolom `Club`, `Overall`, dan `Nationality` (jika tersedia).
3. Menghitung jumlah pemain serta rata-rata rating `Overall` per klub dan per negara.
4. Menyimpan hasil ringkasan ke:
   - `data/clubs_summary.csv`
   - `data/nations_summary.csv` (jika kolom `Nationality` tersedia)
   - `data/dataset_stats.json` (untuk ringkasan dataset pada aplikasi & Bab 3 laporan)
"""

import json
import sys
from pathlib import Path
from typing import Optional

import pandas as pd

# Menentukan lokasi folder proyek relatif terhadap posisi file script ini
# agar script tetap aman dijalankan dari direktori terminal mana pun.
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

# Daftar nama file keluaran yang akan diabaikan saat mencari CSV mentah.
GENERATED_FILES = {
    "clubs_summary.csv",
    "nations_summary.csv",
    "dataset_stats.json",
}

# Urutan encoding yang dicoba saat membaca file CSV Kaggle.
CSV_ENCODINGS = ("utf-8-sig", "utf-8", "latin-1")


def find_raw_csv(data_dir: Path) -> Path:
    """
    Mencari file CSV mentah dataset FIFA di dalam folder `data/`.
    Mendukung pencarian ke subfolder bersarang (mis. `data/data/...`).
    Prioritas:
    1. File yang mengandung kata 'fifa23' (tidak sensitif huruf besar/kecil).
    2. File yang mengandung kata 'fifa'.
    3. File CSV terbaru berdasarkan waktu modifikasi.
    """
    if not data_dir.exists():
        raise FileNotFoundError(
            f"Folder dataset tidak ditemukan: {data_dir}. "
            "Pastikan folder 'data' sudah dibuat di dalam folder proyek."
        )

    # Menggunakan rglob("*") agar tetap menemukan file CSV meski berada di subfolder.
    candidates = [
        path
        for path in data_dir.rglob("*")
        if path.is_file()
        and path.suffix.lower() == ".csv"
        and path.name.lower() not in GENERATED_FILES
    ]

    if not candidates:
        raise FileNotFoundError(
            f"Belum ada file CSV dataset di dalam folder: {data_dir}\n"
            "Pindahkan file CSV hasil unduhan Kaggle (misalnya FIFA23_official_data.csv) "
            "ke folder tersebut terlebih dahulu."
        )

    # Memberi skor prioritas agar file FIFA23 terpilih otomatis jika ada beberapa CSV.
    def priority_key(path: Path) -> tuple[int, float]:
        name_lower = path.name.lower()
        if "fifa23" in name_lower:
            rank = 3
        elif "fifa" in name_lower:
            rank = 2
        else:
            rank = 1
        return (rank, path.stat().st_mtime)

    selected = max(candidates, key=priority_key)
    if len(candidates) > 1:
        other_names = ", ".join(p.name for p in candidates if p != selected)
        print(f"[INFO] Ditemukan lebih dari satu CSV. Memakai: {selected.name}")
        print(f"[INFO] File lain yang dilewati: {other_names}")

    return selected


def load_dataset(csv_path: Path) -> pd.DataFrame:
    """
    Membaca file CSV menggunakan beberapa opsi encoding secara berurutan
    sehingga aman terhadap karakter aksen pada nama pemain/klub Eropa & Amerika Latin.
    """
    last_error: Optional[Exception] = None

    for encoding in CSV_ENCODINGS:
        try:
            df = pd.read_csv(csv_path, encoding=encoding, low_memory=False)
            # Merapikan spasi berlebih di awal/akhir nama kolom (jika ada).
            df.columns = [str(col).strip() for col in df.columns]
            return df
        except UnicodeDecodeError as err:
            last_error = err
            continue

    raise ValueError(
        f"Gagal membaca '{csv_path.name}' karena masalah encoding karakter. "
        f"Detail terakhir: {last_error}"
    )


def build_entity_summary(
    df: pd.DataFrame,
    group_col: str,
    output_path: Path,
) -> pd.DataFrame:
    """
    Mengelompokkan pemain berdasarkan kolom entitas (`Club` atau `Nationality`),
    menghitung jumlah pemain serta rata-rata nilai `Overall`, lalu mengurutkan
    dari rating tertinggi ke terendah dan menyimpannya sebagai CSV.
    """
    # Salin hanya kolom yang dibutuhkan untuk efisiensi memori & menghindari SettingWithCopy.
    valid_df = df[[group_col, "Overall"]].dropna(subset=[group_col, "Overall"]).copy()

    # Konversi ke string bersih lalu buang baris kosong atau string representasi null.
    valid_df[group_col] = valid_df[group_col].astype(str).str.strip()
    valid_df = valid_df[
        ~valid_df[group_col].str.lower().isin(["", "nan", "none", "null"])
    ]

    if valid_df.empty:
        raise ValueError(
            f"Tidak ada baris valid untuk kolom '{group_col}' setelah pembersihan data."
        )

    # Agregasi per entitas tim: jumlah pemain dan rata-rata rating skuad.
    summary = (
        valid_df.groupby(group_col, as_index=False)
        .agg(
            player_count=("Overall", "count"),
            avg_overall=("Overall", "mean"),
        )
        .sort_values(
            by=["avg_overall", "player_count", group_col],
            ascending=[False, False, True],
        )
        .reset_index(drop=True)
    )

    # Tambahkan kolom peringkat di posisi pertama dan bulatkan rata-rata rating.
    summary.insert(0, "rank", summary.index + 1)
    summary["avg_overall"] = summary["avg_overall"].round(2)

    # Simpan dengan encoding utf-8-sig agar karakter khusus terbaca rapi di Excel.
    summary.to_csv(output_path, index=False, encoding="utf-8-sig")
    return summary


def save_stats_json(stats: dict, output_path: Path) -> None:
    """Menyimpan metadata ringkasan dataset dalam format JSON."""
    with output_path.open("w", encoding="utf-8") as file_obj:
        json.dump(stats, file_obj, indent=2, ensure_ascii=False)


def main() -> None:
    """Alur utama prapemrosesan dataset FIFA."""
    print("=== PRAPEMROSESAN DATASET FIFA (TUGAS BESAR AKA TOPIK 88) ===")

    try:
        # Langkah 1: Temukan dan baca file CSV mentah.
        raw_csv = find_raw_csv(DATA_DIR)
        print(f"File dataset dipakai : {raw_csv.name}")

        df = load_dataset(raw_csv)
        total_rows = len(df)
        total_columns = len(df.columns)

        print("\n--- RINGKASAN DATASET MENTAH ---")
        print(f"Total baris pemain   : {total_rows:,}")
        print(f"Total kolom          : {total_columns}")
        print(f"Daftar kolom         : {list(df.columns)}")

        # Langkah 2: Validasi keberadaan kolom minimum wajib.
        required_cols = {"Club", "Overall"}
        missing_required = sorted(required_cols - set(df.columns))
        if missing_required:
            raise ValueError(
                f"Kolom wajib tidak ditemukan di CSV: {missing_required}\n"
                "Pastikan saat mengunduh dari Kaggle, kolom 'Club' dan 'Overall' ikut disertakan."
            )

        # Langkah 3: Konversi kolom Overall menjadi numerik agar aman dari teks kotor.
        df["Overall"] = pd.to_numeric(df["Overall"], errors="coerce")

        # Langkah 4: Bangun ringkasan klub (wajib).
        clubs_output = DATA_DIR / "clubs_summary.csv"
        clubs_summary = build_entity_summary(df, "Club", clubs_output)

        # Langkah 5: Bangun ringkasan negara (jika kolom Nationality tersedia).
        nations_output = DATA_DIR / "nations_summary.csv"
        nations_summary: Optional[pd.DataFrame] = None
        if "Nationality" in df.columns:
            try:
                nations_summary = build_entity_summary(df, "Nationality", nations_output)
            except ValueError as err:
                print(f"[PERINGATAN] Ringkasan Nationality dilewati: {err}")
        else:
            print(
                "\n[INFO] Kolom 'Nationality' tidak ditemukan di file CSV ini. "
                "Ringkasan tetap dilanjutkan menggunakan kolom 'Club' saja."
            )

        # Langkah 6: Simpan metadata statistik dataset untuk aplikasi & bahan laporan.
        stats = {
            "source_file": raw_csv.name,
            "total_rows": int(total_rows),
            "total_columns": int(total_columns),
            "columns": list(df.columns),
            "unique_clubs": int(len(clubs_summary)),
            "unique_nations": int(len(nations_summary)) if nations_summary is not None else 0,
            "has_nationality": nations_summary is not None,
        }
        stats_output = DATA_DIR / "dataset_stats.json"
        save_stats_json(stats, stats_output)

        # Langkah 7: Tampilkan hasil ringkasan untuk dicatat di Bab 3 laporan.
        print("\n=== HASIL PRAPEMROSESAN ===")
        print(f"Jumlah klub unik bersih   : {stats['unique_clubs']:,}")
        print(f"Jumlah negara unik bersih : {stats['unique_nations']:,}")
        print(
            f"File tersimpan            : {clubs_output.name}, {stats_output.name}"
            + (f", {nations_output.name}" if nations_summary is not None else "")
        )

        print("\n--- TOP 10 KLUB (Berdasarkan Rata-rata Overall) ---")
        print(clubs_summary.head(10).to_string(index=False))

        if nations_summary is not None:
            print("\n--- TOP 10 NEGARA (Berdasarkan Rata-rata Overall) ---")
            print(nations_summary.head(10).to_string(index=False))

        print("\n[SUKSES] Tahap 2 selesai! Salin angka statistik di atas untuk Bab 3 laporan.")

    except FileNotFoundError as err:
        print(f"\n[ERROR FILE] {err}", file=sys.stderr)
        sys.exit(1)
    except (pd.errors.EmptyDataError, pd.errors.ParserError) as err:
        print(f"\n[ERROR FORMAT CSV] File CSV rusak atau kosong: {err}", file=sys.stderr)
        sys.exit(1)
    except ValueError as err:
        print(f"\n[ERROR DATA] {err}", file=sys.stderr)
        sys.exit(1)
    except Exception as err:
        print(f"\n[ERROR TIDAK TERDUGA] Terjadi kesalahan: {type(err).__name__}: {err}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()