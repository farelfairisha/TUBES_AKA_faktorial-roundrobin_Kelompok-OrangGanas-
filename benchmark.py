"""
Skrip Benchmarking Bersih & Generator Grafik Laporan HD (300 DPI)
Tugas Besar AKA - Topik 88 (Faktorial Round-Robin Berbasis Dataset FIFA)
========================================================================
Fungsi utama:
1. Mengukur performa `factorial_iterative` dan `factorial_recursive` secara bersih
   menggunakan `time.perf_counter_ns()`, warm-up, pengulangan batch (agar bebas
   noise timer pada n kecil), serta nilai median dari banyak percobaan (trials).
2. Menguji batas rekursi default Python untuk mencatat titik tepat `n` saat
   `RecursionError` (Stack Overflow) pertama kali terjadi.
3. Menyimpan seluruh keluaran ke folder `output/`:
   - `benchmark_results.csv`     -> Tabel lengkap siap buka di Excel / salin ke laporan.
   - `grafik_skala_penuh.png`    -> Grafik linear skala penuh (n = 0 s.d. 2000).
   - `grafik_zoom_fifa.png`      -> Grafik zoom skala turnamen/liga nyata (n = 0 s.d. 32).
   - `grafik_skala_log.png`      -> Grafik sumbu-Y logaritmik untuk seluruh skala n.
   - `ringkasan_eksperimen.txt`  -> Spesifikasi perangkat, dataset, & poin analisis cepat.
"""

from datetime import datetime
import json
import math
import platform
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Pastikan folder proyek masuk ke sys.path agar import algorithms.py selalu berhasil.
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

try:
    import pandas as pd
except ModuleNotFoundError:
    print(
        "[ERROR] Library 'pandas' belum terinstal. Jalankan: pip install pandas",
        file=sys.stderr,
    )
    sys.exit(1)

try:
    import matplotlib

    # Backend non-interaktif agar script langsung menyimpan PNG tanpa membuka jendela popup.
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker as ticker
except ModuleNotFoundError:
    print(
        "[ERROR] Library 'matplotlib' belum terinstal. Jalankan: pip install matplotlib",
        file=sys.stderr,
    )
    sys.exit(1)

try:
    from algorithms import (
        DEFAULT_RECURSION_LIMIT,
        SAFE_RECURSION_LIMIT,
        factorial_iterative,
        factorial_recursive,
        format_factorial_summary,
        get_batch_repeats,
        measure_clean_median_us,
        temporary_recursion_limit,
        total_round_robin_matches,
    )
except ImportError as err:
    print(
        "[ERROR] Gagal mengimpor 'algorithms.py'. Pastikan berada satu folder dengan "
        f"'benchmark.py'. Detail: {err}",
        file=sys.stderr,
    )
    sys.exit(1)

# ---------------------------------------------------------------------------
# KONFIGURASI EKSPERIMEN
# ---------------------------------------------------------------------------
# Rentang ukuran masukan (n): mencakup best case, skala liga/dataset FIFA, & stress test.
INPUT_SIZES: List[int] = [
    0, 1, 2, 4, 8, 12, 16, 20, 24, 32,
    64, 100, 150, 200, 300, 500, 750, 1000, 1500, 2000,
]

# Jumlah sampel median yang diambil per ukuran n (semakin besar semakin stabil).
NUM_TRIALS: int = 25

# Warna konsisten dengan tampilan aplikasi Streamlit agar serasi di laporan.
COLOR_ITER = "#0284C7"   # Biru tegas (jelas di latar putih & cetak PDF)
COLOR_REC = "#EA580C"    # Oranye tegas
COLOR_LIMIT = "#DC2626"  # Merah penanda batas rekursi default


# ---------------------------------------------------------------------------
# FUNGSI BANTU
# ---------------------------------------------------------------------------
def load_dataset_stats() -> Dict:
    """Membaca metadata statistik dataset FIFA dari `data/dataset_stats.json` jika tersedia."""
    stats_path = DATA_DIR / "dataset_stats.json"
    if not stats_path.exists():
        return {
            "source_file": "Tidak terdeteksi",
            "total_rows": 0,
            "total_columns": 0,
            "unique_clubs": 0,
            "unique_nations": 0,
        }
    with stats_path.open("r", encoding="utf-8") as file_obj:
        return json.load(file_obj)


def describe_fifa_scale(n: int, max_clubs: int, max_nations: int) -> str:
    """Memberi label konteks olahraga untuk setiap ukuran masukan n."""
    if n <= 1:
        return "Base Case (<= 1 tim)"
    if n <= 4:
        return "Mini-Grup Turnamen"
    if n <= 8:
        return "Fase Grup Besar"
    if n <= 20:
        return "Skala 1 Liga Top"
    if n <= 32:
        return "Turnamen 32 Tim"
    if max_nations > 0 and n <= max_nations:
        return "Skala Tim Nasional FIFA"
    if max_clubs > 0 and n <= max_clubs:
        return "Skala Klub Unik FIFA"
    return "Stress Test (> total tim)"


def find_default_recursion_failure(default_limit: int) -> Optional[int]:
    """
    Mencari nilai n terkecil yang memicu `RecursionError` saat Python berjalan
    dengan batas rekursi default (umumnya 1000).
    """
    start_n = max(100, default_limit - 100)
    end_n = default_limit + 50
    with temporary_recursion_limit(default_limit):
        for test_n in range(start_n, end_n + 1):
            try:
                _ = factorial_recursive(test_n)
            except RecursionError:
                return test_n
    return None


def configure_matplotlib_style() -> None:
    """Mengatur gaya grafik publikasi agar bersih, tajam, dan mudah dibaca di PDF."""
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10.5,
            "axes.titlesize": 13,
            "axes.titleweight": "bold",
            "axes.labelsize": 11,
            "axes.edgecolor": "#94A3B8",
            "axes.linewidth": 0.9,
            "axes.grid": True,
            "grid.color": "#CBD5E1",
            "grid.linestyle": "--",
            "grid.linewidth": 0.65,
            "grid.alpha": 0.85,
            "legend.frameon": True,
            "legend.facecolor": "#FFFFFF",
            "legend.edgecolor": "#CBD5E1",
            "savefig.facecolor": "#FFFFFF",
            "figure.facecolor": "#FFFFFF",
        }
    )


def save_full_scale_chart(
    df: pd.DataFrame,
    output_path: Path,
    default_fail_n: Optional[int],
    default_limit: int,
) -> None:
    """Menyimpan grafik linear skala penuh (n = 0 s.d. maksimum)."""
    fig, ax = plt.subplots(figsize=(9.2, 5.4), dpi=300)

    ax.plot(
        df["n"],
        df["Iteratif (µs)"],
        color=COLOR_ITER,
        marker="o",
        markersize=5.2,
        linewidth=2.2,
        label="Iteratif (Loop for, ruang O(1))",
        zorder=3,
    )
    ax.plot(
        df["n"],
        df["Rekursif (µs)"],
        color=COLOR_REC,
        marker="D",
        markersize=4.8,
        linewidth=2.2,
        label="Rekursif (Call Stack, ruang O(n))",
        zorder=3,
    )

    # Tandai titik batas rekursi default Python sebagai bukti visual analisis.
    if default_fail_n is not None:
        ax.axvline(
            x=default_fail_n,
            color=COLOR_LIMIT,
            linestyle=":",
            linewidth=1.8,
            zorder=2,
            label=f"Batas Default Python (RecursionError di n={default_fail_n})",
        )
        ymax = float(df["Rekursif (µs)"].max())
        ax.text(
            default_fail_n - 25,
            ymax * 0.90,
            f"RecursionError default\nmulai n = {default_fail_n}\n(limit = {default_limit})",
            color=COLOR_LIMIT,
            fontsize=8.5,
            ha="right",
            va="top",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="#FEF2F2", edgecolor=COLOR_LIMIT, alpha=0.92),
        )

    ax.set_title("Perbandingan Running Time Faktorial: Iteratif vs Rekursif (Skala Penuh)", pad=14)
    ax.set_xlabel("Ukuran Masukan (n tim)")
    ax.set_ylabel("Waktu Eksekusi Median (µs)")
    ax.yaxis.set_major_formatter(ticker.StrMethodFormatter("{x:,.0f}"))
    ax.set_xlim(-35, df["n"].max() + 60)
    ax.set_ylim(bottom=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper left", fontsize=9.2)

    fig.text(
        0.5,
        0.01,
        f"Catatan: Median dari {NUM_TRIALS} batch pengukuran per titik n | Python {platform.python_version()} | "
        f"Batas rekursi dinaikkan ke {SAFE_RECURSION_LIMIT} untuk uji n ≥ 1000",
        ha="center",
        fontsize=8.2,
        color="#475569",
    )
    plt.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(output_path, dpi=300)
    plt.close(fig)


def save_zoom_fifa_chart(df: pd.DataFrame, output_path: Path) -> None:
    """Menyimpan grafik zoom skala realistis liga/turnamen FIFA (n <= 32)."""
    zoom_df = df[df["n"] <= 32].copy()
    if zoom_df.empty:
        return

    fig, ax = plt.subplots(figsize=(9.0, 5.1), dpi=300)

    ax.plot(
        zoom_df["n"],
        zoom_df["Iteratif (µs)"],
        color=COLOR_ITER,
        marker="o",
        markersize=6,
        linewidth=2.3,
        label="Iteratif (Loop for)",
        zorder=3,
    )
    ax.plot(
        zoom_df["n"],
        zoom_df["Rekursif (µs)"],
        color=COLOR_REC,
        marker="D",
        markersize=5.6,
        linewidth=2.3,
        label="Rekursif (Call Stack)",
        zorder=3,
    )

    # Tandai titik skala populer: 8 tim (grup besar) dan 20 tim (liga top).
    for ref_n, ref_label in ((8, "8 tim\n(Grup)"), (20, "20 tim\n(Liga Top)")):
        if ref_n in zoom_df["n"].values:
            ax.axvline(x=ref_n, color="#64748B", linestyle="--", linewidth=1.0, alpha=0.65)
            ymax_z = float(max(zoom_df["Iteratif (µs)"].max(), zoom_df["Rekursif (µs)"].max()))
            ax.text(
                ref_n,
                ymax_z * 1.01,
                ref_label,
                ha="center",
                va="bottom",
                fontsize=8.2,
                color="#475569",
            )

    ax.set_title("Perbandingan Running Time Skala Turnamen & Liga FIFA (n ≤ 32)", pad=22)
    ax.set_xlabel("Ukuran Masukan (n tim)")
    ax.set_ylabel("Waktu Eksekusi Median (µs)")
    ax.set_xticks(zoom_df["n"].tolist())
    ax.set_ylim(bottom=0, top=float(zoom_df[["Iteratif (µs)", "Rekursif (µs)"]].max().max()) * 1.18)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper left", fontsize=9.5)

    fig.text(
        0.5,
        0.01,
        f"Catatan: Pengulangan internal batch {get_batch_repeats(16)}x per sampel ({NUM_TRIALS} trials) "
        "agar selisih sub-mikrodetik terlihat stabil",
        ha="center",
        fontsize=8.2,
        color="#475569",
    )
    plt.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(output_path, dpi=300)
    plt.close(fig)


def save_log_scale_chart(df: pd.DataFrame, output_path: Path) -> None:
    """Menyimpan grafik dengan sumbu-Y logaritmik untuk menampilkan tren lintas orde besar."""
    log_df = df[(df["Iteratif (µs)"] > 0) & (df["Rekursif (µs)"] > 0)].copy()
    if log_df.empty:
        return

    fig, ax = plt.subplots(figsize=(9.0, 5.1), dpi=300)

    ax.plot(
        log_df["n"],
        log_df["Iteratif (µs)"],
        color=COLOR_ITER,
        marker="o",
        markersize=5.2,
        linewidth=2.2,
        label="Iteratif (Loop for)",
        zorder=3,
    )
    ax.plot(
        log_df["n"],
        log_df["Rekursif (µs)"],
        color=COLOR_REC,
        marker="D",
        markersize=4.8,
        linewidth=2.2,
        label="Rekursif (Call Stack)",
        zorder=3,
    )

    ax.set_yscale("log")
    ax.set_title("Perbandingan Running Time Faktorial (Sumbu-Y Skala Logaritmik)", pad=14)
    ax.set_xlabel("Ukuran Masukan (n tim)")
    ax.set_ylabel("Waktu Eksekusi Median (µs, skala log)")
    ax.yaxis.set_major_formatter(ticker.StrMethodFormatter("{x:,.2g}"))
    ax.set_xlim(-35, log_df["n"].max() + 60)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="lower right", fontsize=9.5)

    fig.text(
        0.5,
        0.01,
        "Catatan: Skala logaritmik memperlihatkan rasio perbedaan waktu secara konsisten "
        "baik pada n kecil maupun n besar",
        ha="center",
        fontsize=8.2,
        color="#475569",
    )
    plt.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(output_path, dpi=300)
    plt.close(fig)


def estimate_growth_exponent(df: pd.DataFrame, column: str, n_min: int = 200) -> Optional[float]:
    """
    Memperkirakan eksponen k pada model T(n) ~ c * n^k lewat regresi linear log-log
    (kuadrat terkecil) untuk titik n >= n_min. k ~ 1 -> linear, k ~ 2 -> kuadratik.
    """
    sub = df[(df["n"] >= n_min) & (df[column] > 0)]
    if len(sub) < 3:
        return None
    xs = [math.log(v) for v in sub["n"]]
    ys = [math.log(v) for v in sub[column]]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    den = sum((x - mx) ** 2 for x in xs)
    if den == 0:
        return None
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den


def ratio_summary_by_range(df: pd.DataFrame) -> List[str]:
    """Merangkum rasio Rekursif/Iteratif per rentang n (bukan satu rata-rata untuk semua n)."""
    ranges = [("n = 0..3", 0, 3), ("n = 4..32", 4, 32), ("n = 33..300", 33, 300), ("n > 300", 301, 10**9)]
    lines = []
    for label, lo, hi in ranges:
        sub = df[(df["n"] >= lo) & (df["n"] <= hi)]["Rasio (Rek/Iter)"].dropna()
        if sub.empty:
            continue
        lines.append(
            f"  {label:<12}: rata-rata {sub.mean():.2f}x | min {sub.min():.2f}x | max {sub.max():.2f}x ({len(sub)} titik)"
        )
    return lines


def write_experiment_summary(
    df: pd.DataFrame,
    stats: Dict,
    default_fail_n: Optional[int],
    output_path: Path,
) -> None:
    """Menyimpan rangkuman spesifikasi & angka kunci untuk langsung dipakai di laporan."""
    valid_all = df["Rasio (Rek/Iter)"].dropna()
    valid_ge4 = df[df["n"] >= 4]["Rasio (Rek/Iter)"].dropna()

    row_20 = df[df["n"] == 20]
    row_2000 = df[df["n"] == 2000]

    lines = [
        "=== RINGKASAN EKSPERIMEN BENCHMARK (TUGAS BESAR AKA TOPIK 88) ===",
        f"Waktu Uji                : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"Sistem Operasi           : {platform.platform()}",
        f"Prosesor / Arsitektur    : {platform.processor() or platform.machine()}",
        f"Versi Python             : {platform.python_version()}",
        f"Batas Rekursi Default    : {DEFAULT_RECURSION_LIMIT}",
        f"Batas Rekursi Uji Besar  : {SAFE_RECURSION_LIMIT}",
        f"Titik RecursionError     : n = {default_fail_n if default_fail_n is not None else 'Tidak terjadi pada rentang uji'}",
        "",
        "--- RINGKASAN DATASET FIFA ---",
        f"File Sumber              : {stats.get('source_file', '-')}",
        f"Total Baris Pemain       : {stats.get('total_rows', 0):,}",
        f"Total Kolom              : {stats.get('total_columns', 0):,}",
        f"Klub Unik Bersih         : {stats.get('unique_clubs', 0):,}",
        f"Negara Unik Bersih       : {stats.get('unique_nations', 0):,}",
        "",
        "--- ANGKA KUNCI HASIL BENCHMARK ---",
        f"Jumlah Titik Uji (n)     : {len(df)} ukuran ({INPUT_SIZES[0]} s.d. {INPUT_SIZES[-1]})",
        f"Jumlah Trials per n      : {NUM_TRIALS} batch (mengambil median)",
        f"Rata-rata Rasio (semua n): {valid_all.mean():.2f}x" if not valid_all.empty else "Rata-rata Rasio (semua n): -",
        f"Rata-rata Rasio (n >= 4) : {valid_ge4.mean():.2f}x" if not valid_ge4.empty else "Rata-rata Rasio (n >= 4) : -",
    ]

    if not row_20.empty:
        r20 = row_20.iloc[0]
        lines.append(
            f"Skala Liga Top (n=20)    : Iteratif = {r20['Iteratif (µs)']:.3f} µs | "
            f"Rekursif = {r20['Rekursif (µs)']:.3f} µs | Rasio = {r20['Rasio (Rek/Iter)']:.2f}x | "
            f"Digit 20! = {r20['Digit n!']}"
        )
    if not row_2000.empty:
        r2000 = row_2000.iloc[0]
        lines.append(
            f"Stress Test (n=2000)     : Iteratif = {r2000['Iteratif (µs)']:.3f} µs | "
            f"Rekursif = {r2000['Rekursif (µs)']:.3f} µs | Rasio = {r2000['Rasio (Rek/Iter)']:.2f}x | "
            f"Digit 2000! = {r2000['Digit n!']}"
        )

    # Seluruh kesimpulan di bawah DIHITUNG dari data di atas (bukan teks tetap).
    exp_iter = estimate_growth_exponent(df, "Iteratif (µs)")
    exp_rec = estimate_growth_exponent(df, "Rekursif (µs)")
    ge4 = df[df["n"] >= 4].dropna(subset=["Rasio (Rek/Iter)"])
    slower = int((ge4["Rasio (Rek/Iter)"] > 1.0).sum())

    lines.extend(["", "--- RASIO REKURSIF/ITERATIF PER RENTANG n ---"])
    lines.extend(ratio_summary_by_range(df))
    lines.append(f"Rekursif lebih lambat pada {slower} dari {len(ge4)} titik uji dengan n >= 4.")

    lines.extend(["", "--- EKSPONEN PERTUMBUHAN EMPIRIS (regresi log-log, n >= 200) ---"])
    lines.append(
        f"Iteratif : T(n) ~ n^{exp_iter:.2f}" if exp_iter is not None else "Iteratif : data tidak cukup"
    )
    lines.append(
        f"Rekursif : T(n) ~ n^{exp_rec:.2f}" if exp_rec is not None else "Rekursif : data tidak cukup"
    )
    lines.extend(
        [
            "Tafsir: eksponen ~1 berarti linear (model biaya perkalian O(1)); eksponen",
            "mendekati 2 berarti biaya Big Integer mulai dominan (model biaya bit ~ n^2 log n).",
            "Bandingkan dengan rasio per rentang di atas untuk menjelaskan kapan overhead",
            "stack frame dominan (n kecil) dan kapan perkalian Big Integer dominan (n besar).",
        ]
    )

    output_path.write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------------------
# ALUR UTAMA
# ---------------------------------------------------------------------------
def main() -> None:
    """Menjalankan pengujian bersih, menyimpan CSV, 3 grafik PNG 300 DPI, & ringkasan."""
    print("=== BENCHMARK BERSIH & GENERATOR GRAFIK HD (TUGAS BESAR AKA TOPIK 88) ===")
    print("Tip: Pastikan charger terpasang & tutup aplikasi berat agar hasil stabil.\n")

    try:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        stats = load_dataset_stats()
        max_clubs = int(stats.get("unique_clubs", 0))
        max_nations = int(stats.get("unique_nations", 0))

        # Langkah 1: Deteksi titik tepat RecursionError pada batas default Python.
        print(f"[1/4] Menguji titik RecursionError pada batas default Python ({DEFAULT_RECURSION_LIMIT})...")
        default_fail_n = find_default_recursion_failure(DEFAULT_RECURSION_LIMIT)
        if default_fail_n is not None:
            print(f"      -> RecursionError pertama kali terjadi pada n = {default_fail_n}")
        else:
            print("      -> Tidak terjadi RecursionError pada rentang uji default.")

        # Langkah 2: Benchmark utama dengan batas rekursi aman (5000).
        print(f"\n[2/4] Menjalankan benchmark bersih untuk {len(INPUT_SIZES)} ukuran n...")
        rows: List[dict] = []
        with temporary_recursion_limit(SAFE_RECURSION_LIMIT):
            for n in INPUT_SIZES:
                repeats = get_batch_repeats(n)
                iter_us, iter_status = measure_clean_median_us(
                    factorial_iterative, n=n, trials=NUM_TRIALS, repeats=repeats
                )
                rec_us, rec_status = measure_clean_median_us(
                    factorial_recursive, n=n, trials=NUM_TRIALS, repeats=repeats
                )

                ratio: Optional[float] = None
                if iter_us is not None and rec_us is not None and iter_us > 0:
                    ratio = round(rec_us / iter_us, 2)

                digits, sci = format_factorial_summary(n)
                matches = total_round_robin_matches(n)
                scale_label = describe_fifa_scale(n, max_clubs, max_nations)

                rows.append(
                    {
                        "n": n,
                        "Konteks Skala FIFA": scale_label,
                        "Total Match (M)": matches,
                        "Digit n!": digits,
                        "Notasi Ilmiah n!": sci,
                        "Batch Repeats": repeats,
                        "Iteratif (µs)": round(iter_us, 3) if iter_us is not None else None,
                        "Rekursif (µs)": round(rec_us, 3) if rec_us is not None else None,
                        "Rasio (Rek/Iter)": ratio,
                        "Status Iteratif": iter_status,
                        "Status Rekursif": rec_status,
                    }
                )

                iter_txt = f"{iter_us:8.3f} µs" if iter_us is not None else iter_status
                rec_txt = f"{rec_us:8.3f} µs" if rec_us is not None else rec_status
                ratio_txt = f"{ratio:.2f}x" if ratio is not None else "-"
                print(f"      n={n:>4} | Iter={iter_txt} | Rek={rec_txt} | Rasio={ratio_txt}")

        df = pd.DataFrame(rows)

        # Langkah 3: Simpan CSV hasil & file ringkasan teks.
        csv_path = OUTPUT_DIR / "benchmark_results.csv"
        summary_path = OUTPUT_DIR / "ringkasan_eksperimen.txt"
        df.to_csv(csv_path, index=False, encoding="utf-8-sig")
        write_experiment_summary(df, stats, default_fail_n, summary_path)

        # Langkah 4: Hasilkan 3 grafik PNG resolusi tinggi (300 DPI).
        print("\n[3/4] Mencetak 3 grafik PNG resolusi tinggi (300 DPI)...")
        configure_matplotlib_style()

        full_chart = OUTPUT_DIR / "grafik_skala_penuh.png"
        zoom_chart = OUTPUT_DIR / "grafik_zoom_fifa.png"
        log_chart = OUTPUT_DIR / "grafik_skala_log.png"

        save_full_scale_chart(df, full_chart, default_fail_n, DEFAULT_RECURSION_LIMIT)
        save_zoom_fifa_chart(df, zoom_chart)
        save_log_scale_chart(df, log_chart)

        print("\n[4/4] Semua file berhasil disimpan di folder 'output/':")
        print(f"      - {csv_path.name}")
        print(f"      - {full_chart.name}")
        print(f"      - {zoom_chart.name}")
        print(f"      - {log_chart.name}")
        print(f"      - {summary_path.name}")

        print("\nRasio Rekursif/Iteratif per rentang n:")
        for line in ratio_summary_by_range(df):
            print(line)
        print("\n[SUKSES] Tahap 5 selesai! Kirim isi ringkasan_eksperimen.txt untuk susun Laporan.")

    except Exception as err:
        print(f"\n[ERROR] Benchmark gagal: {type(err).__name__}: {err}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()