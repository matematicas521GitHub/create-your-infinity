"""Verificaciones de auditoria V1/V2/V5/V7/V8 sobre los datos liberados.
V1: Wilcoxon por familia (log-tiempos emparejados) + Holm; y Mann-Whitney (muestras
    independientes, estructura correcta) como contraste.
V2: regresion por familia T ~ alpha*W_s + beta*WH (OLS, IC bootstrap de alpha,
    adj R2, LOFO rel RMSE) -> filas LaTeX para tab:family_fit.
V5: fraccion impar Pascal mod 2 ( ground truth vs texto C6(i)).
V7: fila Julia de tab:benchmark recomputada desde el CSV.
V8: mediana de los 19 speedups y ratio agregado.
"""
import csv, json, math
import numpy as np
from collections import defaultdict

TMP = str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/tmp"

# ---------- V1: pruebas por familia ----------
data = defaultdict(lambda: defaultdict(list))
with open(f"{TMP}/bench_50runs.csv") as f:
    for row in csv.DictReader(f):
        data[row["fractal"]][row["kernel"]].append(float(row["seconds"]))

def wilcoxon_signed(x, y):
    """Wilcoxon signed-rank bilateral sobre diferencias d=x-y (emparejamiento por indice)."""
    d = np.log(np.asarray(x)) - np.log(np.asarray(y))
    d = d[d != 0]
    n = len(d)
    if n == 0:
        return 1.0, 0.0
    order = np.argsort(np.abs(d), kind="mergesort")
    absd_sorted = np.abs(d)[order]
    midranks = np.empty(n)
    i = 0
    while i < n:
        j = i
        while j + 1 < n and abs(absd_sorted[j+1] - absd_sorted[i]) < 1e-15:
            j += 1
        midranks[i:j+1] = (i + j) / 2 + 1
        i = j + 1
    ranks = np.empty(n); ranks[order] = midranks
    Wp = ranks[d > 0].sum(); Wm = ranks[d < 0].sum()
    W = min(Wp, Wm)
    mu = n * (n + 1) / 4
    _, counts = np.unique(np.abs(d).round(12), return_counts=True)
    ties = counts[counts > 1]
    var = n * (n + 1) * (2 * n + 1) / 24 - (ties ** 3 - ties).sum() / 48
    z = (W - mu) / math.sqrt(var)
    p = 2 * (0.5 * math.erfc(abs(z) / math.sqrt(2)))
    return p, W

def mann_whitney(x, y):
    """U de Mann-Whitney bilateral, normal approx con correccion por empates."""
    x = np.log(np.asarray(x)); y = np.log(np.asarray(y))
    n1, n2 = len(x), len(y)
    allv = np.concatenate([x, y])
    order = np.argsort(allv, kind="mergesort")
    ranks = np.empty(len(allv)); ranks[order] = np.arange(1, len(allv) + 1)
    # midranks
    sa = np.sort(allv); i = 0
    while i < len(sa):
        j = i
        while j + 1 < len(sa) and abs(sa[j+1] - sa[i]) < 1e-15:
            j += 1
        if j > i:
            m = (i + j) / 2 + 1
            sel = np.isclose(allv, sa[i:j+1][:1], rtol=0, atol=1e-15)
            ranks[np.isclose(allv[:, None], sa[None, i:j+1], rtol=0, atol=1e-15).any(axis=1)] = m
            i = j + 1
        else:
            i += 1
    R1 = ranks[:n1].sum()
    U1 = R1 - n1 * (n1 + 1) / 2
    mu = n1 * n2 / 2
    _, counts = np.unique(np.round(allv, 12), return_counts=True)
    ties = counts[counts > 1]
    N = n1 + n2
    var = n1 * n2 / 12 * ((N + 1) - (ties**3 - ties).sum() / (N * (N - 1)))
    z = (U1 - mu) / math.sqrt(var)
    p = 2 * (0.5 * math.erfc(abs(z) / math.sqrt(2)))
    return p

familes = sorted({fr for fr, k in data.items()})
sp_med = {}
for fr in familes:
    tf, ta = np.array(data[fr]["full_plane"]), np.array(data[fr]["active_set"])
    sp_med[fr] = np.median(tf) / np.median(ta)

print("== V1: pruebas por familia (H0: diferencia cero) ==")
pw = {fr: wilcoxon_signed(data[fr]["full_plane"], data[fr]["active_set"])[0] for fr in familes}
pm = {fr: mann_whitney(data[fr]["full_plane"], data[fr]["active_set"]) for fr in familes}

def holm(pvals):
    orden = sorted(pvals, key=lambda k: pvals[k])
    m = len(orden); rej = {}; prev = 0.0
    for i, k in enumerate(orden):
        alpha_i = 0.05 / (m - i)
        rej[k] = pvals[k] <= alpha_i
    return rej

rej_w = holm(pw); rej_m = holm(pm)
surv_w = [fr for fr in familes if rej_w[fr]]; surv_m = [fr for fr in familes if rej_m[fr]]
print(f"Wilcoxon emparejado + Holm: {len(surv_w)} familias rechazan H0")
print(f"Mann-Whitney + Holm:        {len(surv_m)} familias rechazan H0")
print("no rechazan (Wilcoxon):", [fr for fr in familes if not rej_w[fr]])
print("no rechazan (MW):      ", [fr for fr in familes if not rej_m[fr]])
print("claim del manuscrito: 17 sobreviven Holm; Barnsley y Popcorn nulos")

# ---------- V2: regresion por familia ----------
d = json.load(open(f"{TMP}/decay_fit.json"))
rows = d["filas"]
escape = ["Mandelbrot", "Julia", "Burning Ship", "Tricorn", "Celtic", "Buffalo", "Multibrot"]
class2 = ["Newton", "Halley"]
print("\n== V2: regresion por familia (T ~ a*W_s + b*WH) ==")

def ols(X, y):
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    yhat = X @ beta
    ss_res = ((y - yhat) ** 2).sum(); ss_tot = ((y - y.mean()) ** 2).sum()
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else float("nan")
    n, p = X.shape
    adj = 1 - (1 - r2) * (n - 1) / (n - p - 1) if n - p - 1 > 0 else float("nan")
    return beta, r2, adj

def lofo_rmse(rows_all, held):
    train = [r for r in rows_all if r["fractal"] in held] if False else None
def lofo_global(held_fractals):
    train = [r for r in rows if r["fractal"] not in held_fractals]
    X = np.array([[r["suma_A"], r["WH"]] for r in train]); y = np.array([r["T"] for r in train])
    b, *_ = ols(X, y)
    test = [r for r in rows if r["fractal"] in held_fractals]
    Xe = np.array([[r["suma_A"], r["WH"]] for r in test]); ye = np.array([r["T"] for r in test])
    pred = Xe @ b
    return math.sqrt(((pred - ye) ** 2).mean()) / ye.mean()

laTex = []
for fr in escape:
    rs = [r for r in rows if r["fractal"] == fr]
    X = np.array([[r["suma_A"], r["WH"]] for r in rs]); y = np.array([r["T"] for r in rs])
    (a, b), r2, adj = ols(X, y)
    # IC bootstrap 95% de alpha (2000 remuestreos de filas)
    rng = np.random.default_rng(42)
    n = len(rs); alphas = []
    for _ in range(2000):
        idx = rng.integers(0, n, n)
        try:
            bb, *_ = ols(X[idx], y[idx]); alphas.append(bb[0])
        except Exception:
            pass
    lo, hi = np.percentile(alphas, [2.5, 97.5])
    lofo = lofo_global({fr})
    laTex.append(f"{fr} & ${a*1e6:.2f}$ & ${(lo*1e6):.2f},{(hi*1e6):.2f}$ & ${b*1e3:.3f}$ & {adj:.3f} & {lofo:.2f}\\\\")
    print(f"  {fr:14s} alpha={a*1e6:6.2f}us [{lo*1e6:.2f},{hi*1e6:.2f}]  beta={b*1e3:6.3f}ms  adjR2={adj:.4f}  LOFOrel={lofo:.2f}")

rs2 = [r for r in rows if r["fractal"] in class2]
X = np.array([[r["suma_A"], r["WH"]] for r in rs2]); y = np.array([r["T"] for r in rs2])
(a, b), r2, adj = ols(X, y)
print(f"  Clase2 pooled  alpha={a*1e6:6.2f}us  beta={b*1e3:6.3f}ms  adjR2={adj:.4f} (n={len(rs2)}, df={len(rs2)-3})")
print("  W_s Newton/Halley vs k_max:", [(r["k_max"], f"{r['suma_A']:.3e}") for r in rs2 if r["fractal"]=="Newton"])

print("\n== LaTeX rows para tab:family_fit ==")
print("\n".join(laTex))

# ---------- V5: fraccion impar ----------
print("\n== V5: fraccion impar Pascal mod 2 ==")
n = 16384
odd_total = 3**14
tri_cells = n * (n + 1) // 2
print(f"3^14 = {odd_total}; celdas triangulo C(16385,2) = {tri_cells}; fraccion = {odd_total/tri_cells:.4%}")
print(f"3^14/2^14 = {odd_total/2**14:.2f}  (el texto dice '≈ 1/21 = {1/21:.4f}') -> identidad FALSA")
print(f"fraccion sobre el cuadrado completo 2^28: {odd_total/2**28:.4%}")

# ---------- V7/V8 ----------
print("\n== V7/V8: fila Julia y agregados ==")
tf = np.array(data["Julia"]["full_plane"]); ta = np.array(data["Julia"]["active_set"])
ci = lambda a: 1.96 * a.std(ddof=1) / math.sqrt(len(a))
print(f"Julia full: mean={tf.mean():.2f}±{ci(tf):.2f}  med={np.median(tf):.2f}; active: mean={ta.mean():.2f}±{ci(ta):.2f} med={np.median(ta):.2f}")
sps = np.array([sp_med[fr] for fr in familes])
tot_f = sum(np.median(np.array(data[fr]["full_plane"])) for fr in familes)
tot_a = sum(np.median(np.array(data[fr]["active_set"])) for fr in familes)
print(f"mediana de 19 speedups = {np.median(sps):.2f}; ratio agregado = {tot_f/tot_a:.2f}; max = {sps.max():.2f} ({familes[int(np.argmax(sps))]})")
print(f"tabla dice: 0.54±0.00 / 0.08±0.00, med 0.54/0.08, x6.56; total x1.83; mediana x2.24")
