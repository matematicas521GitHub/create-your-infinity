"""E2: Baseline Numba (@njit) de Mandelbrot y Julia (vistas y k_max del
benchmark: Mandelbrot centro (-0.6,0) w=3.2; Julia c=-0.4+0.6i centro (0,0)
w=3.4; k_max=150, R2=4, 800x560). Dos variantes: plano completo y conjunto
activo (compactación por bucle interno). N=20 ejecuciones intercaladas,
mediana. Verifica la claim del manuscrito (NumPy 0.57/0.54 y 0.20/0.08;
Numba 0.08/0.07 y 0.05/0.03). Salida: numba_baseline.json."""
import json, time, statistics
import numpy as np
from numba import njit

W, H, K = 800, 560, 150
R2 = 4.0
CX_M, CY_M, S_M = -0.6, 0.0, 3.2
CX_J, CY_J, S_J = 0.0, 0.0, 3.4
CR, CI = -0.4, 0.6
N = 20

@njit(cache=False)
def mandel_full(W, H, K, R2, cx, cy, s):
    out = np.empty(H * W, np.float64)
    for j in range(H):
        y = cy - s * H / (2 * W) + (2 * s * H / (2 * W)) * j / (H - 1)
        for i in range(W):
            x = cx - s / 2 + s * i / (W - 1)
            # separar re/im para nopython
            ar, ai = 0.0, 0.0
            br, bi = x, y
            mu = float(K)
            for k in range(K):
                nr = ar * ar - ai * ai + br
                ni = 2.0 * ar * ai + bi
                ar2 = nr * nr + ni * ni
                if ar2 > R2:
                    mag = ar2 ** 0.5
                    mu = (k + 1) - np.log(np.log(mag) / np.log(2.0)) / np.log(2.0)
                    break
                ar, ai = nr, ni
            out[j * W + i] = mu
    return out

@njit(cache=False)
def mandel_active(W, H, K, R2, cx, cy, s):
    n = W * H
    idx = np.arange(n)
    zr = np.zeros(n); zi = np.zeros(n)
    cr = np.empty(n); ci = np.empty(n)
    out = np.full(n, float(K))
    for j in range(H):
        y = cy - s * H / (2 * W) + (2 * s * H / (2 * W)) * j / (H - 1)
        for i in range(W):
            cr[j * W + i] = cx - s / 2 + s * i / (W - 1)
            ci[j * W + i] = y
    log2 = np.log(2.0)
    m = n
    for k in range(K):
        if m == 0:
            break
        nrr = np.empty(m); nii = np.empty(m)
        esc = np.zeros(m, np.bool_)
        for t in range(m):
            nr = zr[t] * zr[t] - zi[t] * zi[t] + cr[t]
            ni = 2.0 * zr[t] * zi[t] + ci[t]
            nrr[t] = nr; nii[t] = ni
            if nr * nr + ni * ni > R2:
                esc[t] = True
        m_new = 0
        for t in range(m):
            if esc[t]:
                mag = (nrr[t] * nrr[t] + nii[t] * nii[t]) ** 0.5
                out[idx[t]] = (k + 1) - np.log(np.log(mag) / log2) / log2
            else:
                idx[m_new] = idx[t]
                zr[m_new] = nrr[t]; zi[m_new] = nii[t]
                cr[m_new] = cr[t]; ci[m_new] = ci[t]
                m_new += 1
        m = m_new
    return out

@njit(cache=False)
def julia_full(W, H, K, R2, cx, cy, s, cr0, ci0):
    out = np.empty(H * W, np.float64)
    for j in range(H):
        y = cy - s * H / (2 * W) + (2 * s * H / (2 * W)) * j / (H - 1)
        for i in range(W):
            x = cx - s / 2 + s * i / (W - 1)
            ar, ai = x, y
            mu = float(K)
            for k in range(K):
                nr = ar * ar - ai * ai + cr0
                ni = 2.0 * ar * ai + ci0
                if nr * nr + ni * ni > R2:
                    mag = (nr * nr + ni * ni) ** 0.5
                    mu = (k + 1) - np.log(np.log(mag) / np.log(2.0)) / np.log(2.0)
                    break
                ar, ai = nr, ni
            out[j * W + i] = mu
    return out

@njit(cache=False)
def julia_active(W, H, K, R2, cx, cy, s, cr0, ci0):
    n = W * H
    idx = np.arange(n)
    zr = np.empty(n); zi = np.empty(n)
    for j in range(H):
        y = cy - s * H / (2 * W) + (2 * s * H / (2 * W)) * j / (H - 1)
        for i in range(W):
            zr[j * W + i] = cx - s / 2 + s * i / (W - 1)
            zi[j * W + i] = y
    out = np.full(n, float(K))
    log2 = np.log(2.0)
    for k in range(K):
        if idx.size == 0:
            break
        m = idx.size
        esc = np.zeros(m, np.bool_)
        nrr = np.empty(m); nii = np.empty(m)
        for t in range(m):
            nr = zr[t] * zr[t] - zi[t] * zi[t] + cr0
            ni = 2.0 * zr[t] * zi[t] + ci0
            nrr[t] = nr; nii[t] = ni
            if nr * nr + ni * ni > R2:
                esc[t] = True
        m_new = 0
        for t in range(m):
            p = idx[t]
            if esc[t]:
                mag = (nrr[t] * nrr[t] + nii[t] * nii[t]) ** 0.5
                out[p] = (k + 1) - np.log(np.log(mag) / log2) / log2
            else:
                idx[m_new] = p; zr[m_new] = nrr[t]; zi[m_new] = nii[t]
                m_new += 1
        if m_new < m:
            idx = idx[:m_new]; zr = zr[:m_new]; zi = zi[:m_new]
    return out

# calentamiento / compilación
mandel_full(W, H, 10, R2, CX_M, CY_M, S_M)
mandel_active(W, H, 10, R2, CX_M, CY_M, S_M)
julia_full(W, H, 10, R2, CX_J, CY_J, S_J, CR, CI)
julia_active(W, H, 10, R2, CX_J, CY_J, S_J, CR, CI)
print("compilación njit lista", flush=True)

res = {}
ARGS = dict(Mandelbrot=(W, H, K, R2, CX_M, CY_M, S_M),
            Julia=(W, H, K, R2, CX_J, CY_J, S_J, CR, CI))
pares = [("Mandelbrot", mandel_full, mandel_active), ("Julia", julia_full, julia_active)]
for nombre, ff, fa in pares:
    ts_f, ts_a = [], []
    args = ARGS[nombre]
    for r in range(N):
        t0 = time.perf_counter(); ff(*args); ts_f.append(time.perf_counter() - t0)
        t0 = time.perf_counter(); fa(*args); ts_a.append(time.perf_counter() - t0)
    res[nombre] = dict(numba_full_median_s=round(float(np.median(ts_f)), 4),
                       numba_active_median_s=round(float(np.median(ts_a)), 4),
                       ratio_active_over_full=round(float(np.median(ts_f) / np.median(ts_a)), 2),
                       n=N)
    print(nombre, res[nombre], flush=True)

# referencias NumPy congeladas para la tabla comparativa
res["numpy_reference_median_s"] = dict(Mandelbrot=0.20, Julia=0.08,
    note="kernel activo NumPy (Tabla 2); full-plane 0.57/0.54")
res["claim_manuscript"] = dict(numba_full=[0.08, 0.07], numba_active=[0.05, 0.03])
json.dump(res, open("/home/z/my-project/scripts/tmp/numba_baseline.json", "w"), indent=1)
print("Guardado: numba_baseline.json")
