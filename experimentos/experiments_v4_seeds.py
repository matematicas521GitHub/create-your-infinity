"""E5: Sensibilidad del warm start a 5 semillas independientes (warm y cold)
contra la MISMA referencia determinista de 10M orbitas del paquete.
Replica verbatim audit_warmstart.py, parametrizando la semilla de
extent_auto/semilla_atractor/cold-init. Genera warmstart_seeds.json con
medianas, CV inter-semilla y valores individuales."""
import json, math, sys
import numpy as np

sys.path.insert(0, "/home/z/my-project/scripts")
from audit_warmstart import (_map_clifford, _map_dejong, _map_tinkerbell,
                             paso, W, H, NITER, REF_N)

WARM_SEEDS = [7, 101, 202, 303, 404]

def extent_auto_seed(mapa, params, n=150_000, pasos=30, margen=0.08, seed=7):
    rng = np.random.default_rng(seed)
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

def semilla_atractor_seed(nube, n_objetivo, seed=11):
    x, y = nube
    piezas_x, piezas_y, total = [x], [y], x.size
    rng = np.random.default_rng(seed)
    while total < n_objetivo:
        piezas_x.append(x + rng.normal(0, 1e-6, x.size))
        piezas_y.append(y + rng.normal(0, 1e-6, y.size))
        total += x.size
    return np.concatenate(piezas_x)[:n_objetivo], np.concatenate(piezas_y)[:n_objetivo]

def densidad_seed(mapa, params, xlim, ylim, n_puntos, init=None, seed=7):
    if init is not None:
        x, y = semilla_atractor_seed(init, n_puntos, seed)
    else:
        rng = np.random.default_rng(seed)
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
    p = p / p.sum(); q = q / q.sum()
    tv = 0.5 * np.abs(p - q).sum()
    hel = math.sqrt(max(0.0, 1.0 - np.sqrt(p * q).sum()))
    fx = p.sum(axis=0); fqx = q.sum(axis=0)
    fy = p.sum(axis=1); fqy = q.sum(axis=1)
    w1x = np.abs(fx.cumsum() - fqx.cumsum()).sum()
    w1y = np.abs(fy.cumsum() - fqy.cumsum()).sum()
    return tv, hel, w1x, w1y

atractores = {
    "Clifford": (_map_clifford, (-1.4, 1.6, 1.0, 0.7)),
    "De Jong": (_map_dejong, (1.4, -2.3, 2.4, -2.1)),
    "Tinkerbell": (_map_tinkerbell, (0.9, -0.6, 2.0, 0.5)),
}

res = {}
for nombre, (mapa, params) in atractores.items():
    print(f"== {nombre}: referencia 10M (determinista, seed 7) ==", flush=True)
    xlim, ylim, _ = extent_auto_seed(mapa, params, seed=7)
    ref = densidad_seed(mapa, params, xlim, ylim, REF_N, seed=7)
    pr = ref / ref.sum()
    filas_w, filas_c = [], []
    for s in WARM_SEEDS:
        # variar TAMBIÉN la nube de auto-encuadre (extent_auto) por semilla:
        # el warm start completo depende de (extent_auto, jitter, settling)
        _, _, nube = extent_auto_seed(mapa, params, seed=s)
        wm = densidad_seed(mapa, params, xlim, ylim, 150_000, init=nube, seed=s)
        tw, hw, w1x, w1y = metricas(wm / wm.sum(), pr)
        filas_w.append(dict(seed=s, TV=float(tw), Hellinger=float(hw),
                            W1x=float(w1x), W1y=float(w1y)))
        cm = densidad_seed(mapa, params, xlim, ylim, 180_000, seed=s)
        tc, hc, w1xc, w1yc = metricas(cm / cm.sum(), pr)
        filas_c.append(dict(seed=s, TV=float(tc), Hellinger=float(hc),
                            W1x=float(w1xc), W1y=float(w1yc)))
        print(f"  seed {s}: warm TV={tw:.4f} H={hw:.4f} W1={w1x:.2f}/{w1y:.2f} | "
              f"cold TV={tc:.4f} H={hc:.4f} W1={w1xc:.2f}/{w1yc:.2f}", flush=True)

    def resumen(filas):
        med = {k: float(np.median([f[k] for f in filas]))
               for k in ("TV", "Hellinger", "W1x", "W1y")}
        cv = {k: float(np.std([f[k] for f in filas]) / np.mean([f[k] for f in filas]))
              for k in ("TV", "Hellinger", "W1x", "W1y") if np.mean([f[k] for f in filas]) > 0}
        return dict(median=med, cv_seeds=cv, n_seeds=len(filas), filas=filas)

    res[nombre] = dict(warm=resumen(filas_w), cold=resumen(filas_c), n_ref=REF_N)
    m = res[nombre]["warm"]["median"]
    print(f"  -> warm median TV={m['TV']:.4f} H={m['Hellinger']:.4f} "
          f"W1={m['W1x']:.2f}/{m['W1y']:.2f}", flush=True)

out = "/home/z/my-project/scripts/tmp/warmstart_seeds.json"
json.dump(dict(warm_seeds=WARM_SEEDS, protocol="pipeline verbatim audit_warmstart, "
               "referencia determinista seed 7", resultados=res), open(out, "w"), indent=1)
print("\nGuardado:", out)
