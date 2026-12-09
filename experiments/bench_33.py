"""Benchmark 3.2 (plano completo) vs 3.3 (conjunto activo + bincount por
bloques + warm start): tiempos por fractal a 800x560 y montaje 3.3."""
import sys, time, math
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import fractals_core as viejo          # 3.2 (motor original)
import f33_core as nuevo               # 3.3 (optimizado)

W, H = 800, 560
REPS = 2
filas = []
for tipo in nuevo.META:
    # tiempos: min de REPS (ruido térmico minimizado)
    tv = tb = None
    for _ in range(REPS):
        t0 = time.time(); viejo.generar_fractal(tipo, W=W, H=H); dt = time.time() - t0
        tv = dt if tv is None else min(tv, dt)
        t0 = time.time(); nuevo.generar_fractal(tipo, W=W, H=H); dt = time.time() - t0
        tb = dt if tb is None else min(tb, dt)
    filas.append((tipo, tv, tb, tv / tb if tb > 0 else float("inf")))

print(f"{'fractal':24s} {'3.2 (s)':>9s} {'3.3 (s)':>9s} {'aceleración':>12s}")
tot_v = tot_n = 0.0
for tipo, tv, tb, sp in filas:
    tot_v += tv; tot_n += tb
    print(f"{tipo:24s} {tv:9.2f} {tb:9.2f} {sp:11.2f}x")
print(f"{'TOTAL':24s} {tot_v:9.2f} {tot_n:9.2f} {tot_v / tot_n:11.2f}x")

# montaje de verificación del 3.3
tipos = list(nuevo.META)
fig, axes = plt.subplots(5, 4, figsize=(16, 20), facecolor="#0d1222")
for ax, tipo in zip(axes.flat, tipos):
    rgb, _, _ = nuevo.generar_fractal(tipo, W=420, H=294)
    ax.imshow(rgb, origin="lower")
    ax.set_title(tipo, color="w", fontsize=11)
    ax.axis("off")
for ax in axes.flat[len(tipos):]:
    ax.axis("off")
fig.suptitle("Verificación motor 3.3 (conjunto activo)", color="w", fontsize=14)
fig.savefig(str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/tmp/montaje_33.png", dpi=55, facecolor="#0d1222")
print("montaje 3.3 guardado")

# chequeo de sanidad numerica: píxeles oscuros fuera de rango
for tipo in tipos:
    rgb, _, _ = nuevo.generar_fractal(tipo, W=420, H=294)
    assert np.isfinite(rgb).all(), tipo
    frac_oscuro = float((rgb.max(axis=2) < 0.08).mean())
    print(f"{tipo:24s} oscuro={frac_oscuro:6.1%} brillo={float(rgb.mean()):.3f}")
