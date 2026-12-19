"""
Aplikasi Utama Tugas Besar AKA - Topik 88 (Streamlit)
=====================================================
Studi Kasus : Analisis perbandingan efisiensi algoritma Iteratif vs Rekursif
              pada perhitungan faktorial (n!) untuk banyaknya kemungkinan susunan
              penempatan n tim pada skema jadwal single round-robin berbasis
              dataset FIFA Players Stats.

Fitur Utama (5 Fitur Wajib + Nilai Tambah):
1. Dashboard ringkasan dataset FIFA (`dataset_stats.json`, klub, & negara).
2. Pilihan metode oleh pengguna: Bandingkan Keduanya, Iteratif, atau Rekursif.
3. Input ukuran masukan (n) pada dua mode:
   - Mode Simulasi Tim FIFA (top-n klub/negara + filter minimal pemain).
   - Mode Benchmark Rentang n (preset laporan atau input daftar kustom).
4. Tabel perbandingan running time lengkap + tombol unduh CSV.
5. Visualisasi grafik running time interaktif + toggle Linear/Log & zoom n <= 32.
6. Nilai tambah: Pratinjau jadwal single round-robin (n <= 12) & ringkasan teori.
"""

import json
from pathlib import Path
import re
import sys
import time
from typing import Dict, List, Optional, Tuple

import pandas as pd
import streamlit as st

# Pastikan folder proyek selalu masuk ke sys.path agar import algorithms.py aman
# dijalankan dari direktori terminal mana pun.
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

try:
    from algorithms import (
        DEFAULT_RECURSION_LIMIT,
        SAFE_RECURSION_LIMIT,
        factorial_iterative,
        factorial_recursive,
        format_display_value,
        format_factorial_summary,
        generate_round_robin_schedule,
        measure_clean_median_us,
        temporary_recursion_limit,
        total_round_robin_matches,
    )
except ImportError as err:
    st.set_page_config(page_title="Tubes AKA - Topik 88", layout="wide")
    st.error(
        "File `algorithms.py` tidak ditemukan atau belum lengkap. "
        "Pastikan `algorithms.py` berada satu folder dengan `app.py`.\n\n"
        f"Detail error: {err}"
    )
    st.stop()

# Plotly bersifat utama untuk grafik interaktif; jika belum terinstal, aplikasi
# tetap berjalan menggunakan grafik bawaan Streamlit sebagai cadangan aman.
try:
    import plotly.graph_objects as go

    HAS_PLOTLY = True
except ModuleNotFoundError:
    go = None  # type: ignore[assignment]
    HAS_PLOTLY = False

# Batas aman atas untuk eksekusi rekursif di mesin desktop (terutama Windows)
# agar eksperimen demo tidak memicu crash C-stack.
MAX_SAFE_RECURSIVE_N = 2500

# Preset daftar ukuran input (n) untuk mode benchmark.
BENCHMARK_PRESETS: Dict[str, str] = {
    "Lengkap (Rekomendasi Laporan)": (
        "0, 1, 2, 4, 8, 12, 16, 20, 32, 64, 100, 150, 200, "
        "300, 500, 750, 1000, 1500, 2000"
    ),
    "Skala Liga FIFA (Zoom n <= 32)": "0, 1, 2, 4, 6, 8, 10, 12, 16, 20, 24, 32",
    "Uji Batas Rekursi (n >= 1000)": (
        "1, 10, 50, 100, 250, 500, 800, 900, 1000, 1200, 1500, 2000"
    ),
}

# Warna grafik yang kontras dan nyaman dilihat pada mode terang maupun gelap.
COLOR_ITER = "#0EA5E9"  # Sky Blue
COLOR_REC = "#F97316"   # Warm Orange


# ---------------------------------------------------------------------------
# KONFIGURASI HALAMAN & GAYA VISUAL MINIMALIS (ADAPTIF LIGHT / DARK MODE)
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Tubes AKA Topik 88 — Faktorial Round-Robin FIFA",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2.5rem;
    }
    .hero-card {
        border: 1px solid rgba(128, 128, 128, 0.25);
        border-radius: 14px;
        padding: 1.15rem 1.4rem;
        background: linear-gradient(
            135deg,
            rgba(14, 165, 233, 0.10),
            rgba(249, 115, 22, 0.08)
        );
        margin-bottom: 1rem;
    }
    .hero-badge {
        display: inline-block;
        font-size: 0.78rem;
        font-weight: 600;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        padding: 0.2rem 0.65rem;
        border-radius: 999px;
        background-color: rgba(14, 165, 233, 0.18);
        margin-bottom: 0.45rem;
    }
    .hero-title {
        font-size: 1.65rem;
        font-weight: 700;
        line-height: 1.25;
        margin: 0 0 0.35rem 0;
    }
    .hero-subtitle {
        font-size: 0.96rem;
        opacity: 0.88;
        margin: 0;
    }
    .stat-pill {
        border: 1px solid rgba(128, 128, 128, 0.22);
        border-radius: 12px;
        padding: 0.75rem 1rem;
        background-color: rgba(128, 128, 128, 0.06);
        height: 100%;
    }
    .stat-label {
        font-size: 0.8rem;
        opacity: 0.75;
        margin-bottom: 0.2rem;
    }
    .stat-value {
        font-size: 1.35rem;
        font-weight: 700;
        margin: 0;
    }
    .round-box {
        border: 1px solid rgba(128, 128, 128, 0.2);
        border-radius: 10px;
        padding: 0.55rem 0.85rem;
        margin-bottom: 0.45rem;
        background-color: rgba(128, 128, 128, 0.05);
        font-size: 0.92rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# FUNGSI BANTU DATA & BENCHMARKING
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_fifa_data() -> Tuple[Optional[dict], Optional[pd.DataFrame], Optional[pd.DataFrame]]:
    """Memuat file hasil prapemrosesan dari folder `data/`."""
    stats_path = DATA_DIR / "dataset_stats.json"
    clubs_path = DATA_DIR / "clubs_summary.csv"
    nations_path = DATA_DIR / "nations_summary.csv"

    stats: Optional[dict] = None
    clubs_df: Optional[pd.DataFrame] = None
    nations_df: Optional[pd.DataFrame] = None

    if stats_path.exists():
        with stats_path.open("r", encoding="utf-8") as file_obj:
            stats = json.load(file_obj)

    if clubs_path.exists():
        clubs_df = pd.read_csv(clubs_path)

    if nations_path.exists():
        nations_df = pd.read_csv(nations_path)

    return stats, clubs_df, nations_df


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


def parse_input_sizes(raw_text: str) -> List[int]:
    """
    Mengubah input teks daftar bilangan (dipisah koma/spasi/titik koma)
    menjadi list integer unik terurut.
    """
    tokens = [tok.strip() for tok in re.split(r"[,;\s]+", raw_text.strip()) if tok.strip()]
    if not tokens:
        raise ValueError("Daftar ukuran input (n) tidak boleh kosong.")

    values: List[int] = []
    for tok in tokens:
        if not re.fullmatch(r"\d+", tok):
            raise ValueError(
                f"Nilai '{tok}' tidak valid. Masukkan bilangan bulat >= 0 yang dipisah koma."
            )
        num = int(tok)
        if num > 5000:
            raise ValueError(
                f"Nilai n={num} terlalu besar untuk demo web interaktif (batas maksimal 5000)."
            )
        values.append(num)

    return sorted(set(values))


def measure_median_us(
    func,
    n: int,
    trials: int,
    recursion_limit: Optional[int] = None,
    is_recursive: bool = False,
) -> Tuple[Optional[float], str]:
    """
    Pembungkus tipis atas `measure_clean_median_us` (algorithms.py) agar metode
    pengukuran di aplikasi SAMA dengan benchmark.py: median dari `trials` batch,
    tiap batch diulang beberapa kali (batching) supaya stabil pada n kecil.
    """
    if is_recursive and n > MAX_SAFE_RECURSIVE_N:
        return None, f"Dilewati (n > {MAX_SAFE_RECURSIVE_N})"

    return measure_clean_median_us(
        func,
        n,
        trials=trials,
        recursion_limit=recursion_limit if is_recursive else None,
    )


def run_benchmark_suite(
    sizes: List[int],
    method: str,
    trials: int,
    recursion_limit: int,
    max_clubs: int,
    max_nations: int,
) -> pd.DataFrame:
    """Menjalankan pengujian menyeluruh untuk seluruh daftar ukuran input (n)."""
    run_iter = method in ("Bandingkan Keduanya", "Iteratif")
    run_rec = method in ("Bandingkan Keduanya", "Rekursif")

    rows: List[dict] = []
    progress = st.progress(0, text="Menyiapkan pengujian...")
    total = len(sizes)

    for idx, n in enumerate(sizes, start=1):
        progress.progress(idx / total, text=f"Mengukur performa untuk n = {n:,} ({idx}/{total})...")

        digits, sci_notation = format_factorial_summary(n)
        matches = total_round_robin_matches(n)
        context_label = describe_fifa_scale(n, max_clubs, max_nations)

        iter_us: Optional[float] = None
        iter_status = "-"
        if run_iter:
            iter_us, iter_status = measure_median_us(
                factorial_iterative, n=n, trials=trials, is_recursive=False
            )

        rec_us: Optional[float] = None
        rec_status = "-"
        if run_rec:
            rec_us, rec_status = measure_median_us(
                factorial_recursive,
                n=n,
                trials=trials,
                recursion_limit=recursion_limit,
                is_recursive=True,
            )

        ratio: Optional[float] = None
        if iter_us is not None and rec_us is not None and iter_us > 0:
            ratio = round(rec_us / iter_us, 2)

        rows.append(
            {
                "n": n,
                "Konteks Skala FIFA": context_label,
                "Total Match (M)": matches,
                "Digit n!": digits,
                "Notasi Ilmiah n!": sci_notation,
                "iter_us": round(iter_us, 3) if iter_us is not None else None,
                "rec_us": round(rec_us, 3) if rec_us is not None else None,
                "Rasio (Rek/Iter)": ratio,
                "Status Iteratif": iter_status,
                "Status Rekursif": rec_status,
            }
        )

    progress.empty()
    return pd.DataFrame(rows)


def render_running_time_chart(
    df: pd.DataFrame,
    method: str,
    unit_label: str,
    divisor: float,
    use_log_scale: bool,
    zoom_fifa: bool,
) -> None:
    """Menggambar grafik garis perbandingan running time (Plotly / cadangan Streamlit)."""
    plot_df = df.copy()
    if zoom_fifa:
        plot_df = plot_df[plot_df["n"] <= 32].copy()

    if plot_df.empty:
        st.info("Tidak ada data dengan n <= 32 pada hasil benchmark saat ini.")
        return

    show_iter = method in ("Bandingkan Keduanya", "Iteratif")
    show_rec = method in ("Bandingkan Keduanya", "Rekursif")

    iter_col = f"Iteratif ({unit_label})"
    rec_col = f"Rekursif ({unit_label})"
    plot_df[iter_col] = plot_df["iter_us"].apply(
        lambda v: v / divisor if pd.notna(v) else None
    )
    plot_df[rec_col] = plot_df["rec_us"].apply(
        lambda v: v / divisor if pd.notna(v) else None
    )

    if not HAS_PLOTLY:
        st.warning(
            "Library `plotly` belum terinstal, menampilkan grafik standar Streamlit. "
            "Untuk grafik lebih interaktif, jalankan `pip install plotly`."
        )
        chart_cols = []
        if show_iter:
            chart_cols.append(iter_col)
        if show_rec:
            chart_cols.append(rec_col)
        st.line_chart(plot_df.set_index("n")[chart_cols], width="stretch")
        return

    fig = go.Figure()

    if show_iter:
        fig.add_trace(
            go.Scatter(
                x=plot_df["n"],
                y=plot_df[iter_col],
                mode="lines+markers",
                name="Iteratif",
                line=dict(color=COLOR_ITER, width=2.8),
                marker=dict(size=7, color=COLOR_ITER),
                connectgaps=False,
                hovertemplate=(
                    "<b>Iteratif</b><br>n = %{x}<br>"
                    f"Waktu = %{{y:,.3f}} {unit_label}<extra></extra>"
                ),
            )
        )

    if show_rec:
        fig.add_trace(
            go.Scatter(
                x=plot_df["n"],
                y=plot_df[rec_col],
                mode="lines+markers",
                name="Rekursif",
                line=dict(color=COLOR_REC, width=2.8, dash="solid"),
                marker=dict(size=7, symbol="diamond", color=COLOR_REC),
                connectgaps=False,
                hovertemplate=(
                    "<b>Rekursif</b><br>n = %{x}<br>"
                    f"Waktu = %{{y:,.3f}} {unit_label}<extra></extra>"
                ),
            )
        )

    # Tandai secara visual titik pertama saat algoritma rekursif mengalami RecursionError.
    if show_rec:
        overflow_rows = plot_df[
            plot_df["Status Rekursif"].astype(str).str.contains("RecursionError", na=False)
        ]
        if not overflow_rows.empty:
            first_overflow_n = int(overflow_rows["n"].iloc[0])
            fig.add_vline(
                x=first_overflow_n,
                line_width=2,
                line_dash="dash",
                line_color="#EF4444",
                annotation_text=f"RecursionError mulai n={first_overflow_n}",
                annotation_position="top left",
            )

    title_suffix = " (Zoom Skala FIFA n <= 32)" if zoom_fifa else " (Skala Penuh)"
    fig.update_layout(
        title=dict(
            text=f"Perbandingan Running Time Faktorial: Iteratif vs Rekursif{title_suffix}",
            font=dict(size=16),
        ),
        xaxis=dict(
            title="Ukuran Masukan (n tim)",
            showgrid=True,
            gridcolor="rgba(128,128,128,0.18)",
            zeroline=False,
        ),
        yaxis=dict(
            title=f"Waktu Eksekusi Median ({unit_label})",
            type="log" if use_log_scale else "linear",
            showgrid=True,
            gridcolor="rgba(128,128,128,0.18)",
            zeroline=False,
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
        ),
        hovermode="x unified",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=20, r=20, t=70, b=25),
        height=440,
    )

    st.plotly_chart(fig, width="stretch")


# ---------------------------------------------------------------------------
# MEMUAT DATA & VALIDASI AWAL
# ---------------------------------------------------------------------------
stats, clubs_df, nations_df = load_fifa_data()

if clubs_df is None or stats is None:
    st.error(
        "File ringkasan dataset belum ditemukan di folder `data/`. "
        "Jalankan dulu `python preprocess.py` di terminal VS Code sebelum membuka aplikasi ini."
    )
    st.stop()

max_clubs = int(len(clubs_df))
max_nations = int(len(nations_df)) if nations_df is not None else 0

# Inisialisasi state agar hasil benchmark tidak hilang saat mengubah skala grafik.
if "benchmark_df" not in st.session_state:
    st.session_state["benchmark_df"] = None
if "benchmark_meta" not in st.session_state:
    st.session_state["benchmark_meta"] = None


# ---------------------------------------------------------------------------
# SIDEBAR — PENGATURAN UTAMA (METODE & KONFIGURASI UJI)
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("⚙️ Pengaturan Eksperimen")

    # Fitur Wajib #2: Pilihan metode algoritma
    selected_method = st.radio(
        "Pilih Metode Algoritma:",
        options=["Bandingkan Keduanya", "Iteratif", "Rekursif"],
        index=0,
        help="Pilih satu metode atau bandingkan langsung performa keduanya.",
    )

    st.divider()

    st.subheader("Parameter Benchmark")
    trials = st.slider(
        "Pengulangan per n (Trials):",
        min_value=10,
        max_value=100,
        value=30,
        step=10,
        help="Setiap nilai n diuji berulang kali lalu diambil nilai median agar bebas gangguan OS.",
    )

    rec_limit_choice = st.selectbox(
        "Batas Rekursi Python:",
        options=[
            f"Aman ({SAFE_RECURSION_LIMIT})",
            f"Default Python ({DEFAULT_RECURSION_LIMIT})",
        ],
        index=0,
        help=(
            "Gunakan 'Default Python (1000)' saat demo untuk menunjukkan secara nyata "
            "terjadinya RecursionError (Stack Overflow) pada algoritma rekursif."
        ),
    )
    active_rec_limit = (
        SAFE_RECURSION_LIMIT if "Aman" in rec_limit_choice else DEFAULT_RECURSION_LIMIT
    )

    st.caption(
        f"💡 Catatan: Proses internal Streamlit memakai sebagian *call stack*. "
        f"Pada mode Default ({DEFAULT_RECURSION_LIMIT}), `RecursionError` biasanya "
        f"mulai terjadi sedikit di bawah n = 1000."
    )

    st.divider()
    st.markdown(
        f"**Sumber Dataset:** `{stats.get('source_file', '-')}`  \n"
        f"**Python:** `{sys.version.split()[0]}`  \n"
        f"**Batas Rekursi Default:** `{DEFAULT_RECURSION_LIMIT}`"
    )


# ---------------------------------------------------------------------------
# HEADER & DASHBOARD RINGKASAN DATASET (FITUR WAJIB #1)
# ---------------------------------------------------------------------------
st.markdown(
    """
    <div class="hero-card">
        <div class="hero-badge">Tugas Besar AKA • Topik 88 • Domain Olahraga</div>
        <h1 class="hero-title">⚽ Analisis Faktorial Round-Robin Berbasis Dataset FIFA</h1>
        <p class="hero-subtitle">
            Perbandingan efisiensi algoritma <strong>Iteratif</strong> dan <strong>Rekursif</strong>
            dalam menghitung <em>n!</em> (banyaknya kemungkinan susunan urutan/penempatan <em>n</em> tim
            pada skema jadwal <em>single round-robin</em>).
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Kartu ringkasan angka dataset dari hasil preprocess.py
kpi_cols = st.columns(4)
kpi_items = [
    ("Total Baris Pemain", f"{stats.get('total_rows', 0):,}"),
    ("Total Kolom Data", f"{stats.get('total_columns', 0):,}"),
    ("Klub Unik Bersih", f"{stats.get('unique_clubs', max_clubs):,}"),
    ("Negara Unik Bersih", f"{stats.get('unique_nations', max_nations):,}"),
]
for col, (label, val) in zip(kpi_cols, kpi_items):
    with col:
        st.markdown(
            f"""
            <div class="stat-pill">
                <div class="stat-label">{label}</div>
                <p class="stat-value">{val}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.write("")


# ---------------------------------------------------------------------------
# NAVIGASI TAB UTAMA
# ---------------------------------------------------------------------------
tab_sim, tab_bench, tab_theory = st.tabs(
    [
        "⚽ Simulasi Tim FIFA & Jadwal",
        "📊 Benchmark & Grafik Running Time",
        "📘 Ringkasan Teori & Analisis",
    ]
)


# ===========================================================================
# TAB 1: SIMULASI TIM FIFA & PREVIEW JADWAL ROUND-ROBIN
# ===========================================================================
with tab_sim:
    st.subheader("Simulasi Penempatan n Tim FIFA (Single Round-Robin)")
    st.write(
        "Pilih sumber tim dari dataset FIFA dan tentukan jumlah tim **n** untuk melihat "
        "nilai **n!**, total pertandingan **M = n(n - 1)/2**, serta waktu komputasi aktual."
    )

    col_ctrl1, col_ctrl2, col_ctrl3 = st.columns([1.2, 1.2, 1.4])

    source_options = ["Club (Klub)"]
    if nations_df is not None and not nations_df.empty:
        source_options.append("Nationality (Negara)")

    with col_ctrl1:
        team_source = st.selectbox("Sumber Tim FIFA:", options=source_options, index=0)

    active_df = clubs_df if team_source.startswith("Club") else nations_df
    entity_col = "Club" if team_source.startswith("Club") else "Nationality"
    assert active_df is not None

    with col_ctrl2:
        min_players = st.number_input(
            "Minimal Pemain per Tim:",
            min_value=1,
            max_value=50,
            value=11,
            step=1,
            help=(
                "Filter default 11 pemain agar negara/klub yang hanya memiliki 1–2 pemain "
                "(misal rata-rata tinggi semu) tidak mendistorsi peringkat Top-N."
            ),
        )

    filtered_df = (
        active_df[active_df["player_count"] >= min_players]
        .reset_index(drop=True)
        .copy()
    )

    if filtered_df.empty:
        st.warning(
            f"Tidak ada tim dengan minimal {min_players} pemain. "
            "Turunkan angka filter minimal pemain di atas."
        )
    else:
        filtered_df["rank_filtered"] = filtered_df.index + 1
        max_selectable_n = len(filtered_df)
        default_n = min(8, max_selectable_n)

        with col_ctrl3:
            # Fitur Wajib #3 (Mode Kontekstual Dataset FIFA)
            sim_n = st.number_input(
                f"Jumlah Tim (n) [0 – {max_selectable_n}]:",
                min_value=0,
                max_value=max_selectable_n,
                value=default_n,
                step=1,
                help="Contoh: 4 = mini-grup, 8 = fase grup besar, 20 = satu liga sepak bola top.",
            )

        selected_teams_df = filtered_df.head(int(sim_n))
        selected_team_names = selected_teams_df[entity_col].astype(str).tolist()

        # Hitung metrik matematis & waktu eksekusi aktual untuk n terpilih
        matches_m = total_round_robin_matches(int(sim_n))
        digits_n, sci_n = format_factorial_summary(int(sim_n))

        iter_time_us: Optional[float] = None
        iter_status = "-"
        rec_time_us: Optional[float] = None
        rec_status = "-"
        exact_val: Optional[int] = None

        if selected_method in ("Bandingkan Keduanya", "Iteratif"):
            iter_time_us, iter_status = measure_median_us(
                factorial_iterative, int(sim_n), trials=trials, is_recursive=False
            )
            if iter_status == "OK":
                exact_val = factorial_iterative(int(sim_n))

        if selected_method in ("Bandingkan Keduanya", "Rekursif"):
            rec_time_us, rec_status = measure_median_us(
                factorial_recursive,
                int(sim_n),
                trials=trials,
                recursion_limit=active_rec_limit,
                is_recursive=True,
            )
            if exact_val is None and rec_status == "OK":
                try:
                    with temporary_recursion_limit(active_rec_limit):
                        exact_val = factorial_recursive(int(sim_n))
                except RecursionError:
                    exact_val = None

        display_factorial = format_display_value(int(sim_n), exact_val, max_exact_digits=24)

        # Tampilkan hasil utama dalam kartu metrik
        st.divider()
        res_cols = st.columns(4)
        with res_cols[0]:
            st.metric("Jumlah Susunan (n!)", display_factorial)
            st.caption(f"{digits_n:,} digit desimal" + (f" ({sci_n})" if digits_n <= 24 else ""))
        with res_cols[1]:
            st.metric("Total Match Round-Robin (M)", f"{matches_m:,}")
            st.caption("Rumus: M = n(n - 1) / 2")
        with res_cols[2]:
            if selected_method in ("Bandingkan Keduanya", "Iteratif"):
                val_str = f"{iter_time_us:,.3f} µs" if iter_time_us is not None else iter_status
                st.metric("Waktu Iteratif (Median)", val_str)
                st.caption(f"Status: {iter_status}")
            else:
                st.metric("Waktu Iteratif", "Tidak dipilih")
                st.caption("Aktifkan di sidebar")
        with res_cols[3]:
            if selected_method in ("Bandingkan Keduanya", "Rekursif"):
                val_str = f"{rec_time_us:,.3f} µs" if rec_time_us is not None else rec_status
                st.metric("Waktu Rekursif (Median)", val_str)
                st.caption(f"Status: {rec_status}")
            else:
                st.metric("Waktu Rekursif", "Tidak dipilih")
                st.caption("Aktifkan di sidebar")

        if sim_n > 20:
            st.info(
                f"Dengan **{sim_n} tim**, nilai `{sim_n}!` sudah mencapai **{digits_n:,} digit** "
                f"(`{sci_n}`). Untuk menghindari batas konversi string 4.300 digit di Python, "
                "aplikasi menampilkan notasi ilmiah secara otomatis."
            )

        # Bagi layar: Kiri daftar tim FIFA, Kanan contoh jadwal round-robin
        left_col, right_col = st.columns([1.05, 1.15])

        with left_col:
            st.markdown(f"#### Daftar {int(sim_n)} {entity_col} Teratas (Rating Overall)")
            if int(sim_n) == 0:
                st.caption("Tidak ada tim dipilih (base case `0! = 1`).")
            else:
                show_df = selected_teams_df[
                    ["rank_filtered", entity_col, "player_count", "avg_overall"]
                ].rename(
                    columns={
                        "rank_filtered": "Rank",
                        entity_col: "Nama Tim",
                        "player_count": "Jml Pemain",
                        "avg_overall": "Rata-rata Overall",
                    }
                )
                st.dataframe(show_df, width="stretch", hide_index=True)

        with right_col:
            st.markdown("#### Pratinjau Contoh Jadwal Single Round-Robin")
            if int(sim_n) < 2:
                st.caption("Pilih minimal **2 tim** untuk membentuk jadwal pertandingan.")
            elif int(sim_n) > 12:
                num_rounds = int(sim_n) - 1 if int(sim_n) % 2 == 0 else int(sim_n)
                st.info(
                    f"Untuk **{int(sim_n)} tim**, terdapat **{num_rounds} pekan** dan "
                    f"**{matches_m:,} pertandingan**. Pratinjau jadwal ditampilkan sampai "
                    "**n = 12 tim** agar halaman tetap rapi."
                )
            else:
                if int(sim_n) % 2 == 1:
                    st.caption(
                        "Karena jumlah tim ganjil, 1 tim mendapat giliran **istirahat (BYE)** "
                        "pada setiap pekan."
                    )
                schedule = generate_round_robin_schedule(selected_team_names)
                for r_idx, matches in enumerate(schedule, start=1):
                    with st.expander(f"Pekan {r_idx} ({len(matches)} pertandingan)", expanded=(r_idx == 1)):
                        for home, away in matches:
                            st.markdown(
                                f"<div class='round-box'> <strong>{home}</strong> vs "
                                f"<strong>{away}</strong> </div>",
                                unsafe_allow_html=True,
                            )


# ===========================================================================
# TAB 2: BENCHMARK & GRAFIK RUNNING TIME (FITUR WAJIB #4 & #5)
# ===========================================================================
with tab_bench:
    st.subheader("Pengujian & Perbandingan Running Time")
    st.write(
        "Jalankan benchmark berulang untuk rentang ukuran masukan **n** (mulai dari *best case*, "
        "skala dataset FIFA, hingga *stress test*) untuk melihat grafik dan tabel perbandingannya."
    )

    b_col1, b_col2 = st.columns([1.2, 1.8])
    with b_col1:
        preset_choice = st.selectbox(
            "Preset Ukuran Input (n):",
            options=list(BENCHMARK_PRESETS.keys()) + ["Input Kustom"],
            index=0,
        )

    default_text = (
        BENCHMARK_PRESETS[preset_choice]
        if preset_choice in BENCHMARK_PRESETS
        else "0, 1, 5, 10, 20, 50, 100, 500, 1000"
    )
    with b_col2:
        raw_sizes_text = st.text_input(
            "Daftar Ukuran Input n (pisah dengan koma):",
            value=default_text,
            help="Anda dapat mengedit daftar angka ini secara bebas (nilai 0 sampai 5000).",
        )

    btn_run = st.button("🚀 Jalankan Benchmark Sekarang", type="primary")

    if btn_run:
        try:
            parsed_sizes = parse_input_sizes(raw_sizes_text)
            result_df = run_benchmark_suite(
                sizes=parsed_sizes,
                method=selected_method,
                trials=trials,
                recursion_limit=active_rec_limit,
                max_clubs=max_clubs,
                max_nations=max_nations,
            )
            st.session_state["benchmark_df"] = result_df
            st.session_state["benchmark_meta"] = {
                "method": selected_method,
                "trials": trials,
                "rec_limit": active_rec_limit,
                "n_count": len(parsed_sizes),
            }
            st.success(
                f"Benchmark selesai untuk **{len(parsed_sizes)} ukuran input** "
                f"(median dari **{trials} trials** per n)!"
            )
        except ValueError as err:
            st.error(f"Input tidak valid: {err}")

    saved_df: Optional[pd.DataFrame] = st.session_state.get("benchmark_df")
    saved_meta: Optional[dict] = st.session_state.get("benchmark_meta")

    if saved_df is None or saved_meta is None:
        st.info(
            "Klik tombol **🚀 Jalankan Benchmark Sekarang** di atas untuk mulai "
            "menghasilkan tabel perbandingan dan grafik *running time*."
        )
    else:
        method_used = saved_meta["method"]

        # Ringkasan temuan cepat dari hasil benchmark
        sum_cols = st.columns(3)
        valid_ratios = saved_df["Rasio (Rek/Iter)"].dropna()
        overflow_count = int(
            saved_df["Status Rekursif"]
            .astype(str)
            .str.contains("RecursionError", na=False)
            .sum()
        )
        with sum_cols[0]:
            st.metric("Jumlah Titik Uji (n)", f"{saved_meta['n_count']} ukuran")
            st.caption(f"Metode: {method_used} • {saved_meta['trials']} trials")
        with sum_cols[1]:
            if not valid_ratios.empty:
                st.metric("Rata-rata Rasio Rekursif/Iteratif", f"{valid_ratios.mean():.2f}x")
                st.caption("Nilai > 1.00x berarti rekursif lebih lambat")
            else:
                st.metric("Rata-rata Rasio Rekursif/Iteratif", "-")
                st.caption("Pilih 'Bandingkan Keduanya' untuk rasio")
        with sum_cols[2]:
            st.metric("Kasus RecursionError", f"{overflow_count} titik n")
            st.caption(f"Batas rekursi aktif saat uji: {saved_meta['rec_limit']}")

        st.divider()

        # Kontrol tampilan grafik & satuan waktu
        g_ctrl1, g_ctrl2, g_ctrl3 = st.columns([1.2, 1.1, 1.1])
        with g_ctrl1:
            unit_choice = st.radio(
                "Satuan Waktu:",
                options=["Mikrodetik (µs)", "Milidetik (ms)"],
                horizontal=True,
            )
        with g_ctrl2:
            use_log_scale = st.toggle(
                "Skala Logaritmik (Sumbu Y)",
                value=False,
                help="Membantu membaca perbedaan waktu pada n kecil sekaligus n besar.",
            )
        with g_ctrl3:
            zoom_fifa = st.toggle(
                "Zoom Skala FIFA (n <= 32)",
                value=False,
                help="Fokus ke ukuran tim liga/turnamen nyata agar selisih overhead terlihat jelas.",
            )

        is_ms = unit_choice.startswith("Milidetik")
        unit_label = "ms" if is_ms else "µs"
        divisor = 1000.0 if is_ms else 1.0

        # Render grafik perbandingan running time (Fitur Wajib #5)
        render_running_time_chart(
            df=saved_df,
            method=method_used,
            unit_label=unit_label,
            divisor=divisor,
            use_log_scale=use_log_scale,
            zoom_fifa=zoom_fifa,
        )

        # Persiapkan tabel tampilan yang rapi sesuai satuan & metode (Fitur Wajib #4)
        st.markdown("#### Tabel Perbandingan Running Time")
        display_df = saved_df.copy()
        iter_col_name = f"Iteratif ({unit_label})"
        rec_col_name = f"Rekursif ({unit_label})"
        display_df[iter_col_name] = display_df["iter_us"].apply(
            lambda v: round(v / divisor, 4) if pd.notna(v) else None
        )
        display_df[rec_col_name] = display_df["rec_us"].apply(
            lambda v: round(v / divisor, 4) if pd.notna(v) else None
        )

        base_cols = ["n", "Konteks Skala FIFA", "Total Match (M)", "Digit n!", "Notasi Ilmiah n!"]
        if method_used == "Bandingkan Keduanya":
            shown_cols = base_cols + [
                iter_col_name,
                rec_col_name,
                "Rasio (Rek/Iter)",
                "Status Iteratif",
                "Status Rekursif",
            ]
        elif method_used == "Iteratif":
            shown_cols = base_cols + [iter_col_name, "Status Iteratif"]
        else:
            shown_cols = base_cols + [rec_col_name, "Status Rekursif"]

        final_table = display_df[shown_cols]
        st.dataframe(final_table, width="stretch", hide_index=True)

        # Tombol ekspor CSV agar mudah disalin ke Excel / Laporan
        csv_bytes = final_table.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            label="📥 Unduh Tabel Benchmark (.csv)",
            data=csv_bytes,
            file_name="hasil_benchmark_aplikasi_aka.csv",
            mime="text/csv",
        )


# ===========================================================================
# TAB 3: RINGKASAN TEORI & ANALISIS (BEKAL PRESENTASI / LAPORAN)
# ===========================================================================
with tab_theory:
    st.subheader("Ringkasan Teori: Faktorial pada Penjadwalan Round-Robin")
    st.markdown(
        """
        Pada turnamen **single round-robin** dengan **n** tim, setiap tim bertemu satu sama lain
        tepat satu kali sehingga total pertandingan adalah:
        """
    )
    st.latex(r"M = \binom{n}{2} = \frac{n(n-1)}{2}")
    st.markdown(
        """
        Sementara itu, **faktorial (n!)** memodelkan banyaknya kemungkinan susunan urutan/penempatan
        **n** tim ke dalam **n** slot awal skema jadwal (*seeding*):
        """
    )
    st.latex(r"n! = \begin{cases} 1, & \text{jika } n = 0 \text{ atau } n = 1 \\ n \times (n-1)!, & \text{jika } n > 1 \end{cases}")

    theory_df = pd.DataFrame(
        [
            {
                "Aspek": "Kompleksitas Waktu (Model RAM)",
                "Faktorial Iteratif": "Θ(n) / O(n) — Best Case O(1)",
                "Faktorial Rekursif": "Θ(n) / O(n) — Best Case O(1)",
            },
            {
                "Aspek": "Kompleksitas Ruang Tambahan",
                "Faktorial Iteratif": "O(1) konstan",
                "Faktorial Rekursif": "O(n) karena call stack",
            },
            {
                "Aspek": "Overhead per Langkah",
                "Faktorial Iteratif": "Kecil (variabel & loop counter)",
                "Faktorial Rekursif": "Lebih besar (push/pop stack frame)",
            },
            {
                "Aspek": "Risiko Stack Overflow",
                "Faktorial Iteratif": "Tidak ada",
                "Faktorial Rekursif": "Ada (default Python ≈ 1000)",
            },
            {
                "Aspek": "Pemakaian math.factorial()",
                "Faktorial Iteratif": "TIDAK dipakai (perbandingan murni)",
                "Faktorial Rekursif": "TIDAK dipakai (perbandingan murni)",
            },
        ]
    )
    st.dataframe(theory_df, width="stretch", hide_index=True)

    st.info(
        "**Kenapa grafik pada n besar sedikit melengkung ke atas (bukan garis lurus murni)?**\n\n"
        "Analisis teori **O(n)** mengasumsikan setiap perkalian bernilai konstan **O(1)**. "
        "Namun pada Python, panjang bit hasil *k!* tumbuh sebesar **Θ(k log k)** (*Big Integer*), "
        "sehingga total biaya operasi bit menjadi mendekati **Θ(n² log n)**. Pada n besar, biaya "
        "perkalian Big Integer ini mendominasi overhead stack frame, sehingga selisih relatif "
        "iteratif vs rekursif cenderung mengecil. Periksa kolom *Rasio* pada tabel benchmark "
        "untuk melihat tren ini pada mesin Anda."
    )