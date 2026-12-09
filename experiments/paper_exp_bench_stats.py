"""Benchmark estadístico N=50: 19 fractales x 2 motores (plano completo vs
conjunto activo), a 800x560 con defaults. Escribe CSV incremental."""
import sys, time, csv, platform
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib as mpl

import fractals_core as viejo          # 3.2 (plano completo)
import f33_core as nuevo               # 3.3 (conjunto activo)

W, H = 800, 560
N_RUNS = 50
CSV = str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/tmp/bench_50runs.csv"

meta_env = dict(python=platform.python_version(), numpy=np.__version__,
                matplotlib=mpl.__version__, machine=platform.machine())
print("ENV:", meta_env, flush=True)

tipos = list(nuevo.META)
with open(CSV, "w", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(["run", "fractal", "kernel", "seconds"])
    for run in range(1, N_RUNS + 1):
        row = [run]
        for tipo in tipos:
            t0 = time.time(); viejo.generar_fractal(tipo, W=W, H=H); tv = time.time() - t0
            t0 = time.time(); nuevo.generar_fractal(tipo, W=W, H=H); tn = time.time() - t0
            wr.writerow([run, tipo, "full_plane", f"{tv:.4f}"])
            wr.writerow([run, tipo, "active_set", f"{tn:.4f}"])
        f.flush()
        tot_v = sum(float(r[3]) for r in wr.__dict__.get('rows', [])) if False else 0
        print(f"run {run}/{N_RUNS} listo ({tipo})", flush=True)
print("CSV completo:", CSV, flush=True)
