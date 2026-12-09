"""Smoke test headless de la UI 3.3 + galeria."""
import sys, time
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
import matplotlib
matplotlib.use("Agg")
import numpy as np
from f33_core import META, PRESETS
from f33_ui import FractalExplorer
from f33_galeria import galeria

ex = FractalExplorer()
print("explorador 3.3 instanciado OK; imagen:", len(ex.imagen.value) > 1000)

for tipo in META:
    ex.tipo_w.value = tipo
    assert len(ex.imagen.value) > 1000, tipo
print("cambio por los 19 fractales OK")

ex.tipo_w.value = "Mandelbrot"
for tipo, lista in PRESETS.items():
    if not lista: continue
    ex.tipo_w.value = tipo
    ex.preset_w.value = len(lista) - 1     # el último preset de cada uno
    assert len(ex.imagen.value) > 1000, tipo
print("preset (último) de cada fractal OK")

ex.tipo_w.value = "Mandelbrot"
s0 = ex.scale
ex.btn_zoom_in.click()
ev = dict(offsetX=320, offsetY=180, altKey=False, shiftKey=False)
ex._on_click(ev)
ev2 = dict(offsetX=100, offsetY=100, altKey=False, shiftKey=True)
ex._on_click(ev2)
ex.btn_reset.click()
print(f"zoom/click/reset OK (escala final {ex.scale:.2f}, iters {ex.iter_w.value})")

ex.btn_png.click()
t0 = time.time(); ex._on_gif(); print(f"GIF OK en {time.time()-t0:.1f}s")
t0 = time.time(); ex._on_cine(); print(f"cine OK en {time.time()-t0:.1f}s, escala restaurada {ex.scale:.2f}")
t0 = time.time(); ruta = galeria(descargar=False); print(f"galería OK en {time.time()-t0:.1f}s -> {ruta}")

from PIL import Image as P
gif = [f for f in __import__('glob').glob('infinito_*.gif')][-1]
im = P.open(gif); print("gif:", im.size, "frames:", im.n_frames, "animada:", im.is_animated)
im2 = P.open(ruta); print("galería png:", im2.size)
print("TODO OK 3.3")
