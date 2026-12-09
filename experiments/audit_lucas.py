"""V4: benchmark Lucas corregido con medianas + IQR sobre repeticiones
INTERCALADAS (round-robin por metodo), para llenar tab:lucas_benchmark.
Columnas: paridad de C(25,12) (por llamada) y triangulo completo n=1024
(por corrida). IQR = Q75-Q25."""
import math, time, json
import numpy as np

REPS = 15
OUT = str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/tmp/lucas_iqr.json"
n_t, k_t = 1024, None

# --- metodos de paridad (por llamada) ---
def parity_comb():
    return math.comb(25, 12) & 1

def parity_lucas_py():
    n, k = 25, 12
    return 1 if (k & ~n) == 0 else 0

# --- triangulo completo n=1024 ---
def tri_lucas_py():
    n = 1024; cnt = 0
    for r in range(n):
        for c in range(r + 1):
            if (c & ~r) == 0:
                cnt += 1
    return cnt

def tri_lucas_np():
    n = 1024
    idx = np.arange(n, dtype=np.int64)
    total = 0
    for r in range(0, n, 64):          # bloques de 64 filas
        N = idx[r:r+64][:, None]; K = idx[None, :]
        total += ((K & ~N) == 0).sum()
    return int(total)

def tri_dp_py():
    n = 1024; row = [1]; cnt = 1
    for r in range(1, n):
        prev = row; row = [1] * (r + 1)
        for c in range(1, r):
            row[c] = prev[c - 1] ^ prev[c]
        cnt += sum(row)
    return cnt

def tri_dp_np():
    n = 1024
    row = np.ones(1, dtype=np.int8); cnt = 1
    for r in range(1, n):
        row = np.concatenate(([1], row[:-1] ^ row[1:], [1])) if r > 1 else np.array([1, 1], dtype=np.int8)
        cnt += int(row.sum())
    return cnt

# verificacion de conteo impar: 3^14 para n=16384; para n=1024=2^10 -> 3^10
assert tri_lucas_py() == 3**10, tri_lucas_py()
assert tri_lucas_np() == 3**10
assert tri_dp_py() == 3**10
assert int(tri_dp_np()) == 3**10
print("verificacion: todas las construcciones dan 3^10 =", 3**10, "impares (n=1024)")

def cronometra_bloque(fn, llamadas):
    t0 = time.perf_counter()
    for _ in range(llamadas):
        fn()
    return (time.perf_counter() - t0) / llamadas

def cronometra_corrida(fn):
    t0 = time.perf_counter()
    fn()
    return time.perf_counter() - t0

def med_iqr(v):
    a = np.array(v); return float(np.median(a)), float(np.percentile(a, 75) - np.percentile(a, 25))

# paridades: bloques de 20000 llamadas, 15 reps intercaladas
parity_methods = {"math.comb(n,k) & 1": (parity_comb, 20000), "Lucas bitwise (pure Python)": (parity_lucas_py, 20000)}
parity_times = {m: [] for m in parity_methods}
for _ in range(REPS):
    for m, (fn, calls) in parity_methods.items():
        parity_times[m].append(cronometra_bloque(fn, calls))

tri_methods = {"Lucas bitwise (pure Python)": tri_lucas_py, "Lucas bitwise (NumPy, SIMD)": tri_lucas_np,
               "Pascal DP (Python loop)": tri_dp_py, "Pascal DP (NumPy vectorized)": tri_dp_np}
tri_times = {m: [] for m in tri_methods}
for _ in range(REPS):
    for m, fn in tri_methods.items():
        tri_times[m].append(cronometra_corrida(fn))

res = {}
print(f"\n{'metodo':32s} {'paridad C(25,12)':>18s} {'triangulo n=1024':>18s}")
rows = {
    "math.comb(n,k) & 1": (parity_times["math.comb(n,k) & 1"], None),
    "Lucas bitwise (pure Python)": (parity_times["Lucas bitwise (pure Python)"], tri_times["Lucas bitwise (pure Python)"]),
    "Lucas bitwise (NumPy, SIMD)": (None, tri_times["Lucas bitwise (NumPy, SIMD)"]),
    "Pascal DP (Python loop)": (None, tri_times["Pascal DP (Python loop)"]),
    "Pascal DP (NumPy vectorized)": (None, tri_times["Pascal DP (NumPy vectorized)"]),
}
for m, (pt, tt) in rows.items():
    cellp = cellt = "---"
    if pt:
        med, iqr = med_iqr(pt)
        cellp = f"{med*1e9:.0f} ns [{iqr*1e9:.0f}]"
        res[m] = dict(parity_s=f"{med:.3e}", parity_iqr=f"{iqr:.3e}")
    if tt:
        med, iqr = med_iqr(tt)
        unit = "ms" if med < 1 else "s"
        cellt = f"{med*1e3:.1f} ms [{iqr*1e3:.1f}]" if med < 1 else f"{med:.2f} s [{iqr:.2f}]"
        res.setdefault(m, {}).update(triangle_s=f"{med:.3e}", triangle_iqr=f"{iqr:.3e}")
    print(f"{m:32s} {cellp:>18s} {cellt:>18s}")

json.dump(res, open(OUT, "w"), indent=1)
print("\nGuardado:", OUT)
