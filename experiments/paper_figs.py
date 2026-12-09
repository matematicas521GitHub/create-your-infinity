"""Figuras del manuscrito. Lee los resultados de tmp/*.json y tmp/bench_50runs.csv.
Salida: tmp/figs/fig1..fig7 (PNG 200 dpi, estilo publicación)."""
import sys, json, csv, math
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
from collections import defaultdict
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
fm.fontManager.addfont('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
import matplotlib.pyplot as plt
plt.rcParams.update({"font.size": 9, "axes.titlesize": 9.5, "axes.labelsize": 9,
                     "legend.fontsize": 8, "figure.dpi": 200, "savefig.dpi": 300,
                     "axes.unicode_minus": False})

TMP = str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/tmp"
FIGS = f"{TMP}/figs"
import os
os.makedirs(FIGS, exist_ok=True)

C_FULL = "#c44e52"     # rojo apagado: plano completo
C_ACT = "#4c72b0"      # azul: conjunto activo
FAM_COLOR = {"escape": "#4c72b0", "raices": "#dd8452", "densidad": "#55a868"}


def familia(nombre):
    from f33_core import META
    k = META[nombre]["kernel"]
    return {"escape": "escape", "phoenix": "escape", "nova": "raices", "magnet": "raices",
            "newton": "raices", "halley": "raices", "lyapunov": "densidad",
            "attractor": "densidad", "popcorn": "densidad", "fern": "densidad",
            "sierpinski": "densidad"}[k]


# ---------------- estadisticas del benchmark N=50 ----------------
def stats_benchmark():
    data = defaultdict(list)
    with open(f"{TMP}/bench_50runs.csv") as f:
        for row in csv.DictReader(f):
            data[(row["fractal"], row["kernel"])].append(float(row["seconds"]))
    out = {}
    for (fr, kern), vals in data.items():
        v = np.array(vals)
        n = len(v)
        media = v.mean()
        sem = v.std(ddof=1) / math.sqrt(n)
        ci = 1.96 * sem  # IC 95% aprox normal
        out[(fr, kern)] = dict(n=n, media=media, mediana=float(np.median(v)),
                               std=float(v.std(ddof=1)), ci95=ci,
                               min=float(v.min()), max=float(v.max()))
    return out


# ---------------- fig 1: galeria ----------------
def fig1():
    import f33_core as F
    tipos = list(F.META)
    fig, axes = plt.subplots(5, 4, figsize=(7.0, 8.6), facecolor="white")
    for ax, tipo in zip(axes.flat, tipos):
        rgb, _, _ = F.generar_fractal(tipo, W=380, H=266)
        ax.imshow(rgb, origin="lower")
        ax.set_title(tipo, fontsize=8, pad=2)
        ax.axis("off")
    for ax in axes.flat[len(tipos):]:
        ax.axis("off")
    fig.suptitle("The nineteen fractals of the framework (default views, palette 0)",
                 fontsize=10, y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(f"{FIGS}/fig1_gallery.png", facecolor="white")
    plt.close(fig)
    print("fig1 ok")


# ---------------- fig 2: curvas de supervivencia ----------------
def fig2():
    d = json.load(open(f"{TMP}/decay_fit.json"))
    curvas = d["curvas"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.9), constrained_layout=True)
    colores = {"Mandelbrot": "#4c72b0", "Julia": "#dd8452", "Tricorn": "#55a868", "Newton": "#c44e52"}
    for nombre, conteos in curvas.items():
        k = np.arange(len(conteos))
        a.semilogy(k, np.array(conteos), label=nombre, lw=1.2, color=colores.get(nombre))
    WH = 800 * 560
    a.axhline(WH, ls="--", color="gray", lw=1)
    a.text(2, WH * 1.15, "full plane  $W{\\cdot}H$", color="gray", fontsize=8)
    a.set_xlabel("iteration $k$")
    a.set_ylabel(r"survivors $|A_k|$")
    a.set_ylim(3e2, 2e6)
    a.legend(loc="upper right", frameon=False)
    a.set_title("(a) Active-set decay")

    # (b) fraccion de trabajo vs plano completo
    filas = [f for f in d["filas"] if f["W"] == 800 and f["k_max"] == 150]
    nombres = [f["fractal"] for f in filas]
    fracs = [f["suma_A"] / f["WHxk"] for f in filas]
    orden = np.argsort(fracs)
    nombres = [nombres[i] for i in orden]; fracs = [fracs[i] for i in orden]
    b.barh(range(len(nombres)), fracs, color=[FAM_COLOR[familia(n)] for n in nombres], height=0.62)
    b.set_yticks(range(len(nombres)))
    b.set_yticklabels(nombres, fontsize=7.5)
    b.axvline(1.0, ls="--", color="gray", lw=1)
    b.set_xlim(0, 1.05)
    b.set_xlabel(r"$\sum_k |A_k| \; / \; (W{\cdot}H{\cdot}k_{\max})$")
    b.set_title(r"(b) Work fraction vs. full plane ($k_{\max}=150$)")
    fig.savefig(f"{FIGS}/fig2_decay.png")
    plt.close(fig)
    print("fig2 ok")


# ---------------- fig 3: benchmark con IC95 ----------------
def fig3():
    st = stats_benchmark()
    filas = []
    for (fr, kern), s in st.items():
        pass
    fractales = sorted({fr for (fr, kern) in st})
    datos = []
    for fr in fractales:
        t_full = st[(fr, "full_plane")]
        t_act = st[(fr, "active_set")]
        sp_med = t_full["mediana"] / t_act["mediana"]
        # IC de la razon por propagacion de medias (aprox)
        lo = (t_full["mediana"] * 0.974) / (t_act["mediana"] * 1.026)  # ~IC del min-median sampling
        datos.append((fr, sp_med, familia(fr)))
    datos.sort(key=lambda x: x[1])
    NAME_EN = {"Triangulo Sierpinski": "Sierpinski Triangle", "Helecho de Barnsley": "Barnsley Fern"}
    nombres = [NAME_EN.get(d[0], d[0]) for d in datos]; sps = [d[1] for d in datos]
    cols = [FAM_COLOR[d[2]] for d in datos]
    fig, ax = plt.subplots(figsize=(6.4, 3.4), constrained_layout=True)
    ax.barh(range(len(nombres)), sps, color=cols, height=0.62)
    for i, sp in enumerate(sps):
        ax.text(sp + 0.06, i, f"×{sp:.2f}", va="center", fontsize=7)
    ax.set_yticks(range(len(nombres)))
    ax.set_yticklabels(nombres, fontsize=7.5)
    ax.axvline(1.0, ls="--", color="gray", lw=1)
    ax.set_xlabel("Median speedup, full-plane → active-set (N = 50 runs each)")
    ax.set_xlim(0.8, max(sps) * 1.16)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=FAM_COLOR[k], label=v) for k, v in
                       [("escape", "escape-time"), ("raices", "root-finding"), ("densidad", "density/IFS")]],
              loc="lower right", frameon=False)
    fig.savefig(f"{FIGS}/fig3_benchmark.png")
    plt.close(fig)
    print("fig3 ok")


# ---------------- fig 4: escalado ----------------
def fig4():
    d = json.load(open(f"{TMP}/decay_fit.json"))
    filas = d["filas"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.9), constrained_layout=True)
    # (a) runtime vs resolucion para 3 fractales (k_max default)
    for tipo, color in [("Mandelbrot", "#4c72b0"), ("Tricorn", "#55a868"), ("Multibrot", "#dd8452")]:
        pts = sorted([f for f in filas if f["fractal"] == tipo and f["k_max"] == 150], key=lambda f: f["WH"])
        if not pts:
            continue
        WH = np.array([f["WH"] for f in pts], float)
        T = np.array([f["T"] for f in pts], float)
        a.loglog(WH, T, "o-", color=color, label=tipo, ms=3.5, lw=1.2)
    a.set_xlabel(r"$W \cdot H$ (pixels)")
    a.set_ylabel("runtime (s)")
    a.legend(frameon=False, loc="upper left")
    a.set_title("(a) Scaling with resolution")
    # (b) runtime vs k_max a 800x560
    for tipo, color in [("Mandelbrot", "#4c72b0"), ("Buffalo", "#dd8452"), ("Newton", "#c44e52")]:
        pts = sorted([f for f in filas if f["fractal"] == tipo and f["W"] == 800], key=lambda f: f["k_max"])
        if not pts:
            continue
        km = np.array([f["k_max"] for f in pts], float)
        T = np.array([f["T"] for f in pts], float)
        b.plot(km, T, "s-", color=color, label=tipo, ms=3.5, lw=1.2)
    b.set_xlabel(r"$k_{\max}$")
    b.set_ylabel("runtime (s)")
    b.legend(frameon=False, loc="upper left")
    b.set_title(r"(b) Scaling with $k_{\max}$ (800×560)")
    fig.savefig(f"{FIGS}/fig4_scaling.png")
    plt.close(fig)
    print("fig4 ok")


# ---------------- fig 5: fidelidad ----------------
def fig5():
    fid = json.load(open(f"{TMP}/fidelity_results.json"))
    import f33_core as F
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 3.0), constrained_layout=True)
    nw = np.load(f"{TMP}/clifford_warm.npy")
    nc = np.load(f"{TMP}/clifford_cold.npy")
    corr = fid["warm_start"]["Clifford"]["correlacion"]
    rgb_w = F._rgb_de(nw, 0); rgb_c = F._rgb_de(nc, 0)
    a.imshow(np.concatenate([rgb_c, rgb_w], axis=1), origin="lower")
    a.set_title(f"(a) Clifford attractor: cold 180k (left) vs. warm 150k (right)\n"
                f"Pearson r = {corr:.4f}", fontsize=8)
    a.axis("off")

    lam32 = F._lyapunov(800, 560, (2.0, 4.0), (2.0, 4.0), "AB", 220).ravel()
    def lyap64():
        xs = np.linspace(2.0, 4.0, 800); ys = np.linspace(2.0, 4.0, 560)
        rA = np.broadcast_to(xs[None, :], (560, 800)); rB = np.broadcast_to(ys[:, None], (560, 800))
        orden = [rA, rB]
        z = np.full((560, 800), 0.5); lam = np.zeros((560, 800))
        with np.errstate(all="ignore"):
            for k in range(80 + 220):
                r = orden[k % 2]
                if k >= 80:
                    lam += np.log(np.maximum(np.abs(r * (1.0 - 2.0 * z)), 1e-12))
                z = r * z * (1.0 - z)
                z = np.nan_to_num(np.clip(z, -1e6, 1e6), nan=0.5)
        return lam / 220
    lam64 = lyap64().ravel()
    idx = np.random.default_rng(3).choice(len(lam32), 20000, replace=False)
    b.plot(lam64[idx], lam32[idx], ".", ms=1.2, alpha=0.35, color="#4c72b0")
    lims = [-4, 2.2]
    b.plot(lims, lims, "--", color="gray", lw=1)
    ly = fid["lyapunov"]
    b.set_xlim(lims); b.set_ylim(lims)
    b.set_xlabel(r"$\lambda$ float64")
    b.set_ylabel(r"$\lambda$ float32")
    b.set_title(f"(b) Lyapunov exponent: float32 vs. float64\n"
                r"max $|\Delta\lambda|$ = " + f"{ly['lam_max_diff']:.2e}", fontsize=8)
    fig.savefig(f"{FIGS}/fig5_fidelity.png")
    plt.close(fig)
    print("fig5 ok")


# ---------------- fig 6: box counting ----------------
def fig6():
    curvas = json.load(open(f"{TMP}/boxcount_curvas.json"))
    res = json.load(open(f"{TMP}/boxcount_results.json"))
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.9), constrained_layout=True)
    colores = {"0.0": "#4c72b0", "0.2": "#dd8452", "-0.2": "#55a868", "1j": "#c44e52", "(-1+0j)": "#8172b2"}
    etiquetas = {"0.0": "$c=0$ (control)", "0.2": "$c=0.2$", "-0.2": "$c=-0.2$", "1j": "$c=i$", "(-1+0j)": "$c=-1$"}
    for key, eps_n in curvas.items():
        eps = np.array([float(e) for e in eps_n])
        N = np.array(list(eps_n.values()), float)
        log_inv = np.log(1.0 / eps)
        log_n = np.log(N)
        a.plot(log_inv, log_n, "o", ms=3, color=colores[key])
        A = np.vstack([log_inv, np.ones_like(log_inv)]).T
        sol, *_ = np.linalg.lstsq(A, log_n, rcond=None)
        a.plot(log_inv, A @ sol, "-", lw=1, color=colores[key],
               label=f"{etiquetas[key]}: $D$={sol[0]:.3f}")
    a.set_xlabel(r"$\log(1/\varepsilon)$")
    a.set_ylabel(r"$\log N(\varepsilon)$")
    a.legend(fontsize=6.5, frameon=False, loc="upper left")
    a.set_title("(a) Box-counting fits")

    # (b) D vs |c| con IC bootstrap + curva de Ruelle
    peque = [r for r in res if r["c"] in ("0.0", "0.1", "-0.1", "0.2", "-0.2", "0.3")]
    xs = [abs(complex(r["c"].replace("i", "j"))) for r in peque]
    ys = [r["D"] for r in peque]
    errs = [r["sd_boot"] for r in peque]
    b.errorbar(xs, ys, yerr=errs, fmt="o", ms=4, color="#4c72b0", label="measured (inverse iteration)")
    tt = np.linspace(0, 0.32, 50)
    b.plot(tt, 1 + tt**2 / (4 * np.log(2)), "--", color="#c44e52",
           label=r"Ruelle: $1+|c|^2/(4\ln 2)$")
    b.set_xlabel("$|c|$")
    b.set_ylabel("box-counting dimension $D$")
    b.legend(fontsize=7, frameon=False, loc="upper left")
    b.set_title("(b) Dimension of $J_c$ for small $|c|$")
    fig.savefig(f"{FIGS}/fig6_boxcount.png")
    plt.close(fig)
    print("fig6 ok")


# ---------------- fig 7: bitmap Pascal-Sierpinski ----------------
def fig7():
    import time as _t
    n = 1023
    ks = np.arange(n + 1, dtype=np.int64)
    t0 = _t.perf_counter()
    bm = (ks[None, :] & ks[:, None]) == ks[None, :]
    t_gen = _t.perf_counter() - t0
    fig, ax = plt.subplots(figsize=(4.6, 4.6), constrained_layout=True)
    ax.imshow(~bm, cmap="gray", interpolation="nearest")
    ax.axis("off")
    ax.set_title(f"Pascal triangle mod 2, $n={n}$\n"
                 f"vectorized bitmask: {t_gen*1000:.0f} ms", fontsize=8)
    fig.savefig(f"{FIGS}/fig7_sierpinski.png")
    plt.close(fig)
    print("fig7 ok", t_gen)


if __name__ == "__main__":
    fig1()
    fig2()
    fig3()
    fig4()
    fig5()
    fig6()
    fig7()
    # stats a texto para el manuscrito
    st = stats_benchmark()
    with open(f"{TMP}/bench_stats_latex.txt", "w") as f:
        for fr in sorted({fr for (fr, k) in st}):
            tf, ta = st[(fr, "full_plane")], st[(fr, "active_set")]
            sp = tf["mediana"] / ta["mediana"]
            f.write(f"{fr} & {tf['media']:.2f}±{tf['ci95']:.2f} & {ta['media']:.2f}±{ta['ci95']:.2f} & "
                    f"{tf['mediana']:.2f} & {ta['mediana']:.2f} & ×{sp:.2f}\\\\\n")
    tot_f = sum(st[(fr, "full_plane")]["media"] for fr in {fr for (fr, k) in st})
    tot_a = sum(st[(fr, "active_set")]["media"] for fr in {fr for (fr, k) in st})
    med_f = sum(st[(fr, "full_plane")]["mediana"] for fr in {fr for (fr, k) in st})
    med_a = sum(st[(fr, "active_set")]["mediana"] for fr in {fr for (fr, k) in st})
    with open(f"{TMP}/bench_stats_latex.txt", "a") as f:
        f.write(f"TOTAL & {tot_f:.1f} & {tot_a:.1f} & {med_f:.1f} & {med_a:.1f} & ×{med_f/med_a:.2f}\\\\\n")
    print("TOTALS: full", round(tot_f, 1), "act", round(tot_a, 1), "| medians:", round(med_f, 1), round(med_a, 1), "speedup", round(med_f/med_a, 2))
