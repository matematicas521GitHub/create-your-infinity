"""Fidelidad numerica: (a) equivalencia bit-exacta kernels activo vs plano
completo para las 12 familias iterativas; (b) Lyapunov float32 vs float64;
(c) determinismo y equivalencia del warm start. Correr SIN otra carga CPU."""
import sys, json, time
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
import numpy as np
import matplotlib
matplotlib.use("Agg")
import f33_core as F
from f33_core import META, RAICES_CUBICAS, _paso_newton, _paso_halley, _lyapunov

# ---------- referencias de plano completo (copian la 3.2) ----------
def ref_escape(mapa, z0, C, R2, max_iter, power=2.0):
    Z = z0.copy()
    vivo = np.ones(Z.shape, bool)
    M = np.full(Z.shape, float(max_iter), np.float32)
    logR = 0.5 * np.log(R2)
    lp = np.log(max(float(power), 2.0))
    with np.errstate(all="ignore"):
        for k in range(max_iter):
            Z = np.where(vivo, mapa(Z, C), Z)
            mag2 = Z.real * Z.real + Z.imag * Z.imag
            esc = vivo & (mag2 > R2)
            if esc.any():
                mag = np.sqrt(mag2[esc])
                M[esc] = (k + 1) - np.log(np.log(mag) / logR) / lp
                vivo &= ~esc
                if not vivo.any(): break
    return M, vivo

def ref_phoenix(z0, cpar, p, max_iter):
    R = float(np.clip((abs(cpar) + 2.0) / max(0.2, 1.0 - 2.0 * abs(p)), 2.0, 60.0))
    R2 = R * R
    Z = z0.copy(); Zp = np.zeros_like(Z)
    vivo = np.ones(Z.shape, bool)
    M = np.full(Z.shape, float(max_iter), np.float32)
    with np.errstate(all="ignore"):
        for k in range(max_iter):
            Zn = Z * Z + cpar + p * Zp
            Zp = np.where(vivo, Z, Zp)
            Z = np.where(vivo, Zn, Z)
            mag2 = Z.real * Z.real + Z.imag * Z.imag
            esc = vivo & (mag2 > R2)
            if esc.any():
                mag = np.sqrt(mag2[esc])
                M[esc] = (k + 1) - np.log2(np.log2(mag))
                vivo &= ~esc
                if not vivo.any(): break
    return M, vivo

def ref_nova(C, R, max_iter, p=3, eps=1e-6):
    Z = np.ones_like(C)
    vivo = np.ones(C.shape, bool)
    M = np.full(C.shape, float(max_iter), np.float32)
    with np.errstate(all="ignore"):
        for k in range(max_iter):
            g = (Z**p - 1) / (p * Z**(p - 1))
            Zn = Z - R * g + C
            Zn = np.where(np.isfinite(Zn), Zn, 1e6)
            dz = np.abs(Zn - Z)
            Z = np.where(vivo, Zn, Z)
            conv = vivo & (dz < eps)
            M[conv] = k + 1
            vivo &= ~conv
            if not vivo.any(): break
    return M, vivo

def ref_magnet(C, max_iter, R2=1e4, eps=1e-6):
    Z = np.zeros_like(C)
    vivo = np.ones(C.shape, bool)
    M = np.full(C.shape, float(max_iter), np.float32)
    logR = 0.5 * np.log(R2)
    with np.errstate(all="ignore"):
        for k in range(max_iter):
            num = Z * Z + C - 1
            den = 2 * Z + C - 2
            Zn = (num / den) ** 2
            Zn = np.where(np.isfinite(Zn), Zn, 1e6)
            Z = np.where(vivo, Zn, Z)
            mag2 = Z.real * Z.real + Z.imag * Z.imag
            esc = vivo & (mag2 > R2)
            conv = vivo & (np.abs(Z - 1) < eps)
            if esc.any():
                mag = np.sqrt(mag2[esc])
                M[esc] = (k + 1) - np.log(np.log(mag) / logR) / np.log(2.0)
            M[conv] = k + 1
            vivo &= ~(esc | conv)
            if not vivo.any(): break
    return M, vivo

def ref_newton_halley(z0, paso, max_iter, raices, eps=1e-9):
    Z = z0.copy()
    vivo = np.ones(Z.shape, bool)
    M = np.full(Z.shape, float(max_iter), np.float32)
    basin = np.zeros(Z.shape, np.int8)
    with np.errstate(all="ignore"):
        for k in range(max_iter):
            Zn, _f = paso(Z)
            Zn = np.where(np.isfinite(Zn), Zn, 1e6)
            dz = np.abs(Zn - Z)
            Z = np.where(vivo, Zn, Z)
            conv = vivo & (dz < eps)
            if conv.any():
                M[conv] = k + 1
                dist = np.stack([np.abs(Z[conv] - r) for r in raices], axis=0)
                basin[conv] = np.argmin(dist, axis=0)
                vivo &= ~conv
                if not vivo.any(): break
    return M, vivo, basin

def plano(tipo, W, H):
    m = META[tipo]
    cx, cy, s = m["view"]
    xlim = (cx - s / 2, cx + s / 2)
    ylim = (cy - s * H / (2 * W), cy + s * H / (2 * W))
    if not m.get("exact_view"):
        xlim, ylim = F.fit_view(xlim, ylim, W, H)
    xs = np.linspace(xlim[0], xlim[1], W)
    ys = np.linspace(ylim[0], ylim[1], H)
    return xs[None, :] + 1j * ys[:, None]

def main():
    W, H = 800, 560
    filas = []
    # (a) equivalencia bit-exacta
    for tipo in ["Mandelbrot", "Julia", "Burning Ship", "Tricorn", "Celtic", "Buffalo", "Multibrot"]:
        m = META[tipo]
        P = plano(tipo, W, H)
        kmax = m["iter"]
        cpar = complex(*m.get("c", (0, 0))) if "c" in m["params"] else P
        z0 = P if tipo == "Julia" else np.zeros_like(P)
        pot = 3.0 if tipo == "Multibrot" else 2.0
        mapas = {
            "Mandelbrot": lambda Z, C: Z * Z + C,
            "Julia": lambda Z, C: Z * Z + C,
            "Burning Ship": lambda Z, C: (np.abs(Z.real) + 1j * np.abs(Z.imag)) ** 2 + C,
            "Tricorn": lambda Z, C: np.conj(Z) ** 2 + C,
            "Celtic": lambda Z, C: np.abs((Z * Z).real) + 1j * (Z * Z).imag + C,
            "Buffalo": lambda Z, C: np.abs((Z * Z).real) + 1j * np.abs((Z * Z).imag) + C,
            "Multibrot": lambda Z, C: Z ** 3 + C,
        }
        Mr, vivo_r = ref_escape(mapas[tipo], z0, cpar, 4.0, kmax, pot)
        Mn, vivo_n = F._escape_kernel(mapas[tipo], z0, cpar, 4.0, kmax, pot)
        filas.append(dict(fractal=tipo, familia="escape", max_abs_diff=float(np.abs(Mr - Mn).max()),
                          vivo_igual=bool((vivo_r == vivo_n).all())))
        print(f"{tipo:14s} max|M_ref-M_act|={filas[-1]['max_abs_diff']:.3e} vivo_igual={filas[-1]['vivo_igual']}", flush=True)

    cP = complex(0.56667, 0.0)
    Mr, vr = ref_phoenix(plano("Phoenix", W, H), cP, -0.5, META["Phoenix"]["iter"])
    Mn, vn = F._phoenix_kernel(plano("Phoenix", W, H), cP, -0.5, META["Phoenix"]["iter"])
    filas.append(dict(fractal="Phoenix", familia="escape", max_abs_diff=float(np.abs(Mr - Mn).max()), vivo_igual=bool((vr == vn).all())))
    print(f"Phoenix        max|M_ref-M_act|={filas[-1]['max_abs_diff']:.3e}", flush=True)

    Mr, vr = ref_nova(plano("Nova", W, H), 1.0, META["Nova"]["iter"])
    Mn, vn = F._nova_kernel(plano("Nova", W, H), 1.0, META["Nova"]["iter"])
    filas.append(dict(fractal="Nova", familia="raices", max_abs_diff=float(np.abs(Mr - Mn).max()), vivo_igual=bool((vr == vn).all())))
    print(f"Nova           max|M_ref-M_act|={filas[-1]['max_abs_diff']:.3e}", flush=True)

    Mr, vr = ref_magnet(plano("Magnet 1", W, H), META["Magnet 1"]["iter"])
    Mn, vn = F._magnet_kernel(plano("Magnet 1", W, H), META["Magnet 1"]["iter"])
    filas.append(dict(fractal="Magnet 1", familia="raices", max_abs_diff=float(np.abs(Mr - Mn).max()), vivo_igual=bool((vr == vn).all())))
    print(f"Magnet 1       max|M_ref-M_act|={filas[-1]['max_abs_diff']:.3e}", flush=True)

    for nombre, paso in [("Newton", _paso_newton), ("Halley", _paso_halley)]:
        Mr, vr, br = ref_newton_halley(plano(nombre, W, H), paso, META[nombre]["iter"], RAICES_CUBICAS)
        Mn, vn, bn = F._newton_halley_kernel(plano(nombre, W, H), paso, META[nombre]["iter"], RAICES_CUBICAS)
        filas.append(dict(fractal=nombre, familia="raices", max_abs_diff=float(np.abs(Mr - Mn).max()),
                          vivo_igual=bool((vr == vn).all()), basin_igual=bool((br == bn).all())))
        print(f"{nombre:14s} max|M_ref-M_act|={filas[-1]['max_abs_diff']:.3e} basin_igual={filas[-1]['basin_igual']}", flush=True)

    # (b) Lyapunov float32 vs float64
    seq = "AB"; iters = META["Lyapunov"]["iter"]
    lam32 = _lyapunov(W, H, (2.0, 4.0), (2.0, 4.0), seq, iters)
    def lyap64(W, H, xlim, ylim, seq, n_iter, skip=80):
        xs = np.linspace(xlim[0], xlim[1], W); ys = np.linspace(ylim[0], ylim[1], H)
        rA = np.broadcast_to(xs[None, :], (H, W)); rB = np.broadcast_to(ys[:, None], (H, W))
        orden = [rA if ch == "A" else rB for ch in (seq or "AB")]
        z = np.full((H, W), 0.5); lam = np.zeros((H, W))
        n = max(10, n_iter)
        with np.errstate(all="ignore"):
            for k in range(skip + n):
                r = orden[k % len(orden)]
                if k >= skip:
                    lam += np.log(np.maximum(np.abs(r * (1.0 - 2.0 * z)), 1e-12))
                z = r * z * (1.0 - z)
                z = np.nan_to_num(np.clip(z, -1e6, 1e6), nan=0.5)
        return lam / n
    lam64 = lyap64(W, H, (2.0, 4.0), (2.0, 4.0), seq, iters)
    d = np.abs(lam32.astype(np.float64) - lam64)
    p1a, p99a = np.percentile(lam32, [1, 99]); p1b, p99b = np.percentile(lam64, [1, 99])
    n32 = (lam32 - p1a) / max(p99a - p1a, 1e-9); n64 = (lam64 - p1b) / max(p99b - p1b, 1e-9)
    lyap = dict(lam_max_diff=float(d.max()), lam_mean_diff=float(d.mean()),
                norm_max_diff=float(np.abs(n32 - n64).max()), norm_mean_diff=float(np.abs(n32 - n64).mean()),
                correlacion=float(np.corrcoef(lam32.ravel(), lam64.ravel())[0, 1]))
    print("Lyapunov float32 vs float64:", lyap, flush=True)

    # (c) warm start: determinismo y equivalencia con arranque frio
    warm = {}
    for tipo in ["Clifford", "De Jong", "Tinkerbell"]:
        m = META[tipo]
        (xlim, ylim), nube = F._extent_auto(m["mapa"], m["abc"])
        xlim, ylim = F.fit_view(xlim, ylim, W, H)
        d1 = F._densidad(m["mapa"], m["abc"], W, H, xlim, ylim, 150_000, m["iter"], init=nube)
        d2 = F._densidad(m["mapa"], m["abc"], W, H, xlim, ylim, 150_000, m["iter"], init=nube)
        d_cold = F._densidad(m["mapa"], m["abc"], W, H, xlim, ylim, 180_000, m["iter"], init=None)
        def logn(d):
            v = np.log1p(d); return v / max(np.percentile(v, 99.7), 1e-9)
        nw, nc = logn(d1), logn(d_cold)
        warm[tipo] = dict(
            determinista=bool((d1 == d2).all()),
            ocupacion_warm=float((d1 > 0).mean()), ocupacion_cold=float((d_cold > 0).mean()),
            correlacion=float(np.corrcoef(nw.ravel(), nc.ravel())[0, 1]),
            max_diff=float(np.abs(nw - nc).max()))
        print(f"{tipo}: {warm[tipo]}", flush=True)
        # guarda imagenes para la figura de fidelidad (Clifford)
        if tipo == "Clifford":
            np.save(str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/tmp/clifford_warm.npy", nw)
            np.save(str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/tmp/clifford_cold.npy", nc)

    json.dump(dict(equivalencia=filas, lyapunov=lyap, warm_start=warm),
              open(str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/tmp/fidelity_results.json", "w"), indent=1)
    print("listo fidelidad")

if __name__ == "__main__":
    main()
