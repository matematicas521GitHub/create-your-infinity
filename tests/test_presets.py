"""Prueba de presets: aplica cada preset como lo hara el explorador
y monta una lamina con etiquetas."""
import sys, time, math
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fractals_core import META, PRESETS, generar_fractal

OUT = str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/tmp"
W, H = 320, 224
tiles = []
for tipo, lista in PRESETS.items():
    for nombre, aj in lista:
        max_iter = aj.get("iter")
        xlim = ylim = None
        if "center" in aj or "scale" in aj:
            cx, cy = aj.get("center", META[tipo]["view"][:2])
            s = aj.get("scale", META[tipo]["view"][2])
            xlim = (cx - s / 2, cx + s / 2)
            ylim = (cy - s * H / (2 * W), cy + s * H / (2 * W))
        t0 = time.time()
        try:
            rgb, _, _ = generar_fractal(
                tipo, W=W, H=H, xlim=xlim, ylim=ylim, max_iter=max_iter,
                c=aj.get("c"), d=aj.get("d"), p=aj.get("p"),
                abc=aj.get("abc"), h_pop=aj.get("h_pop"),
                seq=aj.get("seq", "AB"), R_nova=aj.get("R_nova", 1.0))
            dt = time.time() - t0
            ok = f"{dt:.1f}s"
        except Exception as e:
            rgb = np.ones((H, W, 3), np.float32) * 0.5
            ok = f"ERROR {type(e).__name__}"
        tiles.append((f"{tipo}: {nombre}", rgb, ok))

cols, rows = 6, math.ceil(len(tiles) / 6)
fig, axes = plt.subplots(rows, cols, figsize=(cols * 2.4, rows * 2.0), facecolor="#111")
for ax in axes.flat:
    ax.axis("off")
for ax, (nombre, rgb, ok) in zip(axes.flat, tiles):
    ax.imshow(rgb, origin="lower")
    ax.set_title(f"{nombre}\n[{ok}]", color="w", fontsize=6)
fig.suptitle(f"Presets ({len(tiles)})", color="w", fontsize=12)
fig.savefig(f"{OUT}/montaje_presets.png", dpi=50, facecolor="#111", bbox_inches="tight")
print("tiles:", len(tiles))
bad = [(n, o) for n, _, o in tiles if "ERROR" in o]
print("errores:", bad if bad else "ninguno")
