"""Prueba candidatos de encuadre para presets debiles."""
import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fractals_core import generar_fractal

W, H = 320, 224
candidatos = [
    ("ship A (-1.76,-0.04,.18)", "Burning Ship", dict(center=(-1.76, -0.04), scale=0.18, iter=250)),
    ("ship B (-1.755,-0.02,.12)", "Burning Ship", dict(center=(-1.755, -0.02), scale=0.12, iter=300)),
    ("ship C (-1.755,.02,.10)", "Burning Ship", dict(center=(-1.755, 0.02), scale=0.10, iter=300)),
    ("ship D (-1.743,-.03,.05)", "Burning Ship", dict(center=(-1.743, -0.03), scale=0.05, iter=350)),
    ("mini A (.006,500)", "Mandelbrot", dict(center=(-1.7548, 0.0), scale=0.006, iter=500)),
    ("mini B (.003,800)", "Mandelbrot", dict(center=(-1.7549, 0.0), scale=0.003, iter=800)),
    ("mini C (-1.7548776,.005,600)", "Mandelbrot", dict(center=(-1.7548776, 0.0), scale=0.005, iter=600)),
    ("nova R1 s1.6", "Nova", dict(scale=1.6, R_nova=1.0, iter=220)),
    ("nova R1 s1.2", "Nova", dict(scale=1.2, R_nova=1.0, iter=260)),
    ("nova R1.5 s1.2", "Nova", dict(scale=1.2, R_nova=1.5, iter=280)),
    ("phoenix s2.4", "Phoenix", dict(c=(0.56667, 0.0), p=-0.5, scale=2.4, iter=150)),
    ("phoenix s2.0", "Phoenix", dict(c=(0.56667, 0.0), p=-0.5, scale=2.0, iter=150)),
]
tiles = []
for nombre, tipo, aj in candidatos:
    cx, cy = aj.get("center", (0, 0)); s = aj.get("scale", 3.0)
    xlim = (cx - s / 2, cx + s / 2); ylim = (cy - s * H / (2 * W), cy + s * H / (2 * W))
    kw = dict(W=W, H=H, xlim=xlim, ylim=ylim, max_iter=aj.get("iter"))
    for k in ("c", "p", "R_nova"):
        if k in aj: kw[k] = aj[k]
    rgb, _, _ = generar_fractal(tipo, **kw)
    tiles.append((nombre, rgb))

cols, rows = 4, 3
fig, axes = plt.subplots(rows, cols, figsize=(cols * 2.6, rows * 2.0), facecolor="#111")
for ax in axes.flat: ax.axis("off")
for ax, (nombre, rgb) in zip(axes.flat, tiles):
    ax.imshow(rgb, origin="lower"); ax.set_title(nombre, color="w", fontsize=7)
fig.savefig(str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/tmp/candidatos.png", dpi=55, facecolor="#111", bbox_inches="tight")
print("ok")
