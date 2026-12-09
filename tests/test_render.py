"""Prueba del motor: renderiza los 19 fractales con ajustes por defecto,
mide tiempos y monta una lamina de verificacion."""
import sys, time, json
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fractals_core import META, generar_fractal

OUT = str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/tmp"
import os
os.makedirs(OUT, exist_ok=True)

resultados = {}
for tipo in META:
    t0 = time.time()
    rgb, xlim, ylim = generar_fractal(tipo, W=420, H=294)
    dt = time.time() - t0
    brillo = float(rgb.mean())
    var = float(rgb.std())
    # ratio de pixeles casi negros
    oscuros = float((rgb.max(axis=2) < 0.08).mean())
    resultados[tipo] = dict(seg=round(dt, 2), brillo=round(brillo, 3),
                            std=round(var, 3), oscuro=round(oscuros, 3))
    print(f"{tipo:24s} {dt:6.2f}s  brillo={brillo:.3f} std={var:.3f} oscuro={oscuros:.2%}")
    plt.imsave(f"{OUT}/{tipo.replace(' ', '_')}.png", (rgb * 255).astype(np.uint8))

# lamina 4 x 5
tipos = list(META)
fig, axes = plt.subplots(5, 4, figsize=(16, 20), facecolor="#0d1222")
for ax, tipo in zip(axes.flat, tipos):
    rgb, _, _ = generar_fractal(tipo, W=420, H=294)
    ax.imshow(rgb, origin="lower")
    ax.set_title(tipo, color="w", fontsize=11)
    ax.axis("off")
fig.suptitle("Verificacion motor - vista por defecto", color="w", fontsize=14)
fig.savefig(f"{OUT}/montaje_defaults.png", dpi=55, facecolor="#0d1222")
plt.close(fig)

with open(f"{OUT}/resultados.json", "w") as f:
    json.dump(resultados, f, indent=1, ensure_ascii=False)
print("OK lamina:", f"{OUT}/montaje_defaults.png")
