# ============================================================
#  CREATE YOUR INFINITY 3.3 | Math Fest Edition
#  Versión optimizada en complejidad computacional
#  (conserva las mejoras 3.2: colormaps científicos, encabezado,
#   barras de progreso y descargas automáticas)
# ============================================================
#  Cambios de complejidad respecto a la 3.2:
#   1. Kernels iterativos -> CONJUNTO ACTIVO COMPACTADO:
#      en vez de recalcular TODO el plano en cada paso
#      (O(W·H·k_max)), se eliminan los puntos que escapan o
#      convergen y el bucle solo trabaja sobre los supervivientes.
#      Coste O(Σ_k |A_k|) con |A_k| decreciente; el bucle termina
#      apenas el conjunto se vacía.
#   2. Atractores -> ARRANQUE TEMPLADO (warm start): el auto-
#      encuadre devuelve su nube de órbitas ya asentadas sobre el
#      atractor y se usa como semilla; todas las iteraciones son
#      productivas (menos puntos, misma calidad: 150k vs 180k).
#   3. Lyapunov -> float32 (mitad de memoria y ancho de banda).
#   4. API de colormaps moderna (matplotlib.colormaps) y corrección
#      del borrado de la figura por clear_output en la galería.
# ============================================================

import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt

# ------------------------------------------------------------
# 1. Paletas profesionales (colormaps científicos de matplotlib)
# ------------------------------------------------------------
PALETAS = [
    'turbo', 'plasma', 'viridis', 'inferno',
    'magma', 'twilight_shifted', 'spring', 'autumn'
]
NOMBRES_PALETAS = [
    "Turbo (Espectro Neón)", "Plasma (Fuego Violeta)", "Viridis (Científico)",
    "Inferno (Alta Energía)", "Magma (Cósmico)", "Twilight (Galaxia)",
    "Spring (Primavera)", "Autumn (Otoño)"
]

def get_cmap(i):
    """Colormap científico por índice (API moderna, sin deprecaciones)."""
    try:
        return mpl.colormaps[PALETAS[i]]
    except Exception:
        return mpl.colormaps['viridis']

def fit_view(xlim, ylim, W, H):
    """Expande el eje corto para llenar el lienzo sin deformar."""
    x0, x1 = xlim; y0, y1 = ylim
    dx, dy = x1 - x0, y1 - y0
    objetivo = H / W
    if dy < dx * objetivo:
        cy = 0.5 * (y0 + y1); medio = 0.5 * dx * objetivo
        return (x0, x1), (cy - medio, cy + medio)
    cx = 0.5 * (x0 + x1); medio = 0.5 * dy / objetivo
    return (cx - medio, cx + medio), (y0, y1)


# ------------------------------------------------------------
# 2. Motor de conjunto activo (núcleo de la optimización)
#    Cada kernel mantiene (idx, Z, [C], [extras]) SOLO con los
#    puntos vivos; los que salen escriben su resultado en el
#    plano global y desaparecen de los arrays de trabajo.
# ------------------------------------------------------------
def _activos(z0, C):
    """Estado inicial compactado: (idx plano, Z activo, C activo)."""
    idx = np.arange(z0.size)
    Z = z0.ravel().copy()
    Cc = C.ravel() if np.ndim(C) > 0 else C
    return idx, Z, Cc


def _reducir(idx, Z, Cc, salir, C_var):
    """Elimina los puntos que salieron (escapan/convergen)."""
    queda = ~salir
    idx = idx[queda]
    Z = Z[queda]
    if C_var:
        Cc = Cc[queda]
    return idx, Z, Cc


# ------------------------------------------------------------
# 3. Kernels matemáticos (todos con conjunto activo)
# ------------------------------------------------------------
def _escape_kernel(mapa, z0, C, R2, max_iter, power=2.0):
    """Familia z^n + c y variantes. Color suavizado:
    mu = k + 1 - log(log|z|/log R)/log(p). O(Σ|A_k|)."""
    idx, Z, Cc = _activos(z0, C)
    C_var = np.ndim(C) > 0
    Me = np.full(z0.size, float(max_iter), np.float32)
    logR = 0.5 * np.log(R2)
    lp = np.log(max(float(power), 2.0))
    with np.errstate(all="ignore"):
        for k in range(max_iter):
            if idx.size == 0:
                break
            Zn = mapa(Z, Cc)
            mag2 = Zn.real * Zn.real + Zn.imag * Zn.imag
            esc = mag2 > R2
            if esc.any():
                gidx = idx[esc]
                mag = np.sqrt(mag2[esc])
                Me[gidx] = (k + 1) - np.log(np.log(mag) / logR) / lp
                idx, Z, Cc = _reducir(idx, Zn, Cc, esc, C_var)   # avanzar al estado nuevo
            else:
                Z = Zn
    vivo = np.zeros(z0.size, bool)
    vivo[idx] = True
    return Me.reshape(z0.shape), vivo.reshape(z0.shape)

def _phoenix_kernel(z0, cpar, p, max_iter):
    """Phoenix: z <- z^2 + c + p*z_(n-1). O(Σ|A_k|)."""
    R = float(np.clip((abs(cpar) + 2.0) / max(0.2, 1.0 - 2.0 * abs(p)), 2.0, 60.0))
    R2 = R * R
    idx, Z, _ = _activos(z0, None)
    Zp = np.zeros_like(Z)
    Me = np.full(z0.size, float(max_iter), np.float32)
    with np.errstate(all="ignore"):
        for k in range(max_iter):
            if idx.size == 0:
                break
            Zn = Z * Z + cpar + p * Zp
            mag2 = Zn.real * Zn.real + Zn.imag * Zn.imag
            esc = mag2 > R2
            if esc.any():
                gidx = idx[esc]
                mag = np.sqrt(mag2[esc])
                Me[gidx] = (k + 1) - np.log2(np.log2(mag))
            queda = ~esc
            idx = idx[queda]
            Zp = np.where(queda, Z, Zp)[queda]   # el historial se compacta igual
            Z = Zn[queda]
    vivo = np.zeros(z0.size, bool)
    vivo[idx] = True
    return Me.reshape(z0.shape), vivo.reshape(z0.shape)

def _mascara_viva(idx, shape):
    """Plano booleano de supervivientes a partir del índice compacto."""
    vivo = np.zeros(int(np.prod(shape)) if shape else idx.size, bool)
    vivo[idx] = True
    return vivo.reshape(shape)

def _nova_kernel(C, R, max_iter, p=3, eps=1e-6):
    """Nova (Newton relajado + c). Converge si dz < eps. O(Σ|A_k|)."""
    idx, Z, Cc = _activos(np.ones_like(C), C)
    Me = np.full(C.size, float(max_iter), np.float32)
    with np.errstate(all="ignore"):
        for k in range(max_iter):
            if idx.size == 0:
                break
            g = (Z**p - 1) / (p * Z**(p - 1))
            Zn = Z - R * g + Cc
            Zn = np.where(np.isfinite(Zn), Zn, 1e6)
            conv = np.abs(Zn - Z) < eps
            if conv.any():
                Me[idx[conv]] = k + 1
                idx, Z, Cc = _reducir(idx, Zn, Cc, conv, True)   # avanzar al estado nuevo
            else:
                Z = Zn
    return Me.reshape(C.shape), _mascara_viva(idx, C.shape)

def _magnet_kernel(C, max_iter, R2=1e4, eps=1e-6):
    """Magnet 1: converge a z=1 o escapa a infinito. O(Σ|A_k|)."""
    idx, Z, Cc = _activos(np.zeros_like(C), C)
    Me = np.full(C.size, float(max_iter), np.float32)
    logR = 0.5 * np.log(R2)
    with np.errstate(all="ignore"):
        for k in range(max_iter):
            if idx.size == 0:
                break
            num = Z * Z + Cc - 1
            den = 2 * Z + Cc - 2
            Zn = (num / den) ** 2
            Zn = np.where(np.isfinite(Zn), Zn, 1e6)
            mag2 = Zn.real * Zn.real + Zn.imag * Zn.imag
            esc = mag2 > R2
            conv = np.abs(Zn - 1) < eps
            if esc.any():
                gidx = idx[esc]
                mag = np.sqrt(mag2[esc])
                Me[gidx] = (k + 1) - np.log(np.log(mag) / logR) / np.log(2.0)
            if conv.any():
                Me[idx[conv]] = k + 1          # la convergencia manda (como en 3.2)
            salir = esc | conv
            if salir.any():
                idx, Z, Cc = _reducir(idx, Zn, Cc, salir, True)   # avanzar al estado nuevo
            else:
                Z = Zn
    return Me.reshape(C.shape), _mascara_viva(idx, C.shape)

def _newton_halley_kernel(z0, paso, max_iter, raices, eps=1e-9):
    """Newton/Halley genéricos: `paso(Z)` devuelve (Zn, f).
    Convergencia cuadrática/cúbica: el conjunto activo se vacía
    en pocas iteraciones. O(Σ|A_k|)."""
    idx, Z, _ = _activos(z0, None)
    Me = np.full(z0.size, float(max_iter), np.float32)
    basin = np.zeros(z0.size, np.int8)
    with np.errstate(all="ignore"):
        for k in range(max_iter):
            if idx.size == 0:
                break
            Zn, f = paso(Z)
            Zn = np.where(np.isfinite(Zn), Zn, 1e6)
            conv = np.abs(Zn - Z) < eps
            if conv.any():
                gidx = idx[conv]
                Me[gidx] = k + 1
                dist = np.stack([np.abs(Z[conv] - r) for r in raices], axis=0)
                basin[gidx] = np.argmin(dist, axis=0)
                idx, Z, _ = _reducir(idx, Zn, None, conv, False)   # avanzar al estado nuevo
            else:
                Z = Zn
    shape = z0.shape
    vivo = np.zeros(z0.size, bool)
    vivo[idx] = True
    return Me.reshape(shape), vivo.reshape(shape), basin.reshape(shape)

def _paso_newton(Z):
    f = Z**3 - 1
    return Z - f / (3 * Z**2), f

def _paso_halley(Z):
    f = Z**3 - 1; fp = 3 * Z**2; fpp = 6 * Z
    den = 2 * fp * fp - f * fpp
    return Z - 2 * f * fp / den, f

def _lyapunov(W, H, xlim, ylim, seq, n_iter, skip=80):
    """Exponente de Lyapunov en float32: mitad de memoria y de
    ancho de banda que float64 (O((skip+n)·H·W) inherente)."""
    xs = np.linspace(xlim[0], xlim[1], W, dtype=np.float32)
    ys = np.linspace(ylim[0], ylim[1], H, dtype=np.float32)
    rA = np.broadcast_to(xs[None, :], (H, W))
    rB = np.broadcast_to(ys[:, None], (H, W))
    orden = [rA if ch == "A" else rB for ch in (seq or "AB")]
    z = np.full((H, W), 0.5, np.float32)
    lam = np.zeros((H, W), np.float32)
    n = max(10, n_iter)
    with np.errstate(all="ignore"):
        for k in range(skip + n):
            r = orden[k % len(orden)]
            if k >= skip:
                val = np.maximum(np.abs(r * (1.0 - 2.0 * z)), np.float32(1e-12))
                lam += np.log(val)
            z = r * z * (1.0 - z)
            z = np.nan_to_num(np.clip(z, -1e6, 1e6), nan=np.float32(0.5))
    return lam / n

# ------------------------------------------------------------
# 4. Mapas de densidad (bincount por bloques + warm start)
# ------------------------------------------------------------
def _extent_auto(mapa, params, n=150_000, pasos=30, margen=0.08):
    """Auto-encuadre; devuelve ((xlim, ylim), nube_init) donde la
    nube de órbitas supervivientes ya está asentada sobre el
    atractor (warm start para _densidad)."""
    rng = np.random.default_rng(7)
    x = rng.uniform(-1, 1, n); y = rng.uniform(-1, 1, n)

    def paso(x, y):
        x, y = mapa(x, y, params)
        x = np.nan_to_num(np.clip(x, -1e6, 1e6), nan=0.0)
        y = np.nan_to_num(np.clip(y, -1e6, 1e6), nan=0.0)
        return x, y

    nube = None
    with np.errstate(all="ignore"):
        for _ in range(pasos):
            x, y = paso(x, y)
        vivo = (np.abs(x) < 1e3) & (np.abs(y) < 1e3)
        if vivo.sum() >= 500:
            x, y = x[vivo], y[vivo]
            for _ in range(20):
                x, y = paso(x, y)
            ok2 = (np.abs(x) < 1e3) & (np.abs(y) < 1e3)
            nube = (x[ok2], y[ok2])
    xa, xb = np.percentile(x, [1, 99]); ya, yb = np.percentile(y, [1, 99])
    if not (np.isfinite(xa) and np.isfinite(xb) and np.isfinite(ya) and np.isfinite(yb)):
        xa, xb, ya, yb = -2.2, 2.2, -2.2, 2.2
    mx, my = margen * (xb - xa), margen * (yb - ya)
    return ((xa - mx, xb + mx), (ya - my, yb + my)), nube

def _semilla_atractor(nube, n_objetivo=120_000):
    """Nube de arranque templado: rellena con copias jitteradas
    hasta n_objetivo órbitas (copia idéntica permanecería
    pegada al mismo atractor y no aportaría densidad)."""
    if nube is None or nube[0].size == 0:
        return None
    x, y = nube
    piezas_x, piezas_y = [x], [y]
    total = x.size
    rng = np.random.default_rng(11)
    while total < n_objetivo:
        jx = x + rng.normal(0, 1e-6, x.size)
        jy = y + rng.normal(0, 1e-6, y.size)
        piezas_x.append(jx); piezas_y.append(jy)
        total += x.size
    return np.concatenate(piezas_x)[:n_objetivo], np.concatenate(piezas_y)[:n_objetivo]

def _densidad(mapa, params, W, H, xlim, ylim, n_puntos, n_iter, seed=7, init=None):
    """Histograma de órbitas; warm start opcional + bincount por
    bloques. Coste O(K·m + (m/16)·H·W)."""
    sem = _semilla_atractor(init, n_puntos) if init is not None else None
    if sem is not None:
        x, y = sem
    else:
        rng = np.random.default_rng(seed)
        x = rng.uniform(-0.5, 0.5, n_puntos); y = rng.uniform(-0.5, 0.5, n_puntos)
    dens = np.zeros(H * W, np.int32)
    x0, x1 = xlim; y0, y1 = ylim
    sx = (W - 1) / (x1 - x0); sy = (H - 1) / (y1 - y0)
    with np.errstate(all="ignore"):
        for _ in range(n_iter):
            x, y = mapa(x, y, params)
            x = np.nan_to_num(np.clip(x, -1e6, 1e6), nan=0.0)
            y = np.nan_to_num(np.clip(y, -1e6, 1e6), nan=0.0)
            ix = ((x - x0) * sx).astype(np.int64)
            iy = ((y - y0) * sy).astype(np.int64)
            ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
            dens += np.bincount(iy[ok] * W + ix[ok], minlength=H * W)[: H * W]
    return dens.reshape(H, W)

def _map_clifford(x, y, a):
    a, b, c, d = a
    return np.sin(a * y) + c * np.cos(a * x), np.sin(b * x) + d * np.cos(b * y)
def _map_dejong(x, y, a):
    a, b, c, d = a
    return np.sin(a * y) - np.cos(b * x), np.sin(c * x) - np.cos(d * y)
def _map_tinkerbell(x, y, a):
    a, b, c, d = a
    return x * x - y * y + a * x + b * y, 2 * x * y + c * x + d * y

def _popcorn(W, H, xlim, ylim, h, n_iter=36):
    """Popcorn de Pickover (grid por pixel, sin escape posible)."""
    xs = np.linspace(xlim[0], xlim[1], W); ys = np.linspace(ylim[0], ylim[1], H)
    X, Y = np.meshgrid(xs, ys); x, y = X.copy(), Y.copy()
    dens = np.zeros(H * W, np.int32)
    x0, y0v = xlim[0], ylim[0]
    sx = (W - 1) / (xlim[1] - xlim[0]); sy = (H - 1) / (ylim[1] - ylim[0])
    with np.errstate(all="ignore"):
        for k in range(n_iter):
            xn = x - h * np.sin(y + np.tan(3 * y)); yn = y - h * np.sin(x + np.tan(3 * x))
            x = np.nan_to_num(np.clip(xn, -1e5, 1e5), nan=0.0)
            y = np.nan_to_num(np.clip(yn, -1e5, 1e5), nan=0.0)
            if k >= 2:
                ix = ((x - x0) * sx).astype(np.int64); iy = ((y - y0v) * sy).astype(np.int64)
                ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
                dens += np.bincount(iy[ok] * W + ix[ok], minlength=H * W)[: H * W]
    return dens.reshape(H, W)

def _fern(W, H, xlim, ylim, n_puntos=350_000, n_iter=26, seed=3):
    """Helecho de Barnsley (IFS, juego del caos)."""
    rng = np.random.default_rng(seed)
    x = rng.uniform(-0.2, 0.2, n_puntos); y = rng.uniform(0.0, 0.4, n_puntos)
    dens = np.zeros(H * W, np.int32)
    x0, y0v = xlim[0], ylim[0]
    sx = (W - 1) / (xlim[1] - xlim[0]); sy = (H - 1) / (ylim[1] - ylim[0])
    for k in range(n_iter):
        u = rng.random(n_puntos)
        i0, i1 = u < 0.01, (u >= 0.01) & (u < 0.86)
        i2, i3 = (u >= 0.86) & (u < 0.93), u >= 0.93
        xn = np.where(i0, 0.0, np.where(i1, 0.85 * x + 0.04 * y, np.where(i2, 0.2 * x - 0.26 * y, -0.15 * x + 0.28 * y)))
        yn = np.where(i0, 0.16 * y, np.where(i1, -0.04 * x + 0.85 * y + 1.6, np.where(i2, 0.23 * x + 0.22 * y + 1.6, 0.26 * x + 0.24 * y + 0.44)))
        x, y = xn, yn
        if k >= 2:
            ix = ((x - x0) * sx).astype(np.int64); iy = ((y - y0v) * sy).astype(np.int64)
            ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
            dens += np.bincount(iy[ok] * W + ix[ok], minlength=H * W)[: H * W]
    return dens.reshape(H, W)

def _sierpinski(W, H, xlim, ylim, n_puntos=500_000, n_iter=30, seed=5):
    """Triángulo de Sierpinski (juego del caos, 3 vértices)."""
    rng = np.random.default_rng(seed)
    vx, vy = np.array([0.0, 1.0, 0.5]), np.array([0.0, 0.0, np.sqrt(3) / 2])
    x = rng.uniform(0, 1, n_puntos); y = rng.uniform(0, 0.87, n_puntos)
    dens = np.zeros(H * W, np.int32)
    x0, y0v = xlim[0], ylim[0]
    sx = (W - 1) / (xlim[1] - xlim[0]); sy = (H - 1) / (ylim[1] - ylim[0])
    for k in range(n_iter):
        j = rng.integers(0, 3, n_puntos)
        x = (x + vx[j]) / 2; y = (y + vy[j]) / 2
        if k >= 2:
            ix = ((x - x0) * sx).astype(np.int64); iy = ((y - y0v) * sy).astype(np.int64)
            ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
            dens += np.bincount(iy[ok] * W + ix[ok], minlength=H * W)[: H * W]
    return dens.reshape(H, W)

# ------------------------------------------------------------
# 5. META y Dispatcher
# ------------------------------------------------------------
RAICES_CUBICAS = np.exp(2j * np.pi * np.arange(3) / 3)

META = {
    "Mandelbrot": dict(grupo=0, view=(-0.6, 0.0, 3.2), iter=150, kernel="escape", formula="z <- z^2 + c", costo="Bajo", params=set()),
    "Julia": dict(grupo=0, view=(0.0, 0.0, 3.4), iter=150, kernel="escape", formula="z <- z^2 + c", costo="Bajo", params={"c"}, c=(-0.4, 0.6)),
    "Burning Ship": dict(grupo=0, view=(-0.5, 0.0, 4.0), iter=120, kernel="escape", formula="z <- (|Re|+i|Im|)^2 + c", costo="Bajo", params=set()),
    "Tricorn": dict(grupo=0, view=(-0.4, 0.0, 3.6), iter=120, kernel="escape", formula="z <- conj(z)^2 + c", costo="Bajo", params=set()),
    "Multibrot": dict(grupo=0, view=(0.0, 0.0, 2.8), iter=120, kernel="escape", formula="z <- z^d + c", costo="Bajo", params={"d"}),
    "Celtic": dict(grupo=0, view=(-0.5, 0.0, 3.4), iter=120, kernel="escape", formula="z <- |Re(z^2)| + iIm(z^2) + c", costo="Bajo", params=set()),
    "Buffalo": dict(grupo=0, view=(-0.5, 0.0, 3.4), iter=120, kernel="escape", formula="z <- |Re| + i|Im| + c", costo="Bajo", params=set()),
    "Phoenix": dict(grupo=1, view=(0.0, 0.0, 2.8), iter=150, kernel="phoenix", formula="z <- z^2 + c + p*z_(n-1)", costo="Medio", params={"c", "p"}, c=(0.56667, 0.0)),
    "Nova": dict(grupo=1, view=(0.0, 0.0, 1.6), iter=200, kernel="nova", formula="z <- z - R(z^3-1)/(3z^2) + c", costo="Medio", params={"R"}),
    "Magnet 1": dict(grupo=1, view=(0.0, 0.0, 4.0), iter=200, kernel="magnet", formula="z <- ((z^2+c-1)/(2z+c-2))^2", costo="Medio", params=set()),
    "Newton": dict(grupo=1, view=(0.0, 0.0, 4.4), iter=80, kernel="newton", formula="Newton z^3 - 1 = 0", costo="Medio", params=set()),
    "Halley": dict(grupo=1, view=(0.0, 0.0, 4.4), iter=50, kernel="halley", formula="Halley z^3 - 1 = 0", costo="Medio", params=set()),
    "Lyapunov": dict(grupo=2, view=(3.0, 3.0, 2.0), iter=220, kernel="lyapunov", formula="lambda de z <- r z(1-z)", costo="Alto", params={"seq"}, exact_view=True),
    "Clifford": dict(grupo=2, view=(0.0, 0.0, 4.4), iter=140, kernel="attractor", formula="x'=sen(ay)+c cos(ax); y'=sen(bx)+d cos(by)", costo="Alto", params={"abc"}, mapa=_map_clifford, abc=(-1.4, 1.6, 1.0, 0.7), zoomable=False),
    "De Jong": dict(grupo=2, view=(0.0, 0.0, 4.4), iter=140, kernel="attractor", formula="x'=sen(ay)-cos(bx); y'=sen(cx)-cos(dy)", costo="Alto", params={"abc"}, mapa=_map_dejong, abc=(1.4, -2.3, 2.4, -2.1), zoomable=False),
    "Tinkerbell": dict(grupo=2, view=(0.0, 0.0, 3.6), iter=140, kernel="attractor", formula="x'=x^2-y^2+ax+by; y'=2xy+cx+dy", costo="Alto", params={"abc"}, mapa=_map_tinkerbell, abc=(0.9, -0.6, 2.0, 0.5), zoomable=False),
    "Popcorn": dict(grupo=2, view=(0.0, 0.0, 6.0), iter=36, kernel="popcorn", formula="x <- x - h sen(y+tan 3y)", costo="Alto", params={"h"}),
    "Helecho de Barnsley": dict(grupo=2, view=(0.25, 5.0, 7.0), iter=26, kernel="fern", formula="IFS de Barnsley", costo="Alto", params=set(), portrait=True, zoomable=False),
    "Triangulo Sierpinski": dict(grupo=2, view=(0.5, 0.433, 1.26), iter=30, kernel="sierpinski", formula="Juego del caos", costo="Alto", params=set(), zoomable=False),
}

def _rgb_de(norm, palette_idx, invert=False, oscuro=None):
    if invert: norm = 1.0 - norm
    rgb = get_cmap(palette_idx)(np.clip(norm, 0.0, 1.0))[..., :3].astype(np.float32)
    if oscuro is not None:
        rgb[oscuro] = (0.0, 0.0, 0.0)
    return rgb

def _norm_escape(M, vivo, max_iter):
    esc = M[~vivo]; ref = np.percentile(esc, 99) if esc.size else float(max_iter)
    return M / max(float(ref), 1.0)

def _norm_converge(M, max_iter, p=98):
    fin = M[M < max_iter - 0.5]; ref = np.percentile(fin, p) if fin.size else float(max_iter)
    return 1.0 - M / max(float(ref), 2.0)

def generar_fractal(tipo, W=800, H=560, xlim=None, ylim=None, max_iter=None, palette_idx=0, invert=False, c=None, d=None, p=None, abc=None, h_pop=None, seq="AB", R_nova=1.0):
    m = META[tipo]
    if max_iter is None: max_iter = m["iter"]
    if c is None: c = m.get("c", (-0.4, 0.6))
    if d is None: d = 3
    if p is None: p = -0.5
    if abc is None: abc = m.get("abc", (-1.4, 1.6, 1.0, 0.7))
    if h_pop is None: h_pop = 1.0
    if m.get("portrait"): W, H = H, W

    nube = None
    if m["kernel"] == "attractor":
        (xlim, ylim), nube = _extent_auto(m["mapa"], abc)
        xlim, ylim = fit_view(xlim, ylim, W, H)
    else:
        cx, cy, s = m["view"]
        if xlim is None: xlim = (cx - s / 2, cx + s / 2)
        if ylim is None: ylim = (cy - s * H / (2 * W), cy + s * H / (2 * W))
        if not m.get("exact_view"): xlim, ylim = fit_view(xlim, ylim, W, H)

    xs = np.linspace(xlim[0], xlim[1], W)
    ys = np.linspace(ylim[0], ylim[1], H)
    plano = xs[None, :] + 1j * ys[:, None]
    kernel = m["kernel"]

    if kernel == "escape":
        cpar = complex(*c) if "c" in m["params"] else plano
        z0 = plano if tipo == "Julia" else np.zeros_like(plano)
        pot = float(d) if tipo == "Multibrot" else 2.0
        if tipo == "Burning Ship": mapa = lambda Z, C: (np.abs(Z.real) + 1j * np.abs(Z.imag)) ** 2 + C
        elif tipo == "Tricorn": mapa = lambda Z, C: np.conj(Z) ** 2 + C
        elif tipo == "Celtic": mapa = lambda Z, C: np.abs((Z * Z).real) + 1j * (Z * Z).imag + C
        elif tipo == "Buffalo": mapa = lambda Z, C: np.abs((Z * Z).real) + 1j * np.abs((Z * Z).imag) + C
        elif tipo == "Multibrot": dd = int(d); mapa = lambda Z, C: Z ** dd + C
        else: mapa = lambda Z, C: Z * Z + C
        M, vivo = _escape_kernel(mapa, z0, cpar, 4.0, max_iter, pot)
        return _rgb_de(_norm_escape(M, vivo, max_iter), palette_idx, invert, oscuro=vivo), xlim, ylim

    if kernel == "phoenix":
        M, vivo = _phoenix_kernel(plano, complex(*c), float(p), max_iter)
        return _rgb_de(_norm_escape(M, vivo, max_iter), palette_idx, invert, oscuro=vivo), xlim, ylim
    if kernel == "nova":
        M, vivo = _nova_kernel(plano, float(R_nova), max_iter)
        return _rgb_de(_norm_converge(M, max_iter), palette_idx, invert), xlim, ylim
    if kernel == "magnet":
        M, vivo = _magnet_kernel(plano, max_iter)
        return _rgb_de(_norm_converge(M, max_iter), palette_idx, invert), xlim, ylim
    if kernel == "newton":
        M, vivo, basin = _newton_halley_kernel(plano, _paso_newton, max_iter, RAICES_CUBICAS)
        rgb = _rgb_de(_norm_converge(M, max_iter), palette_idx, invert)
        rgb[vivo == False] *= np.array([1.0, 0.8, 0.62])[np.maximum(basin[vivo == False], 0)][:, None]
        return rgb, xlim, ylim
    if kernel == "halley":
        M, vivo, basin = _newton_halley_kernel(plano, _paso_halley, max_iter, RAICES_CUBICAS)
        rgb = _rgb_de(_norm_converge(M, max_iter), palette_idx, invert)
        rgb[vivo == False] *= np.array([1.0, 0.8, 0.62])[np.maximum(basin[vivo == False], 0)][:, None]
        return rgb, xlim, ylim
    if kernel == "lyapunov":
        lam = _lyapunov(W, H, xlim, ylim, seq, max_iter)
        p1, p99 = np.percentile(lam, [1, 99]); norm = (lam - p1) / max(p99 - p1, 1e-9)
        return _rgb_de(norm, palette_idx, invert), xlim, ylim
    if kernel == "attractor":
        dens = _densidad(m["mapa"], abc, W, H, xlim, ylim,
                         n_puntos=150_000 if nube is not None else 180_000,
                         n_iter=int(max_iter), init=nube)
        v = np.log1p(dens); ref = np.percentile(v, 99.7)
        return _rgb_de(v / max(ref, 1e-9), palette_idx, invert), xlim, ylim
    if kernel == "popcorn":
        dens = _popcorn(W, H, xlim, ylim, float(h_pop), n_iter=int(max_iter))
        v = np.log1p(dens); ref = np.percentile(v, 99.7)
        return _rgb_de(v / max(ref, 1e-9), palette_idx, invert), xlim, ylim
    if kernel == "fern":
        dens = _fern(W, H, xlim, ylim, n_iter=int(max_iter))
        v = np.log1p(dens); ref = np.percentile(v, 99.5)
        return _rgb_de(v / max(ref, 1e-9), palette_idx, invert), xlim, ylim
    if kernel == "sierpinski":
        dens = _sierpinski(W, H, xlim, ylim, n_iter=int(max_iter))
        v = np.log1p(dens); ref = np.percentile(v, 99.5)
        return _rgb_de(v / max(ref, 1e-9), palette_idx, invert), xlim, ylim

    raise ValueError(f"Tipo no reconocido: {tipo}")

# ------------------------------------------------------------
# 6. Presets famosos
# ------------------------------------------------------------
PRESETS = {
    "Mandelbrot": [
        ("Vista completa", dict(center=(-0.6, 0.0), scale=3.2, iter=150)),
        ("Valle de los caballitos", dict(center=(-0.7453, 0.1127), scale=0.05, iter=350)),
        ("Valle de los elefantes", dict(center=(0.275, 0.008), scale=0.08, iter=250)),
        ("Espiral (Misiurewicz)", dict(center=(-0.77568377, 0.13646737), scale=0.01, iter=400)),
        ("Espiral profunda", dict(center=(-0.743643887037151, 0.13182590420533), scale=0.008, iter=600)),
    ],
    "Julia": [
        ("Clasico c = -0.4+0.6i", dict(c=(-0.4, 0.6), iter=150)),
        ("Conejo de Douady", dict(c=(-0.123, 0.745), iter=150)),
        ("San Marco", dict(c=(-0.75, 0.0), iter=150)),
        ("Rayo", dict(c=(-0.74543, 0.11301), iter=200)),
        ("Disco de Siegel", dict(c=(-0.390541, -0.587578), iter=200)),
    ],
    "Burning Ship": [
        ("Vista completa", dict(center=(-0.5, 0.0), scale=4.0, iter=120)),
        ("La nave", dict(center=(-1.755, -0.02), scale=0.12, iter=300)),
        ("Antenas en llamas", dict(center=(-1.743, -0.03), scale=0.05, iter=350)),
    ],
    "Tricorn": [("Vista completa", dict(center=(-0.4, 0.0), scale=3.6, iter=120)), ("Centro detallado", dict(center=(0.0, 0.0), scale=1.0, iter=220))],
    "Multibrot": [("Vista d=3", dict(d=3, iter=120)), ("Vista d=5", dict(d=5, iter=160)), ("Vista d=8", dict(d=8, iter=220))],
    "Celtic": [("Vista completa", dict(center=(-0.5, 0.0), scale=3.4, iter=120))],
    "Buffalo": [("Vista completa", dict(center=(-0.5, 0.0), scale=3.4, iter=120))],
    "Phoenix": [("Fenix clasico", dict(c=(0.56667, 0.0), p=-0.5, iter=150)), ("Alas", dict(c=(0.4, 0.0), p=-0.6, iter=220))],
    "Nova": [("Vista R=1.0", dict(R_nova=1.0, iter=220)), ("Relajado R=1.5", dict(center=(0.0, 0.0), scale=1.2, R_nova=1.5, iter=280))],
    "Magnet 1": [("Vista completa", dict(iter=200)), ("Nucleo", dict(center=(0.0, 0.0), scale=1.2, iter=300))],
    "Newton": [("Vista completa", dict(iter=80)), ("Fronteras", dict(center=(0.0, 0.6), scale=2.0, iter=120))],
    "Halley": [("Vista completa", dict(iter=50))],
    "Lyapunov": [("Zera (AB)", dict(seq="AB", iter=220)), ("AAB", dict(seq="AAB", iter=220)), ("ABBB", dict(seq="ABBB", iter=220))],
    "Clifford": [("Clasico", dict(abc=(-1.4, 1.6, 1.0, 0.7))), ("Fantasma", dict(abc=(-2.24, 0.43, -0.65, -2.43))), ("Mariposa", dict(abc=(1.6, -1.2, 0.1, -1.2)))],
    "De Jong": [("Clasico", dict(abc=(1.4, -2.3, 2.4, -2.1))), ("Nebulosa", dict(abc=(-2.24, 0.43, -0.65, -2.43)))],
    "Tinkerbell": [("Clasico", dict(abc=(0.9, -0.6, 2.0, 0.5)))],
    "Popcorn": [("Clasico h=1.0", dict(h_pop=1.0, iter=36)), ("Fino h=0.5", dict(h_pop=0.5, iter=48))],
    "Helecho de Barnsley": [("Helecho completo", dict(iter=26))],
    "Triangulo Sierpinski": [("Vista completa", dict(iter=30))],
}
