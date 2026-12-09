"""Box-counting de conjuntos de Julia por iteración inversa (método del paper).
- Muestreo: z <- ±sqrt(z-c) desde el punto fijo repulsor beta (skip=100).
- Rejilla 4096x4096 en [-1.6,1.6]^2; escalas eps en {2,4,6,8,12,16,24,32,48,64,96,128} (12 escalas).
- D = pendiente de log N(eps) vs log(1/eps); IC por bootstrap (50 remuestras).
- Validación: Ruelle 1982: D(J_c) = 1 + |c|^2/(4 ln 2) + o(|c|^2) para |c| pequeño.
No mide tiempos -> puede correr concurrente con el benchmark."""
import json
import numpy as np

G = 4096                      # rejilla fina
EPS_LIST = [2, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128]
N_POINTS = 2 ** 21            # ~2.1M puntos
SKIP = 100
DOM = 1.6                     # dominio [-DOM, DOM]^2
N_BOOT = 50

CS = [0.0, 0.1, -0.1, 0.2, -0.2, 0.3, -1.0 + 0.0j, 1j, -0.75 + 0.0j]


def beta_repulsor(c):
    """Punto fijo repulsor de z^2+c: beta = (1+sqrt(1-4c))/2 (rama compleja)."""
    return (1.0 + np.sqrt(np.complex128(1.0 - 4.0 * c))) / 2.0


def muestrear(c, n=N_POINTS, skip=SKIP, seed=0):
    """Órbitas inversas z <- ±sqrt(z-c) desde beta; devuelve (x, y) sobre J_c."""
    rng = np.random.default_rng(seed)
    z = np.full(n, complex(beta_repulsor(c)), dtype=complex)
    with np.errstate(all="ignore"):
        for _ in range(skip):
            s = np.where(rng.random(n) < 0.5, 1.0, -1.0)
            z = s * np.sqrt(z - c)
    ok = np.isfinite(z)
    return z[ok].real, z[ok].imag


def indices_finos(x, y):
    ix = np.clip(((x + DOM) / (2 * DOM) * G).astype(np.int64), 0, G - 1)
    iy = np.clip(((y + DOM) / (2 * DOM) * G).astype(np.int64), 0, G - 1)
    return ix, iy


def n_eps(ix, iy, eps):
    """N(eps): cajas ocupadas de lado eps celdas finas."""
    bx = ix // eps
    by = iy // eps
    gb = G // eps
    flat = by * gb + bx
    return np.unique(flat).size


def dimencion(x, y, n_boot=N_BOOT, seed=1):
    """(D, R2, sd_bootstrap) de la regresión log N(eps) ~ log(1/eps)."""
    ix, iy = indices_finos(x, y)
    log_inv = -np.log(np.array(EPS_LIST, float))
    log_n = np.array([np.log(n_eps(ix, iy, e)) for e in EPS_LIST], float)
    A = np.vstack([log_inv, np.ones_like(log_inv)]).T
    sol, *_ = np.linalg.lstsq(A, log_n, rcond=None)
    D, b = sol
    yh = A @ sol
    ss_res = float(((log_n - yh) ** 2).sum())
    ss_tot = float(((log_n - log_n.mean()) ** 2).sum())
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else float("nan")
    rng = np.random.default_rng(seed)
    ds = []
    for _ in range(n_boot):
        idx = rng.choice(len(x), size=len(x) // 2, replace=False)
        solb, *_ = np.linalg.lstsq(A, [np.log(n_eps(ix[idx], iy[idx], e)) for e in EPS_LIST], rcond=None)
        ds.append(float(solb[0]))
    ds = np.array(ds)
    return float(D), float(r2), float(ds.std()), float(ds.mean())


def ruelle(c):
    """D = 1 + |c|^2/(4 ln 2) + o(|c|^2) (Ruelle 1982, |c| pequeño)."""
    return 1.0 + (abs(c) ** 2) / (4.0 * np.log(2.0))


def main():
    resultados = []
    for c in CS:
        x, y = muestrear(c)
        D, r2, sd, db = dimencion(x, y)
        resultados.append(dict(c=str(c), n_puntos=int(len(x)), D=round(D, 4), R2=round(r2, 5),
                               sd_boot=round(sd, 4), D_boot_mean=round(db, 4),
                               D_ruelle=round(ruelle(c), 4) if abs(c) <= 0.35 else None))
        print(f"c={c}: D={D:.4f} (sd {sd:.4f})  R2={r2:.5f}  Ruelle={resultados[-1]['D_ruelle']}  pts={len(x)}", flush=True)

    json.dump(resultados, open(str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/tmp/boxcount_results.json", "w"), indent=1)

    curvas = {}
    for c in [0.0, 0.2, -0.2, 1j, -1.0 + 0.0j]:
        x, y = muestrear(c)
        ix, iy = indices_finos(x, y)
        curvas[str(c)] = {str(e): int(n_eps(ix, iy, e)) for e in EPS_LIST}
    json.dump(curvas, open(str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/tmp/boxcount_curvas.json", "w"), indent=1)
    print("listo boxcount")


if __name__ == "__main__":
    main()
