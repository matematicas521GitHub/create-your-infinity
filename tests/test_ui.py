"""Smoke test headless del FractalExplorer + galeria."""
import sys, time, io
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
import matplotlib
matplotlib.use("Agg")
import numpy as np
from fractals_core import META, PRESETS
from fractals_ui import FractalExplorer, galeria, _rgb_a_bytes
import ipywidgets as widgets
from PIL import Image as PILImage

ex = FractalExplorer()
print("explorador instanciado OK; imagen bytes:", len(ex.imagen.value) > 1000,
      "dims layout:", ex.imagen.layout.width, ex.imagen.layout.height)

# 1) cambiar de fractal por cada uno de los 19
for tipo in META:
    ex.tipo_w.value = tipo           # dispara _on_tipo -> auto-config + render
    ok = len(ex.imagen.value) > 1000
    print(f"cambio -> {tipo:24s} render {'OK' if ok else 'FALLO'}")

# 2) aplicar un preset por fractal (el primero)
ex.tipo_w.value = "Mandelbrot"
for tipo, lista in PRESETS.items():
    if not lista:
        continue
    ex.tipo_w.value = tipo
    ex.preset_w.value = 0            # dispara _on_preset
    ok = len(ex.imagen.value) > 1000
    print(f"preset -> {tipo:24s} '{lista[0][0][:30]}' {'OK' if ok else 'FALLO'}")

# 3) zoom + click simulado
ex.tipo_w.value = "Mandelbrot"
s0 = ex.scale
ex.btn_zoom_in.click()
print("zoom in: escala", f"{s0:.2f} -> {ex.scale:.2f}", "iters:", ex.iter_w.value)
ev = dict(offsetX=300, offsetY=200, altKey=False, shiftKey=False)
ex._on_click(ev)
print("click: centro", tuple(round(v, 3) for v in ex.center), "escala", round(ex.scale, 4))
ev2 = dict(offsetX=100, offsetY=100, altKey=True, shiftKey=False)
ex._on_click(ev2)
ev3 = dict(offsetX=100, offsetY=100, altKey=False, shiftKey=True)
ex._on_click(ev3)
print("tras alt-click y shift-click: escala", round(ex.scale, 4))
ex.btn_reset.click()
print("reset: escala", round(ex.scale, 2))

# 4) PNG
ex.btn_png.click()
time.sleep(0.2)
print("PNG bytes ok:", len(ex.imagen.value) > 1000)

# 5) GIF (4 frames reducidos para prueba rapida -> usamos el metodo real con 24)
t0 = time.time()
ex._on_gif()
print(f"GIF terminado en {time.time()-t0:.1f}s")

# 6) cine (18 renders a 800x560 de Mandelbrot ~ rapido)
t0 = time.time()
ex._on_cine()
print(f"cine terminado en {time.time()-t0:.1f}s, restaurado escala={round(ex.scale,2)}")

# 7) galeria completa
t0 = time.time()
ruta = galeria()
print(f"galeria en {time.time()-t0:.1f}s -> {ruta}")
from PIL import Image as P
im = P.open(ruta); print("galeria png:", im.size)
