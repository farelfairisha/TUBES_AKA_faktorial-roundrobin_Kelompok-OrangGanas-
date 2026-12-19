"""
Modul Algoritma Inti (Tugas Besar AKA - Topik 88)
=================================================
Studi kasus: Perhitungan faktorial (n!) untuk banyaknya kemungkinan susunan
urutan/penempatan n tim pada skema jadwal single round-robin berbasis dataset FIFA.

Isi modul:
1. factorial_iterative(n)          -> Algoritma iteratif O(n) waktu, O(1) ruang tambahan.
2. factorial_recursive(n)          -> Algoritma rekursif O(n) waktu, O(n) ruang call stack.
3. total_round_robin_matches(n)    -> Total pertandingan single round-robin: n(n-1)/2.
4. format_factorial_summary(n)     -> Jumlah digit & notasi ilmiah n! (aman > 4300 digit).
5. format_display_value(n, value)  -> Nilai eksak untuk n kecil, notasi ilmiah untuk n besar.
6. generate_round_robin_schedule() -> Contoh jadwal single round-robin (metode lingkaran).
7. measure_clean_median_us(...)   -> Pengukuran running time bersama (dipakai app.py & benchmark.py).
8. run_unit_tests()                -> Uji kebenaran seluruh fungsi modul ini.

Catatan penting untuk rubrik AKA:
- Fungsi bawaan `math.factorial()` TIDAK dipakai pada kedua algoritma utama agar
  perbandingan iteratif vs rekursif tetap murni Python (apple-to-apple).
- `math.factorial()` hanya dipakai di dalam `run_unit_tests()` sebagai pembanding kebenaran.
"""

import gc
import math
import sys
import time
from contextlib import contextmanager
from typing import Callable, List, Optional, Tuple

# Menyimpan batas rekursi bawaan Python (umumnya 1000) untuk bahan analisis laporan.
DEFAULT_RECURSION_LIMIT = sys.getrecursionlimit()

# Batas rekursi aman saat eksperimen agar dapat menguji n >= 1000 tanpa crash Python.
SAFE_RECURSION_LIMIT = 5000


# ---------------------------------------------------------------------------
# PENGUKURAN RUNNING TIME BERSAMA (dipakai app.py DAN benchmark.py)
# Satu sumber kebenaran agar angka di aplikasi konsisten dengan grafik laporan.
# ---------------------------------------------------------------------------
@contextmanager
def temporary_recursion_limit(limit: int):
    """Mengubah batas rekursi Python sementara lalu mengembalikannya dengan aman."""
    previous = sys.getrecursionlimit()
    try:
        sys.setrecursionlimit(int(limit))
        yield
    finally:
        sys.setrecursionlimit(previous)


def get_batch_repeats(n: int) -> int:
    """
    Banyaknya pengulangan internal per sampel timer. Pada n kecil satu panggilan hanya
    ~0,2-2 mikrodetik (mendekati resolusi timer), sehingga perlu dibatch agar stabil.
    """
    if n <= 32:
        return 500
    if n <= 100:
        return 200
    if n <= 300:
        return 50
    if n <= 1000:
        return 15
    return 5


def measure_clean_median_us(
    func: Callable[[int], int],
    n: int,
    trials: int,
    repeats: Optional[int] = None,
    recursion_limit: Optional[int] = None,
) -> Tuple[Optional[float], str]:
    """
    Mengukur waktu eksekusi per panggilan (mikrodetik) = MEDIAN dari `trials` batch,
    tiap batch menjalankan `func(n)` sebanyak `repeats` kali.
    - Warm-up dilakukan sebelum stopwatch.
    - Garbage collector dimatikan sementara selama pengukuran (mengurangi noise).
    - `recursion_limit` (opsional) hanya berlaku selama pengukuran.
    Mengembalikan (median_us, status); median_us = None jika terjadi error.
    """
    if repeats is None:
        repeats = get_batch_repeats(n)

    gc_was_enabled = gc.isenabled()
    try:
        with temporary_recursion_limit(recursion_limit or sys.getrecursionlimit()):
            for _ in range(min(repeats, 20)):
                func(n)

            gc.disable()
            samples_ns: List[float] = []
            for _ in range(trials):
                start_ns = time.perf_counter_ns()
                for _ in range(repeats):
                    func(n)
                end_ns = time.perf_counter_ns()
                samples_ns.append((end_ns - start_ns) / repeats)

        samples_ns.sort()
        return samples_ns[len(samples_ns) // 2] / 1000.0, "OK"
    except RecursionError:
        return None, "RecursionError (Stack Overflow)"
    except Exception as err:
        return None, f"Error ({type(err).__name__})"
    finally:
        if gc_was_enabled:
            gc.enable()


def _validate_non_negative_int(n: int) -> None:
    """Memastikan input n adalah bilangan bulat non-negatif (bukan bool/float/negatif)."""
    if isinstance(n, bool) or not isinstance(n, int):
        raise ValueError(f"Input n harus berupa bilangan bulat (int), diterima: {type(n).__name__}.")
    if n < 0:
        raise ValueError(f"Input n harus >= 0, diterima: {n}.")


def factorial_iterative(n: int) -> int:
    """
    Menghitung nilai n! secara iteratif menggunakan satu perulangan for.

    Kompleksitas (model RAM / biaya perkalian O(1)):
    - Waktu : O(n) (best case O(1) saat n <= 1)
    - Ruang tambahan : O(1)
    """
    _validate_non_negative_int(n)

    result = 1
    for i in range(2, n + 1):
        result *= i
    return result


def factorial_recursive(n: int) -> int:
    """
    Menghitung nilai n! secara rekursif mengikuti definisi matematis:
      n! = 1             jika n == 0 atau n == 1
      n! = n * (n - 1)!  jika n > 1

    Kompleksitas (model RAM / biaya perkalian O(1)):
    - Waktu : O(n) (best case O(1) saat n <= 1)
    - Ruang tambahan : O(n) akibat penumpukan frame pada call stack
    """
    _validate_non_negative_int(n)

    if n <= 1:
        return 1
    return n * factorial_recursive(n - 1)


def total_round_robin_matches(n: int) -> int:
    """Menghitung total pertandingan single round-robin untuk n tim: M = n(n - 1) / 2."""
    _validate_non_negative_int(n)

    if n < 2:
        return 0
    return (n * (n - 1)) // 2


def format_factorial_summary(n: int) -> Tuple[int, str]:
    """
    Menghitung (jumlah_digit, notasi_ilmiah) dari n! menggunakan math.lgamma.
    Aman dari batas konversi string 4.300 digit milik Python 3.11+ (n >= 1559).
    """
    _validate_non_negative_int(n)

    if n <= 1:
        return 1, "1"

    # log10(n!) = ln(Gamma(n + 1)) / ln(10)
    log10_val = math.lgamma(n + 1) / math.log(10)
    exponent = int(math.floor(log10_val))
    digits = exponent + 1
    mantissa = 10 ** (log10_val - exponent)

    # Antisipasi pembulatan mantissa tepat ke 10.0000 akibat presisi floating-point.
    if mantissa >= 10.0:
        mantissa /= 10.0
        exponent += 1
        digits = exponent + 1

    return digits, f"{mantissa:.4f} x 10^{exponent}"


def format_display_value(n: int, value: Optional[int], max_exact_digits: int = 24) -> str:
    """
    Mengembalikan representasi string yang ramah layar untuk n!:
    - Jika n! muat dalam `max_exact_digits`, tampilkan angka eksak bertitik/koma.
    - Jika lebih besar, tampilkan notasi ilmiah tanpa memanggil str(big_int).
    """
    _validate_non_negative_int(n)
    digits, scientific = format_factorial_summary(n)

    if value is not None and digits <= max_exact_digits:
        return f"{value:,}"
    return scientific


def generate_round_robin_schedule(teams: List[str]) -> List[List[Tuple[str, str]]]:
    """
    Menyusun satu contoh jadwal single round-robin menggunakan Circle Method.
    Jika jumlah tim ganjil, otomatis menambahkan slot 'BYE' (istirahat 1 pekan).
    """
    if len(teams) < 2:
        return []

    roster = list(teams)
    if len(roster) % 2 == 1:
        roster.append("BYE")

    num_teams = len(roster)
    num_rounds = num_teams - 1
    half = num_teams // 2
    schedule: List[List[Tuple[str, str]]] = []

    for _ in range(num_rounds):
        round_matches: List[Tuple[str, str]] = []
        for idx in range(half):
            home = roster[idx]
            away = roster[num_teams - 1 - idx]
            if home != "BYE" and away != "BYE":
                round_matches.append((home, away))
        schedule.append(round_matches)

        # Rotasi melingkar: elemen indeks 0 tetap diam sebagai poros.
        roster = [roster[0], roster[-1]] + roster[1:-1]

    return schedule


def run_unit_tests() -> None:
    """Menjalankan pengujian kebenaran seluruh fungsi di dalam algorithms.py."""
    print("=== UJI KEBENARAN ALGORITHMS.PY (TUGAS BESAR AKA TOPIK 88) ===")
    print(f"Batas rekursi default Python : {DEFAULT_RECURSION_LIMIT}")

    # 1. Verifikasi kesamaan hasil iteratif, rekursif, dan nilai referensi matematika.
    test_values = [0, 1, 2, 3, 5, 10, 20, 50, 100]
    for n in test_values:
        iter_val = factorial_iterative(n)
        rec_val = factorial_recursive(n)
        ref_val = math.factorial(n)  # Hanya untuk validasi kebenaran unit test.
        if not (iter_val == rec_val == ref_val):
            raise AssertionError(f"Hasil tidak sama pada n={n}!")

    print(f"[OK] Iteratif & Rekursif identik untuk n = {test_values}")

    # 2. Verifikasi penolakan input tidak valid (negatif, float, bool).
    invalid_inputs = [-1, -10, 3.5, True]
    for bad in invalid_inputs:
        for fn in (factorial_iterative, factorial_recursive):
            try:
                fn(bad)  # type: ignore[arg-type]
                raise AssertionError(f"{fn.__name__} seharusnya menolak input {bad!r}.")
            except ValueError:
                pass
    print(f"[OK] Validasi input tidak valid berjalan ({invalid_inputs})")

    # 3. Verifikasi ringkasan bilangan raksasa (aman di atas batas 4.300 digit).
    digits_2000, sci_2000 = format_factorial_summary(2000)
    assert digits_2000 > 4300, "Seharusnya 2000! memiliki lebih dari 4.300 digit."
    print(f"[OK] Ringkasan aman untuk n=2000 -> {digits_2000:,} digit ({sci_2000})")

    # 4. Verifikasi jadwal round-robin untuk jumlah tim genap (4) dan ganjil (5).
    for sample_teams in (
        ["Juventus", "Real Madrid", "FC Barcelona", "Napoli"],
        ["Juventus", "Real Madrid", "FC Barcelona", "Napoli", "Roma"],
    ):
        schedule = generate_round_robin_schedule(sample_teams)
        all_pairs = {frozenset(pair) for round_games in schedule for pair in round_games}
        expected_matches = total_round_robin_matches(len(sample_teams))
        assert len(all_pairs) == expected_matches, (
            f"Jumlah pasangan unik tidak cocok untuk {len(sample_teams)} tim."
        )
    print("[OK] Generator jadwal round-robin valid (uji 4 tim & 5 tim)")

    # 4b. Verifikasi helper pengukuran (nilai positif, status OK, limit rekursi pulih).
    limit_before = sys.getrecursionlimit()
    t_it, s_it = measure_clean_median_us(factorial_iterative, 50, trials=5)
    t_rc, s_rc = measure_clean_median_us(factorial_recursive, 50, trials=5, recursion_limit=SAFE_RECURSION_LIMIT)
    assert s_it == "OK" and s_rc == "OK" and t_it > 0 and t_rc > 0, "Helper pengukuran gagal."
    assert sys.getrecursionlimit() == limit_before, "Batas rekursi tidak dipulihkan."
    _, s_fail = measure_clean_median_us(factorial_recursive, 5000, trials=1, repeats=1, recursion_limit=1000)
    assert "RecursionError" in s_fail, "RecursionError seharusnya tertangkap."
    print("[OK] Helper pengukuran (median, batch, pemulihan batas rekursi, RecursionError)")

    # 5. Tampilkan contoh ringkas untuk beberapa skala tim turnamen.
    print("\n--- CONTOH RINGKASAN SKALA TIM ---")
    print(f"{'n Tim':>6} | {'Total Match M':>13} | {'Digit n!':>10} | {'Nilai / Notasi n!'}")
    print("-" * 64)
    for n in (0, 1, 4, 8, 12, 20):
        val = factorial_iterative(n)
        digits, _ = format_factorial_summary(n)
        matches = total_round_robin_matches(n)
        display_val = format_display_value(n, val)
        print(f"{n:>6} | {matches:>13,} | {digits:>10,} | {display_val}")

    print("\n[SUKSES] Semua unit test berhasil! Tahap 3 selesai.")


if __name__ == "__main__":
    try:
        run_unit_tests()
    except Exception as err:
        print(f"\n[ERROR] Unit test gagal: {type(err).__name__}: {err}", file=sys.stderr)
        sys.exit(1)