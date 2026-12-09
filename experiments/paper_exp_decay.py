"""Curvas de supervivencia |A_k| + ajuste del modelo de coste
T = alpha*(W*H) + beta*sum_k |A_k|  vs  modelo de plano completo T ~ c*W*H*k_max.
Correr SIN otra carga CPU (mide tiempos)."""
import sys, time, json
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
import numpy as np
import matplotlib
matplotlib.use("Agg")
import f33_core as F
from f33_core import META, RAICES_CUBICAS, _paso_newton, _paso_halley


def escape_con_registro(mapa, z0, C, R2, max_iter, power=2.0):
    """Variante instrumentada del kernel activo: devuelve (M, vivo, conteos |A_k|)."""
    idx = np.arange(z0.size)
    Z = z0.ravel().copy()
    C_arr = C if np.ndim(C) > 0 else None
    Cc = C_arr.ravel() if C_arr is not None else C
    Me = np.full(z0.size, float(max_iter), np.float32)
    logR = 0.5 * np.log(R2)
    lp = np.log(max(float(power), 2.0))
    conteos = []
    with np.errstate(all="ignore"):
        for k in range(max_iter):
            if idx.size == 0:
                break
            conteos.append(idx.size)
            Zn = mapa(Z, Cc)
            mag2 = Zn.real * Zn.real + Zn.imag * Zn.imag
            esc = mag2 > R2
            if esc.any():
                gidx = idx[esc]
                mag = np.sqrt(mag2[esc])
                Me[gidx] = (k + 1) - np.log(np.log(mag) / logR) / lp
                queda = ~esc
                idx = idx[queda]
                Z = Zn[queda]
                if C_arr is not None:
                    Cc = Cc[queda]
            else:
                Z = Zn
    return Me.reshape(z0.shape), conteos


def kernel_y_args(tipo, W, H, k_max):
    """Construye (fn_lambda) equivalente a generar_fractal para la familia activa."""
    m = META[tipo]
    kernel = m["kernel"]
    cx, cy, s = m["view"]
    xlim = (cx - s / 2, cx + s / 2)
    ylim = (cy - s * H / (2 * W), cy + s * H / (2 * W))
    if not m.get("exact_view"):
        xlim, ylim = F.fit_view(xlim, ylim, W, H)
    xs = np.linspace(xlim[0], xlim[1], W)
    ys = np.linspace(ylim[0], ylim[1], H)
    plano = xs[None, :] + 1j * ys[:, None]
    if kernel == "escape":
        cpar = complex(*m.get("c", (0, 0))) if "c" in m["params"] else plano
        z0 = plano if tipo == "Julia" else np.zeros_like(plano)
        pot = float(m.get("d", 3)) if tipo == "Multibrot" else 2.0
        mapas = {
            "Mandelbrot": lambda Z, C: Z * Z + C,
            "Julia": lambda Z, C: Z * Z + C,
            "Burning Ship": lambda Z, C: (np.abs(Z.real) + 1j * np.abs(Z.imag)) ** 2 + C,
            "Tricorn": lambda Z, C: np.conj(Z) ** 2 + C,
            "Celtic": lambda Z, C: np.abs((Z * Z).real) + 1j * (Z * Z).imag + C,
            "Buffalo": lambda Z, C: np.abs((Z * Z).real) + 1j * np.abs((Z * Z).imag) + C,
            "Multibrot": lambda Z, C: Z ** 3 + C,
        }
        return lambda: escape_con_registro(mapas[tipo], z0, cpar, 4.0, k_max, pot)
    return None


# Para simplificar y homogeneizar, usamos solo la familia escape (7 fractales)
# más Newton/Halley con registro de convergencia.
FRACTALES = ["Mandelbrot", "Julia", "Burning Ship", "Tricorn", "Celtic", "Buffalo", "Multibrot"]
RESOLUCIONES = [(400, 280), (800, 560), (1100, 770)]
K_MAXS = [60, 150, 300]


def newton_halley_con_registro(paso, z0, max_iter, raices):
    idx = np.arange(z0.size)
    Z = z0.ravel().copy()
    Me = np.full(z0.size, float(max_iter), np.float32)
    conteos = []
    with np.errstate(all="ignore"):
        for k in range(max_iter):
            if idx.size == 0:
                break
            conteos.append(idx.size)
            Zn, _f = paso(Z)
            Zn = np.where(np.isfinite(Zn), Zn, 1e6)
            conv = np.abs(Zn - Z) < 1e-9
            if conv.any():
                Me[idx[conv]] = k + 1
                queda = ~conv
                idx = idx[queda]
                Z = Zn[queda]
            else:
                Z = Zn
    return Me.reshape(z0.shape), conteos


def main():
    filas = []
    curvas = {}
    for tipo in FRACTALES:
        for (W, H) in RESOLUCIONES:
            for k_max in K_MAXS:
                fn = kernel_y_args(tipo, W, H, k_max)
                if fn is None:
                    continue
                t0 = time.time()
                _M, conteos = fn()
                T = time.time() - t0
                WH = W * H
                suma = float(np.sum(conteos))
                filas.append(dict(fractal=tipo, W=W, H=H, k_max=k_max, T=T, WH=WH,
                                  suma_A=suma, WHxk=WH * k_max, pasos=len(conteos)))
                print(f"{tipo:14s} {W}x{H} k={k_max:4d}  T={T:.3f}s  sum|A|={suma:.3e}", flush=True)
                if W == 800 and k_max == META[tipo]["iter"] and tipo in ("Mandelbrot", "Julia", "Tricorn"):
                    curvas[tipo] = conteos
    # Newton y Halley (convergencia) a defaults
    for nombre, paso in [("Newton", _paso_newton), ("Halley", _paso_halley)]:
        m = META[nombre]
        cx, cy, s = m["view"]
        W, H = 800, 560
        xlim = (cx - s / 2, cx + s / 2); ylim = (cy - s * H / (2 * W), cy + s * H / (2 * W))
        xlim, ylim = F.fit_view(xlim, ylim, W, H)
        xs = np.linspace(xlim[0], xlim[1], W); ys = np.linspace(ylim[0], ylim[1], H)
        plano = xs[None, :] + 1j * ys[:, None]
        for k_max in [m["iter"], 150, 300]:
            t0 = time.time()
            _M, conteos = newton_halley_con_registro(paso, plano, k_max, RAICES_CUBICAS)
            T = time.time() - t0
            filas.append(dict(fractal=nombre, W=W, H=H, k_max=k_max, T=T, WH=W * H,
                              suma_A=float(np.sum(conteos)), WHxk=W * H * k_max, pasos=len(conteos)))
            print(f"{nombre:14s} 800x560 k={k_max:4d}  T={T:.3f}s  sum|A|={np.sum(conteos):.3e}", flush=True)
            if k_max == m["iter"] and nombre == "Newton":
                curvas["Newton"] = conteos

    # ajuste de modelos por minimos cuadrados
    T = np.array([f["T"] for f in filas])
    WH = np.array([f["WH"] for f in filas], float)
    SA = np.array([f["suma_A"] for f in filas], float)
    WHk = np.array([f["WHxk"] for f in filas], float)

    def fit(X, y, nombres):
        Xc = np.vstack([X, np.ones_like(y)]).T
        sol, res, *_ = np.linalg.lstsq(Xc, y, rcond=None)
        yh = Xc @ sol
        ss_res = float(((y - yh) ** 2).sum())
        ss_tot = float(((y - y.mean()) ** 2).sum())
        r2 = 1.0 - ss_res / ss_tot
        return dict(coefs=dict(zip(nombres, map(float, sol))), R2=float(r2))

    modelo_activo = fit(SA, T, ["sum_Ak", "intercepto"])
    modelo_plano = fit(WHk, T, ["WH*k", "intercepto"])
    modelo_doble = fit(np.vstack([WH, SA]), T, ["WH", "sum_Ak"]) if False else None
    # modelo doble con intercepto
    Xd = np.vstack([WH, SA, np.ones_like(T)]).T
    sol_d, *_ = np.linalg.lstsq(Xd, T, rcond=None)
    yhd = Xd @ sol_d
    r2_d = 1.0 - float(((T - yhd) ** 2).sum()) / float(((T - T.mean()) ** 2).sum())
    modelo_doble = dict(coefs=dict(zip(["WH", "sum_Ak", "intercepto"], map(float, sol_d))), R2=float(r2_d))

    salida = dict(filas=filas, curvas=curvas, modelos=dict(
        activo=modelo_activo, plano=modelo_plano, doble=modelo_doble))
    json.dump(salida, open(str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/tmp/decay_fit.json", "w"), indent=1)
    print("MODELO ACTIVO (sum|A_k|):", modelo_activo)
    print("MODELO PLANO (WH*k_max): ", modelo_plano)
    print("MODELO DOBLE (WH+sum|A|):", modelo_doble)


if __name__ == "__main__":
    main()
