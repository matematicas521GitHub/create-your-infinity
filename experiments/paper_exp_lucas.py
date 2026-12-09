"""Benchmark C(n,k) / paridad de Pascal-Sierpinski: 7 metodos.
Metodos: (1) recursion naive, (2) recursion con memo, (3) multiplicativo,
(4) math.comb, (5) Pascal DP triangulo, (6) Lucas bitwise por coeficiente,
(7) fila completa por bits (k subconjunto de n). Verificacion cruzada vs math.comb.
Correr SIN otra carga CPU."""
import time, math, json
import numpy as np
from functools import lru_cache

def c_recursivo(n, k):
    if k == 0 or k == n:
        return 1
    return c_recursivo(n - 1, k - 1) + c_recursivo(n - 1, k)

@lru_cache(maxsize=None)
def c_memo(n, k):
    if k == 0 or k == n:
        return 1
    return c_memo(n - 1, k - 1) + c_memo(n - 1, k)

def c_multiplicativo(n, k):
    k = min(k, n - k)
    r = 1
    for i in range(k):
        r = r * (n - i) // (i + 1)
    return r

def pascal_dp(n):
    """Triangulo completo por DP: n^2/2 sumas (paridades)."""
    fila = [1]
    filas = [fila]
    for i in range(1, n + 1):
        prev = filas[-1]
        fila = [1] + [prev[j] + prev[j + 1] for j in range(len(prev) - 1)] + [1]
        filas.append(fila)
    return filas

def lucas_paridad(n, k):
    """C(n,k) mod 2 == 1 <=> k es submascara de bits de n (Lucas 1878)."""
    return 1 if (k & n) == k else 0

def fila_lucas(n):
    """Fila n completa de paridades: O(n) ops bitwise (vectorizada)."""
    k = np.arange(n + 1, dtype=np.int64)
    return ((k & np.int64(n)) == k).astype(np.int8)

def triangulo_numpy(n):
    """Bitmap triangular completo vectorizado: O(n^2) ops SIMD."""
    ks = np.arange(n + 1, dtype=np.int64)
    ns = ks[:, None]
    return ((ks[None, :] & ns) == ks[None, :])

def medir(fn, repeticiones=5):
    ts = []
    r = None
    for _ in range(repeticiones):
        t0 = time.perf_counter()
        r = fn()
        ts.append(time.perf_counter() - t0)
    return min(ts), r

def main():
    resultados = []
    N_REF = 25  # punto de comparacion comun (coincide con el borrador)

    # verificacion cruzada de paridades vs math.comb
    errores = 0
    for n in range(0, 22):  # recursion naive solo hasta n=21 (2^21 llamadas)
        for k in range(0, n + 1):
            ref = math.comb(n, k) % 2
            if ref != lucas_paridad(n, k) or ref != c_recursivo(n, k) % 2 or ref != c_memo(n, k) % 2 or ref != c_multiplicativo(n, k) % 2:
                errores += 1
    for n in range(22, 64):  # resto sin recursion naive
        for k in range(0, n + 1):
            ref = math.comb(n, k) % 2
            if ref != lucas_paridad(n, k) or ref != c_memo(n, k) % 2 or ref != c_multiplicativo(n, k) % 2:
                errores += 1
    tri = pascal_dp(63)
    for n, fila in enumerate(tri):
        for k, v in enumerate(fila):
            if v % 2 != lucas_paridad(n, k):
                errores += 1
    fnp = fila_lucas(63)
    for k in range(64):
        if fnp[k] != lucas_paridad(63, k):
            errores += 1
    bitmap = triangulo_numpy(63)
    for n in range(64):
        for k in range(n + 1):
            if int(bitmap[n, k]) != lucas_paridad(n, k):
                errores += 1
    print(f"verificacion cruzada (n<=63, 7 metodos): {errores} discrepancias")
    assert errores == 0

    # (A) tiempo por coeficiente C(25,12) - el punto del borrador
    per_coef = []
    for nombre, fn in [("recursivo naive", lambda: c_recursivo(N_REF, 12)),
                       ("recursion + memo", lambda: c_memo(N_REF, 12)),
                       ("multiplicativo", lambda: c_multiplicativo(N_REF, 12)),
                       ("math.comb (C)", lambda: math.comb(N_REF, 12)),
                       ("Lucas bitwise", lambda: lucas_paridad(N_REF, 12))]:
        t, _ = medir(fn)
        per_coef.append(dict(metodo=nombre, n=N_REF, k=12, segundos=t))
        print(f"C(25,12) {nombre:18s}: {t:.3e} s", flush=True)
    base = next(p for p in per_coef if p["metodo"] == "recursivo naive")
    lucas = next(p for p in per_coef if p["metodo"] == "Lucas bitwise")
    acel = base["segundos"] / lucas["segundos"]
    print(f"aceleracion Lucas vs recursivo en C(25,12): {acel:.3e}x", flush=True)

    # (B) triangulo completo hasta n: DP vs Lucas-por-fila vs numpy
    tri_cmp = []
    for n in [64, 256, 1024]:
        t_dp, _ = medir(lambda: pascal_dp(n), 3)
        t_lu = 0.0
        for i in range(n + 1):
            t0 = time.perf_counter(); fila_lucas(i); t_lu += time.perf_counter() - t0
        t_np, _ = medir(lambda: triangulo_numpy(n), 3)
        tri_cmp.append(dict(n=n, pascal_dp=t_dp, lucas_filas_python=t_lu, numpy_vectorizado=t_np))
        print(f"triangulo n={n}: DP {t_dp:.4f}s | Lucas filas (py loop) {t_lu:.4f}s | numpy {t_np:.6f}s", flush=True)

    # (C) escala del bitmap numpy (modelo n^2/64 en bits)
    escala = []
    for n in [1024, 4096, 16384]:
        t, bm = medir(lambda: triangulo_numpy(n), 3)
        bits = int(bm.sum())
        memoria_mb = (n + 1) * (n + 1) / 8 / 1e6
        escala.append(dict(n=n, segundos=t, bits_encendidos=bits, memoria_bitmap_MB=memoria_mb,
                           frac_encendidos=bits / ((n + 1) * (n + 1))))
        print(f"bitmap n={n}: {t:.4f}s  encendidos={bits}  ({bits/((n+1)*(n+1)):.4f})", flush=True)

    salida = dict(per_coef=per_coef, aceleracion_lucas=acel, triangulos=tri_cmp, bitmap_escala=escala)
    json.dump(salida, open(str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/tmp/lucas_results.json", "w"), indent=1)
    print("listo lucas")

if __name__ == "__main__":
    main()
