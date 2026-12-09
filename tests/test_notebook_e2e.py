"""Ejecuta las celdas del notebook final en un solo namespace (como Colab)
y prueba interacciones reales del explorador."""
import json, sys, time
import matplotlib
matplotlib.use("Agg")

NB = str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/notebooks/CREATE_YOUR_INFINITY_3.0_MathFest.ipynb"
nb = json.load(open(NB))

ns = {}
t_import = time.time()
for i, c in enumerate(nb["cells"]):
    if c["cell_type"] != "code":
        continue
    src = "".join(c["source"])
    if "!pip install" in src:
        # saltamos la instalacion (ipywidgets ya esta en el sandbox)
        continue
    exec(compile(src, f"celda_{i}", "exec"), ns)
    print(f"celda {i} ejecutada OK ({len(src)} chars)  t={time.time()-t_import:.1f}s")

# ---- interacciones reales en el namespace unico del notebook ----
ex = ns["FractalExplorer"]()
print("explorador creado, imagen:", len(ex.imagen.value) > 1000)

for tipo in ["Nova", "Lyapunov", "Helecho de Barnsley", "Phoenix", "Clifford"]:
    ex.tipo_w.value = tipo
    assert len(ex.imagen.value) > 1000, tipo
    print(f"cambio -> {tipo} OK")

ex.tipo_w.value = "Mandelbrot"
ex.preset_w.value = 1   # caballitos de mar
print("preset caballitos: escala", round(ex.scale, 4), "iters", ex.iter_w.value)
ex.btn_zoom_in.click()
print("zoom in -> escala", round(ex.scale, 5), "iters", ex.iter_w.value)

t0 = time.time()
ex._on_gif()
print(f"GIF en {time.time()-t0:.1f}s")
t0 = time.time()
ruta = ns["galeria"]()
print(f"galeria en {time.time()-t0:.1f}s -> {ruta}")

import glob, os
print("archivos generados:", [os.path.basename(p) for p in glob.glob("infinito_*.gif") + glob.glob("galeria_*.png")])
print("TODO OK")
