"""Piloto del Algoritmo 3 (política de compactación adaptativa) del manuscrito.

Escenas (800x560, protocolo del benchmark):
  1. Mandelbrot vista estándar, k_max=150  (META: view -0.6,0,3.2)
  2. Mandelbrot vista profunda (valle de caballitos: centro -0.745+0.113j, s=0.06), k_max=300
  3. Newton z^3-1, k_max=300 (cap alto: |A_k| casi constante -> compactar cada k es overhead)
  4. Popcorn (control Clase 3: sin conjunto de escape; Algoritmo 3 no aplicable)

Variantes:
  A = kernel publicado (compacta cada iteracion)  -> f33_core._escape_kernel / _newton_halley_kernel
  B = Algoritmo 3 adaptativo (m_min=1, m_max=10, rho_min=0.95; compactacion diferida,
      Me capturado en la iteracion de escape => salida bit-exacta, se verifica)

Tambien mide el plano completo por escena como referencia.
N=50 por variante y escena, intercalado A/B/Full para equilibrar deriva termica.
Salida: scripts/tmp/pilot_alg3.json + log consola.
"""
import sys, time, json, math
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
import numpy as np
from scipy.stats import mannwhitneyu, t as tdist
import f33_core as F
from f33_core import META, RAICES_CUBICAS, _paso_newton

W, H = 800, 560
N = 50
R2 = 4.0
RHO_MIN, M_MIN, M_MAX = 0.95, 1, 10


def plano_view(cx, cy, s):
    xlim = (cx - s / 2, cx + s / 2)
    ylim = (cy - s * H / (2 * W), cy + s * H / (2 * W))
    if not (abs(cx) < 1e-12 and abs(cy) < 1e-12):
        pass  # fit_view solo ajusta aspecto; se aplica igual que en el motor
    xlim, ylim = F.fit_view(xlim, ylim, W, H)
    xs = np.linspace(xlim[0], xlim[1], W)
    ys = np.linspace(ylim[0], ylim[1], H)
    return xs[None, :] + 1j * ys[:, None]


# ---------------- variante B: escape con Algoritmo 3 ----------------
def escape_adaptivo(mapa, z0, C, R2, max_iter, power=2.0, rho_min=RHO_MIN, m_min=M_MIN, m_max=M_MAX):
    C_var = np.ndim(C) > 0
    Z = z0.ravel().copy()
    Cc = C.ravel().copy() if C_var else C
    n = z0.size
    idx = np.arange(n)
    Me = np.full(n, float(max_iter), np.float32)
    dead = np.zeros(n, bool)
    logR = 0.5 * np.log(R2)
    lp = np.log(max(float(power), 2.0))
    cur_alive = n
    prev_alive = n
    next_m = 0          # Algoritmo 3: k=0 -> m_0=1
    compactions = 0
    with np.errstate(all="ignore"):
        for k in range(max_iter):
            if cur_alive == 0:
                break
            Zn = mapa(Z, Cc)
            mag2 = Zn.real * Zn.real + Zn.imag * Zn.imag
            esc = (mag2 > R2) & ~dead          # mascara LOCAL del arreglo (compactado)
            if esc.any():
                gidx = idx[esc]                # indices ABSOLUTOS en Me (como el kernel publicado)
                mag = np.sqrt(mag2[esc])
                Me[gidx] = (k + 1) - np.log(np.log(mag) / logR) / lp
                dead[esc] = True
                cur_alive -= int(esc.sum())
            Z = Zn
            if k == next_m:
                keep = ~dead
                Z = Z[keep]
                if C_var:
                    Cc = Cc[keep]
                dead = dead[keep]
                idx = idx[keep]
                compactions += 1
                if cur_alive == 0:
                    next_m = max_iter           # |A_{k-1}|=0 -> m_k = k_max (sin mas compactacion)
                else:
                    rho = cur_alive / prev_alive
                    if rho < rho_min:
                        m = 1
                    elif rho >= 1 - 1e-12:
                        m = m_max
                    else:
                        m = min(m_max, max(m_min, math.ceil(1.0 / (1.0 - rho))))
                    next_m = k + m
                prev_alive = cur_alive
    vivo = np.zeros(n, bool)
    vivo[idx[~dead]] = True
    escape_adaptivo.last_compactions = compactions
    return Me.reshape(z0.shape), vivo.reshape(z0.shape), compactions


# ---------------- variante B: Newton con Algoritmo 3 ----------------
def newton_adaptivo(z0, paso, max_iter, raices, eps=1e-9, rho_min=RHO_MIN, m_min=M_MIN, m_max=M_MAX):
    Z = z0.ravel().copy()
    n = z0.size
    idx = np.arange(n)
    Me = np.full(n, float(max_iter), np.float32)
    basin = np.zeros(n, np.int8)
    dead = np.zeros(n, bool)
    cur_alive = n
    prev_alive = n
    next_m = 0
    compactions = 0
    with np.errstate(all="ignore"):
        for k in range(max_iter):
            if cur_alive == 0:
                break
            Zn, _ = paso(Z)
            Zn = np.where(np.isfinite(Zn), Zn, 1e6)
            conv = (np.abs(Zn - Z) < eps) & ~dead   # mascara LOCAL
            if conv.any():
                gidx = idx[conv]                    # indices ABSOLUTOS en Me/basin
                Me[gidx] = k + 1
                dist = np.stack([np.abs(Z[conv] - r) for r in raices], axis=0)
                basin[gidx] = np.argmin(dist, axis=0)
                dead[conv] = True
                cur_alive -= int(conv.sum())
            Z = Zn
            if k == next_m:
                keep = ~dead
                Z = Z[keep]
                dead = dead[keep]
                idx = idx[keep]
                compactions += 1
                if cur_alive == 0:
                    next_m = max_iter
                else:
                    rho = cur_alive / prev_alive
                    if rho < rho_min:
                        m = 1
                    elif rho >= 1 - 1e-12:
                        m = m_max
                    else:
                        m = min(m_max, max(m_min, math.ceil(1.0 / (1.0 - rho))))
                    next_m = k + m
                prev_alive = cur_alive
    vivo = np.zeros(n, bool)
    vivo[idx[~dead]] = True
    newton_adaptivo.last_compactions = compactions
    return Me.reshape(z0.shape), vivo.reshape(z0.shape), basin.reshape(z0.shape), compactions


# ---------------- plano completo (referencia) ----------------
def escape_full(mapa, z0, C, R2, max_iter, power=2.0):
    C_var = np.ndim(C) > 0
    Z = z0.ravel().copy()
    Cc = C.ravel() if C_var else C
    n = z0.size
    Me = np.full(n, float(max_iter), np.float32)
    logR = 0.5 * np.log(R2)
    lp = np.log(max(float(power), 2.0))
    with np.errstate(all="ignore"):
        for k in range(max_iter):
            Zn = mapa(Z, Cc)
            mag2 = Zn.real * Zn.real + Zn.imag * Zn.imag
            esc = (mag2 > R2) & np.isfinite(mag2)
            if esc.any():
                gidx = np.flatnonzero(esc)
                mag = np.sqrt(mag2[esc])
                Me[gidx] = np.minimum(Me[gidx], (k + 1) - np.log(np.log(mag) / logR) / lp)
            Z = Zn
    return Me.reshape(z0.shape)


def newton_full(z0, paso, max_iter, raices, eps=1e-9):
    Z = z0.ravel().copy()
    n = z0.size
    Me = np.full(n, float(max_iter), np.float32)
    basin = np.zeros(n, np.int8)
    with np.errstate(all="ignore"):
        for k in range(max_iter):
            Zn, _ = paso(Z)
            Zn = np.where(np.isfinite(Zn), Zn, 1e6)
            conv = np.abs(Zn - Z) < eps
            if conv.any():
                gidx = np.flatnonzero(conv)
                Me[gidx] = np.minimum(Me[gidx], k + 1)
                dist = np.stack([np.abs(Z[gidx] - r) for r in raices], axis=0)
                basin[gidx] = np.argmin(dist, axis=0)
            Z = Zn
    return Me.reshape(z0.shape), basin.reshape(z0.shape)


# ---------------- escenas ----------------
def escenas():
    scenes = []
    # 1. Mandelbrot estandar
    m = META["Mandelbrot"]
    z0 = np.zeros((H, W), complex)
    C = plano_view(*m["view"])
    mapa = lambda Z, C_: Z * Z + C_
    scenes.append(dict(
        nombre="Mandelbrot estandar (k_max=150)",
        A=lambda: F._escape_kernel(mapa, z0, C, R2, 150)[0],
        B=lambda: escape_adaptivo(mapa, z0, C, R2, 150),
        F=lambda: escape_full(mapa, z0, C, R2, 150),
        check=lambda: (
            np.array_equal(F._escape_kernel(mapa, z0, C, R2, 150)[0], escape_adaptivo(mapa, z0, C, R2, 150)[0])
            and np.array_equal(F._escape_kernel(mapa, z0, C, R2, 150)[1], escape_adaptivo(mapa, z0, C, R2, 150)[1])),
        tipo="escape"))
    # 2. Mandelbrot profundo (seahorse valley)
    s_deep = 0.06
    C2 = plano_view(-0.745, 0.113, s_deep)
    scenes.append(dict(
        nombre="Mandelbrot profundo (-0.745+0.113j, s=0.06, k_max=300)",
        A=lambda: F._escape_kernel(mapa, z0, C2, R2, 300)[0],
        B=lambda: escape_adaptivo(mapa, z0, C2, R2, 300),
        F=lambda: escape_full(mapa, z0, C2, R2, 300),
        check=lambda: (
            np.array_equal(F._escape_kernel(mapa, z0, C2, R2, 300)[0], escape_adaptivo(mapa, z0, C2, R2, 300)[0])
            and np.array_equal(F._escape_kernel(mapa, z0, C2, R2, 300)[1], escape_adaptivo(mapa, z0, C2, R2, 300)[1])),
        tipo="escape"))
    # 3. Newton k_max=300
    paso = _paso_newton
    zN = plano_view(*META["Newton"]["view"])
    scenes.append(dict(
        nombre="Newton z^3-1 (k_max=300)",
        A=lambda: F._newton_halley_kernel(zN, paso, 300, RAICES_CUBICAS)[0],
        B=lambda: newton_adaptivo(zN, paso, 300, RAICES_CUBICAS),
        F=lambda: newton_full(zN, paso, 300, RAICES_CUBICAS),
        check=lambda: (
            np.array_equal(F._newton_halley_kernel(zN, paso, 300, RAICES_CUBICAS)[0], newton_adaptivo(zN, paso, 300, RAICES_CUBICAS)[0])
            and np.array_equal(F._newton_halley_kernel(zN, paso, 300, RAICES_CUBICAS)[2], newton_adaptivo(zN, paso, 300, RAICES_CUBICAS)[2])),
        tipo="newton"))
    # 4. Popcorn (control, sin escape)
    mP = META["Popcorn"]
    cx, cy, s = mP["view"]
    xlimP = (cx - s / 2, cx + s / 2)
    ylimP = (cy - s * H / (2 * W), cy + s * H / (2 * W))
    xlimP, ylimP = F.fit_view(xlimP, ylimP, W, H)
    scenes.append(dict(
        nombre="Popcorn (control Clase 3, sin escape)",
        A=lambda: F._popcorn(W, H, xlimP, ylimP, 1.0, n_iter=36),
        B=lambda: F._popcorn(W, H, xlimP, ylimP, 1.0, n_iter=36),
        F=None,
        check=None,
        tipo="popcorn"))
    return scenes


def stats(x):
    x = np.asarray(x, float)
    se = x.std(ddof=1) / math.sqrt(len(x))
    ci = tdist.ppf(0.975, len(x) - 1) * se
    return dict(mean=float(x.mean()), ci95=float(ci), median=float(np.median(x)))


def main():
    out = {"protocolo": dict(W=W, H=H, N=N, rho_min=RHO_MIN, m_min=M_MIN, m_max=M_MAX,
                             variante_A="kernel publicado (compacta cada iteracion)",
                             variante_B="Algoritmo 3 (compactacion diferida)"),
           "escenas": []}
    for sc in escenas():
        print(f"\n== {sc['nombre']} ==", flush=True)
        bitexact = None
        if sc["check"] is not None:
            bitexact = bool(sc["check"]())
            print(f"   bit-exact A vs B: {bitexact}", flush=True)
        tA, tB, tF = [], [], []
        for r in range(N):
            t0 = time.perf_counter(); sc["A"](); tA.append(time.perf_counter() - t0)
            t0 = time.perf_counter(); sc["B"](); tB.append(time.perf_counter() - t0)
            if sc["F"] is not None:
                t0 = time.perf_counter(); sc["F"](); tF.append(time.perf_counter() - t0)
            if r % 10 == 0:
                print(f"   rep {r}/{N}  A={tA[-1]:.3f}s B={tB[-1]:.3f}s", flush=True)
        # compactions de B (una corrida de registro)
        if sc["tipo"] == "escape":
            sc["B"]()
            res_comp = escape_adaptivo.last_compactions
        elif sc["tipo"] == "newton":
            sc["B"]()
            res_comp = newton_adaptivo.last_compactions
        else:
            res_comp = None
        sA, sB, sF = stats(tA), stats(tB), (stats(tF) if tF else None)
        p = mannwhitneyu(tA, tB, alternative="two-sided").pvalue if (sc["tipo"] != "popcorn") else None
        res = dict(escena=sc["nombre"], A=sA, B=sB, Full=sF,
                   ratio_A_sobre_B=float(np.median(tA) / np.median(tB)),
                   p_mannwhitney=(float(p) if p is not None else None),
                   bit_exact=bitexact,
                   compactaciones_B=res_comp)
        out["escenas"].append(res)
        print(f"   A med={sA['median']:.3f}s  B med={sB['median']:.3f}s  "
              f"A/B={res['ratio_A_sobre_B']:.3f}  p={p}", flush=True)
        if sF:
            print(f"   Full med={sF['median']:.3f}s  (A/Full={sA['median']/sF['median']:.3f}, "
                  f"B/Full={sB['median']/sF['median']:.3f})", flush=True)
    with open(str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/tmp/pilot_alg3.json", "w") as f:
        json.dump(out, f, indent=2)
    print("\nJSON escrito: scripts/tmp/pilot_alg3.json", flush=True)


if __name__ == "__main__":
    main()
