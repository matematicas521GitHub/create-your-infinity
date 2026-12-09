"""Extras de integracion para el articulo final:
(a) M8: artefacto del defecto pre-fix en Magnet 1 — replica el kernel compacto
    con avance desde estado obsoleto (pre-fix) vs post-fix (Z_next) vs referencia
    de plano completo; mide max|Delta mu|. Verifica el valor <=99.75 del paper.
(b) M14: tamano de efecto r-biserial por familia (1 - 2U1/(n1*n2), MW-U sobre
    log-tiempos).
(c) M14a: IC parametrico vs IC bootstrap percentil (2000) por familia/kernel —
    maxima diferencia para la nota al pie de Tab. 5.
"""
import csv, json, math
from collections import defaultdict
import numpy as np

OUT = str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/tmp/fidelity_prefixfix.json"

# ---------- (a) Magnet 1: referencia plano completo vs compacto post-fix vs pre-fix ----------
W, H, ITER, R2, EPS = 800, 560, 200, 1e4, 1e-6
x0, x1, y0, y1 = -2.0, 2.0, -1.4, 1.4   # view (0,0,4.0)
xs = np.linspace(x0, x1, W)
ys = np.linspace(y0, y1, H)
X, Y = np.meshgrid(xs, ys)
C = X + 1j * Y
Cf = C.ravel()

def full_plane():
    Me = np.full(Cf.size, float(ITER), np.float32)
    Z = np.zeros_like(Cf)
    logR = 0.5 * np.log(R2)
    with np.errstate(all="ignore"):
        for k in range(ITER):
            num = Z * Z + Cf - 1
            den = 2 * Z + Cf - 2
            Zn = (num / den) ** 2
            Zn = np.where(np.isfinite(Zn), Zn, 1e6)
            mag2 = Zn.real**2 + Zn.imag**2
            esc = mag2 > R2
            conv = np.abs(Zn - 1) < EPS
            recien = (Me == ITER) & (esc | conv)
            mag = np.sqrt(mag2)
            vals = np.where(esc, (k + 1) - np.log(np.log(mag) / logR) / np.log(2.0), k + 1)
            Me[recien] = vals[recien]
            Z = np.where(esc | conv, Z, Zn)   # congelados: no se actualizan
    return Me

def compacto(prefijo=False):
    vivo = np.ones(Cf.size, bool)
    idx = np.where(vivo)[0]
    Z = np.zeros(idx.size, np.complex128)
    Cc = Cf[idx]
    Me = np.full(Cf.size, float(ITER), np.float32)
    logR = 0.5 * np.log(R2)
    with np.errstate(all="ignore"):
        for k in range(ITER):
            if idx.size == 0:
                break
            num = Z * Z + Cc - 1
            den = 2 * Z + Cc - 2
            Zn = (num / den) ** 2
            Zn = np.where(np.isfinite(Zn), Zn, 1e6)
            mag2 = Zn.real**2 + Zn.imag**2
            esc = mag2 > R2
            conv = np.abs(Zn - 1) < EPS
            if esc.any():
                gidx = idx[esc]
                mag = np.sqrt(mag2[esc])
                Me[gidx] = (k + 1) - np.log(np.log(mag) / logR) / np.log(2.0)
            if conv.any():
                Me[idx[conv]] = k + 1
            salir = esc | conv
            avanzado = Zn if not prefijo else Z       # pre-fix: estado obsoleto
            if salir.any():
                queda = ~salir
                idx = idx[queda]; Z = avanzado[queda]; Cc = Cc[queda]
            else:
                Z = avanzado
    return Me

ref = full_plane()
post = compacto(prefijo=False)
pre = compacto(prefijo=True)
d_post = float(np.abs(post - ref).max())
d_pre = float(np.abs(pre - ref).max())
n_dif_pre = int((pre != ref).sum())
print(f"Magnet 1 (800x560, iter=200): max|post-fix - full| = {d_post}  (bit-exacto: {d_post == 0})")
print(f"                              max|pre-fix  - full| = {d_pre:.2f} mu-units en {n_dif_pre} pixeles")
json.dump(dict(fractal="Magnet 1", view=[0.0, 0.0, 4.0], iter=ITER, W=W, H=H,
               max_abs_diff_postfix=d_post, max_abs_diff_prefix=d_pre,
               pixels_differing_prefix=n_dif_pre), open(OUT, "w"), indent=1)
print("Guardado:", OUT)

# ---------- (b) r-biserial por familia ----------
data = defaultdict(lambda: defaultdict(list))
with open(str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/tmp/bench_50runs.csv") as f:
    for row in csv.DictReader(f):
        data[row["fractal"]][row["kernel"]].append(float(row["seconds"]))

def mwu_u(x, y):
    x = np.log(np.asarray(x)); y = np.log(np.asarray(y))
    n1, n2 = len(x), len(y); allv = np.concatenate([x, y])
    order = np.argsort(allv, kind="mergesort"); r = np.empty(len(allv))
    r[order] = np.arange(1, len(allv) + 1)
    sa = np.sort(allv); i = 0
    while i < len(sa):
        j = i
        while j + 1 < len(sa) and abs(sa[j+1] - sa[i]) < 1e-15: j += 1
        if j > i:
            r[np.isin(allv, sa[i:j+1])] = (i + j) / 2 + 1
        i = j + 1
    U1 = r[:n1].sum() - n1 * (n1 + 1) / 2
    return U1

print("\n== (b) r-biserial por familia (MW-U sobre log-tiempos) ==")
rrs = {}
for fr in sorted(data):
    tf = np.array(data[fr]["full_plane"]); ta = np.array(data[fr]["active_set"])
    U1 = mwu_u(tf, ta)
    rrb = 1 - 2 * U1 / (len(tf) * len(ta))   # >0 => active mas rapido
    rrs[fr] = rrb
    print(f"{fr:22s} r_rb={rrb:+.3f}")
acc = [v for fr, v in rrs.items() if v > 0.1]
print(f"aceleradas (16): r_rb en [{min(rrs[f] for f in rrs if rrs[f]>0.1):.2f}, {max(rrs.values()):.2f}]; Popcorn r_rb={rrs['Popcorn']:+.3f}")

# ---------- (c) IC parametrico vs bootstrap ----------
print("\n== (c) IC parametrico vs bootstrap percentil (2000) ==")
rng = np.random.default_rng(42)
maxdiff = 0.0
for fr in sorted(data):
    for kern in ("full_plane", "active_set"):
        a = np.array(data[fr][kern])
        ci_p = 1.96 * a.std(ddof=1) / math.sqrt(len(a))
        means = [a[rng.integers(0, len(a), len(a))].mean() for _ in range(2000)]
        lo, hi = np.percentile(means, [2.5, 97.5])
        ci_b = (hi - lo) / 2
        maxdiff = max(maxdiff, abs(ci_p - ci_b))
print(f"max |CI_param - CI_boot| = {maxdiff:.3f} s sobre 38 configuraciones")
json.dump(dict(rbiserial=rrs, max_ci_diff_s=maxdiff), open(str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/tmp/efecto_ci.json", "w"), indent=1)
