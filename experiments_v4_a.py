"""Lote rápido v4:
E1 Shapiro-Wilk (crudo vs log) sobre bench_50runs.csv, 12 familias Contraste 1.
E3 Lucas: barrido n=512..4096 (Lucas NumPy vs Pascal DP NumPy) + jitter instrumental.
E6 box-counting: refit con escalas divisoras {2,4,8,16,32,64,128} vs 12 escalas.
Salida: experiments_v4_a.json"""
import json, math, csv, time, statistics, sys
import numpy as np
from scipy import stats

sys.path.insert(0, "/home/z/my-project/scripts")
out = {}

# ---------- E1: Shapiro-Wilk ----------
FAM12 = ["Mandelbrot", "Julia", "Burning Ship", "Tricorn", "Multibrot", "Celtic",
         "Buffalo", "Nova", "Magnet 1", "Newton", "Halley", "Phoenix"]
rows = list(csv.DictReader(open("/home/z/my-project/scripts/tmp/bench_50runs.csv")))
shapiro = {}
for fam in FAM12:
    raw = [float(r["seconds"]) for r in rows
           if r["fractal"] == fam and r["kernel"] == "full_plane"]
    st_r, p_r = stats.shapiro(raw)
    st_l, p_l = stats.shapiro(np.log(raw))
    shapiro[fam] = dict(n=len(raw), p_raw=round(float(p_r), 5),
                        p_log=round(float(p_l), 5),
                        rej_raw=bool(p_r < 0.05), rej_log=bool(p_l < 0.05))
n_rej_raw = sum(v["rej_raw"] for v in shapiro.values())
n_rej_log = sum(v["rej_log"] for v in shapiro.values())
out["shapiro"] = dict(per_family=shapiro, n_reject_raw=n_rej_raw, n_reject_log=n_rej_log,
                      claim="raw 9/12 reject; log 0/12")
print(f"E1 Shapiro: raw rechaza {n_rej_raw}/12 | log rechaza {n_rej_log}/12 "
      f"(claim del texto: 9/12 y 0/12)")

# ---------- E3a: jitter instrumental ----------
N = 1000
acc = np.empty(N)
for i in range(N):
    t0 = time.perf_counter(); acc[i] = time.perf_counter() - t0
jit_sd = float(np.std(acc) * 1e9)
out["jitter_ns"] = dict(sd=jit_sd, n=N, claim="~8 ns")
print(f"E3a jitter perf_counter: SD={jit_sd:.1f} ns (claim del texto: ~8 ns)")

# ---------- E3b: barrido Lucas vs Pascal NumPy ----------
from paper_exp_lucas import triangulo_numpy
def pascal_dp_np(n):
    row = np.ones(1, dtype=np.int8); cnt = 1
    for r in range(1, n):
        row = np.array([1, 1], dtype=np.int8) if r == 1 else \
            np.concatenate(([1], row[:-1] ^ row[1:], [1]))
        cnt += int(row.sum())
    return cnt
sweep = {}
for n in (512, 1024, 2048, 4096):
    reps = 5
    ts = []
    for _ in range(reps):
        t0 = time.perf_counter(); bm = triangulo_numpy(n); ts.append(time.perf_counter() - t0)
    tl = float(np.median(ts))
    # Pascal DP NumPy
    ts = []
    for _ in range(reps):
        t0 = time.perf_counter(); pm = pascal_dp_np(n); ts.append(time.perf_counter() - t0)
    tp = float(np.median(ts))
    sweep[n] = dict(lucas_ms=round(tl * 1e3, 2), pascal_ms=round(tp * 1e3, 2),
                    ratio=round(tp / tl, 2))
    print(f"E3b n={n}: Lucas {tl*1e3:.2f} ms | Pascal {tp*1e3:.2f} ms | ratio {tp/tl:.2f}x")
out["lucas_sweep"] = sweep

# ---------- E6: refit con escalas divisoras ----------
curvas = json.load(open("/home/z/my-project/scripts/tmp/boxcount_curvas.json"))
ALL = [2, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128]
DIV = [2, 4, 8, 16, 32, 64, 128]
def fit(cvals, scales):
    xs = [math.log(4096 / e) for e in scales]
    ys = [math.log(cvals[str(e)]) for e in scales]
    n = len(xs); sx = sum(xs); sy = sum(ys)
    sxy = sum(a * b for a, b in zip(xs, ys)); sxx = sum(a * a for a in xs)
    s2 = n * sxx - sx * sx
    b = (n * sxy - sx * sy) / s2
    a = (sy - b * sx) / n
    r2 = 1 - sum((y - (a + b * x)) ** 2 for x, y in zip(xs, ys)) / \
         sum((y - sy / n) ** 2 for y in ys)
    return b, r2
refit = {}
for c, cv in curvas.items():
    dall, rall = fit(cv, ALL); ddiv, rdiv = fit(cv, DIV)
    refit[c] = dict(D_all12=round(dall, 4), D_div7=round(ddiv, 4),
                    delta=round(ddiv - dall, 4), R2_div=round(rdiv, 5))
    print(f"E6 c={c}: D_all12={dall:.4f} D_div={ddiv:.4f} delta={ddiv-dall:+.4f}")
out["boxcount_scales"] = dict(scales_div=DIV, fit=refit)

# ---------- E7: resolución operativa = refit dejando-una-escala-fuera ----------
loso = {}
for c, cv in curvas.items():
    deltas = []
    for skip in ALL:
        scales = [e for e in ALL if e != skip]
        d, _ = fit(cv, scales)
        dall, _ = fit(cv, ALL)
        deltas.append(abs(d - dall))
    loso[c] = dict(max_delta_D=round(max(deltas), 4),
                   mean_delta_D=round(float(np.mean(deltas)), 4))
    print(f"E7 c={c}: LOSO max|ΔD|={max(deltas):.4f} medio={np.mean(deltas):.4f}")
out["boxcount_loso_resolution"] = loso

# ---------- E8: r_rb por familia desde el CSV (convención declarada) ----------
from scipy.stats import mannwhitneyu
rrb = {}
for fam in FAM12 + ["Lyapunov", "Clifford", "De Jong", "Tinkerbell",
                    "Popcorn", "Helecho de Barnsley", "Triangulo Sierpinski"]:
    a = [float(r["seconds"]) for r in rows if r["fractal"] == fam and r["kernel"] == "active_set"]
    f = [float(r["seconds"]) for r in rows if r["fractal"] == fam and r["kernel"] == "full_plane"]
    if len(a) < 10 or len(f) < 10:
        continue
    U, p = mannwhitneyu(a, f, alternative="two-sided")
    rrb[fam] = dict(r_rb=round(2 * U / (len(a) * len(f)) - 1, 3), p=float(f"{p:.3g}"))
out["rrb_declared_convention"] = rrb
print("E8 r_rb (negativo = activo más rápido):")
for k, v in rrb.items():
    print(f"   {k}: {v['r_rb']} (p={v['p']})")

json.dump(out, open("/home/z/my-project/scripts/tmp/experiments_v4_a.json", "w"), indent=1)
print("\nGuardado: experiments_v4_a.json")
