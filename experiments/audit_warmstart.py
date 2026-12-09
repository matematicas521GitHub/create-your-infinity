"""V3: metricas de distribucion TV / Hellinger / 1-Wasserstein entre densidades
warm-start (150k) y cold-start (180k) contra una referencia de 10M orbitas,
replicando VERBATIM el pipeline del notebook 3.3 (_extent_auto seed 7,
_semilla_atractor jitter sigma=1e-6 seed 11, _densidad bincount por paso,
n_iter=140, 800x560). Llena tab:warm_start_metrics del manuscrito.

Convenciones (declaradas): p=dens/dens.sum() sobre conteos crudos;
TV = 0.5*sum|p-q|; Hellinger = sqrt(1 - sum sqrt(p*q)); W1 por marginales
en unidades de pixel (sum_k |F_p(k)-F_q(k)|, paso=1 pixel).
"""
import json, math
import numpy as np

W, H, NITER = 800, 560, 140
REF_N = 10_000_000
OUT = str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/tmp/warmstart_metrics.json"

def _map_clifford(x, y, a):
    a, b, c, d = a
    return np.sin(a * y) + c * np.cos(a * x), np.sin(b * x) + d * np.cos(b * y)

def _map_dejong(x, y, a):
    a, b, c, d = a
    return np.sin(a * y) - np.cos(b * x), np.sin(c * x) - np.cos(d * y)

def _map_tinkerbell(x, y, a):
    a, b, c, d = a
    return x * x - y * y + a * x + b * y, 2 * x * y + c * x + d * y

def paso(mapa, params, x, y):
    x, y = mapa(x, y, params)
    x = np.nan_to_num(np.clip(x, -1e6, 1e6), nan=0.0)
    y = np.nan_to_num(np.clip(y, -1e6, 1e6), nan=0.0)
    return x, y

def extent_auto(mapa, params, n=150_000, pasos=30, margen=0.08):
    rng = np.random.default_rng(7)
    x = rng.uniform(-1, 1, n); y = rng.uniform(-1, 1, n)
    nube = None
    with np.errstate(all="ignore"):
        for _ in range(pasos):
            x, y = paso(mapa, params, x, y)
        vivo = (np.abs(x) < 1e3) & (np.abs(y) < 1e3)
        if vivo.sum() >= 500:
            x, y = x[vivo], y[vivo]
            for _ in range(20):
                x, y = paso(mapa, params, x, y)
            ok2 = (np.abs(x) < 1e3) & (np.abs(y) < 1e3)
            nube = (x[ok2], y[ok2])
    xa, xb = np.percentile(x, [1, 99]); ya, yb = np.percentile(y, [1, 99])
    mx, my = margen * (xb - xa), margen * (yb - ya)
    return (xa - mx, xb + mx), (ya - my, yb + my), nube

def semilla_atractor(nube, n_objetivo):
    x, y = nube
    piezas_x, piezas_y, total = [x], [y], x.size
    rng = np.random.default_rng(11)
    while total < n_objetivo:
        piezas_x.append(x + rng.normal(0, 1e-6, x.size))
        piezas_y.append(y + rng.normal(0, 1e-6, y.size))
        total += x.size
    return np.concatenate(piezas_x)[:n_objetivo], np.concatenate(piezas_y)[:n_objetivo]

def densidad(mapa, params, xlim, ylim, n_puntos, init=None):
    if init is not None:
        x, y = semilla_atractor(init, n_puntos)
    else:
        rng = np.random.default_rng(7)
        x = rng.uniform(-0.5, 0.5, n_puntos); y = rng.uniform(-0.5, 0.5, n_puntos)
    dens = np.zeros(H * W, np.int32)
    x0, x1 = xlim; y0, y1 = ylim
    sx = (W - 1) / (x1 - x0); sy = (H - 1) / (y1 - y0)
    with np.errstate(all="ignore"):
        for _ in range(NITER):
            x, y = paso(mapa, params, x, y)
            ix = ((x - x0) * sx).astype(np.int64)
            iy = ((y - y0) * sy).astype(np.int64)
            ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
            dens += np.bincount(iy[ok] * W + ix[ok], minlength=H * W)[: H * W]
    return dens.reshape(H, W)

def metricas(p, q):
    """TV, Hellinger y W1 (marginales x,y en pixels) entre distribuciones p,q."""
    p = p / p.sum(); q = q / q.sum()
    tv = 0.5 * np.abs(p - q).sum()
    hel = math.sqrt(max(0.0, 1.0 - np.sqrt(p * q).sum()))
    fx = p.sum(axis=0); fqx = q.sum(axis=0)
    fy = p.sum(axis=1); fqy = q.sum(axis=1)
    w1x = np.abs(fx.cumsum() - fqx.cumsum()).sum()      # en pixels
    w1y = np.abs(fy.cumsum() - fqy.cumsum()).sum()
    return tv, hel, w1x, w1y

atractores = {
    "Clifford": (_map_clifford, (-1.4, 1.6, 1.0, 0.7)),
    "De Jong": (_map_dejong, (1.4, -2.3, 2.4, -2.1)),
    "Tinkerbell": (_map_tinkerbell, (0.9, -0.6, 2.0, 0.5)),
}
res = {}
for nombre, (mapa, params) in atractores.items():
    xlim, ylim, nube = extent_auto(mapa, params)
    warm = densidad(mapa, params, xlim, ylim, 150_000, init=nube)
    cold = densidad(mapa, params, xlim, ylim, 180_000)
    ref = densidad(mapa, params, xlim, ylim, REF_N)
    pw = warm / warm.sum(); pc = cold / cold.sum(); pr = ref / ref.sum()
    tw, hw, w1xw, w1yw = metricas(pw, pr)
    tc, hc, w1xc, w1yc = metricas(pc, pr)
    res[nombre] = dict(
        warm_vs_ref=dict(TV=float(tw), Hellinger=float(hw), W1x=float(w1xw), W1y=float(w1yw)),
        cold_vs_ref=dict(TV=float(tc), Hellinger=float(hc), W1x=float(w1xc), W1y=float(w1yc)),
        n_ref=REF_N,
    )
    print(f"{nombre:11s} warm vs ref: TV={tw:.4f} H={hw:.4f} W1x={w1xw:.2f}px W1y={w1yw:.2f}px")
    print(f"{'':11s} cold vs ref: TV={tc:.4f} H={hc:.4f} W1x={w1xc:.2f}px W1y={w1yc:.2f}px", flush=True)

json.dump(res, open(OUT, "w"), indent=1)
print("\nGuardado:", OUT)
print("\n== LaTeX para tab:warm_start_metrics (rows: attractor, variante) ==")
for nombre, r in res.items():
    for var, key in (("warm (150k)", "warm_vs_ref"), ("cold (180k)", "cold_vs_ref")):
        m = r[key]
        print(f"{nombre} & {var} & {m['TV']:.4f} & {m['Hellinger']:.4f} & {m['W1x']:.2f} / {m['W1y']:.2f}\\\\")
