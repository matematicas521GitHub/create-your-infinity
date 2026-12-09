# ============================================================
#  CREATE YOUR INFINITY 3.3 | Math Fest Edition
#  Código fuente por celdas (idéntico al notebook .ipynb).
#  Motor optimizado: conjunto activo compactado (O(Σ|A_k|)),
#  warm start en atractores y Lyapunov en float32.
# ============================================================

# --- Celda 1: Instalación de dependencias ---
!pip install -q ipywidgets ipyevents pillow

# --- Celda 2: Núcleo Matemático y Paletas (motor optimizado) ---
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

# --- Celda 3: Interfaz interactiva y Explorador ---
# --- Celda 3: Interfaz interactiva y Explorador ---
import io, time, math
import ipywidgets as widgets
from IPython.display import display, Image as IPImage, clear_output
from PIL import Image as PILImage


RES_OPCIONES = [("Rapida 480x336", (480, 336)), ("Media 800x560", (800, 560)), ("Alta 1100x770", (1100, 770))]

def _rgb_a_bytes(rgb, flip=True):
    a = np.flipud(rgb) if flip else rgb
    a = (np.clip(a, 0.0, 1.0) * 255).astype(np.uint8)
    buf = io.BytesIO()
    PILImage.fromarray(a).save(buf, format="PNG")
    return buf.getvalue()

def _descargar(nombre):
    try:
        from google.colab import files
        files.download(nombre)
    except Exception:
        pass

class FractalExplorer:
    def __init__(self):
        self.tipo = "Mandelbrot"
        m = META[self.tipo]
        self.center = tuple(m["view"][:2])
        self.scale = m["view"][2]
        self.xlim = self.ylim = None
        self._factor = 1.0
        self._cine = False

        # Widgets de seleccion
        orden = sorted(META, key=lambda t: (META[t]["grupo"], t))
        self.tipo_w = widgets.Dropdown(options=[(t, t) for t in orden], value=self.tipo, description="Fractal:", layout=widgets.Layout(width="280px"))
        self.preset_w = widgets.Dropdown(options=[("-- elegir preset --", None)], value=None, description="Presets:", layout=widgets.Layout(width="280px"))
        self.palette_w = widgets.Dropdown(options=[(n, i) for i, n in enumerate(NOMBRES_PALETAS)], value=0, description="Paleta:", layout=widgets.Layout(width="280px"))
        self.invert_w = widgets.Checkbox(value=False, description="Invertir paleta", indent=False)
        self.auto_w = widgets.Checkbox(value=True, indent=False, description="Auto-config al cambiar")
        self.iter_w = widgets.IntSlider(value=m["iter"], min=30, max=1000, step=10, description="Iteraciones:", continuous_update=False, layout=widgets.Layout(width="280px"))
        self.res_w = widgets.Dropdown(options=RES_OPCIONES, value=(800, 560), description="Resolucion:", layout=widgets.Layout(width="280px"))
        self._cambios_bloqueados = False

        # Parametros
        sw = dict(continuous_update=False, layout=widgets.Layout(width="280px"))
        self.c_real_w = widgets.FloatSlider(value=-0.4, min=-2, max=2, step=0.001, description="c real:", **sw)
        self.c_imag_w = widgets.FloatSlider(value=0.6, min=-2, max=2, step=0.001, description="c imag:", **sw)
        self.d_w = widgets.IntSlider(value=3, min=2, max=10, step=1, description="grado d:", **sw)
        self.p_w = widgets.FloatSlider(value=-0.5, min=-1, max=1, step=0.01, description="p (fenix):", **sw)
        self.R_w = widgets.FloatSlider(value=1.0, min=0.3, max=2.5, step=0.05, description="R (nova):", **sw)
        self.h_w = widgets.FloatSlider(value=1.0, min=0.2, max=2.0, step=0.05, description="h (popcorn):", **sw)
        self.seq_w = widgets.Text(value="AB", description="Cadena:", layout=widgets.Layout(width="280px"))
        self.a_w = widgets.FloatSlider(value=-1.4, min=-3, max=3, step=0.01, description="a:", **sw)
        self.b_w = widgets.FloatSlider(value=1.6, min=-3, max=3, step=0.01, description="b:", **sw)
        self.abc_c_w = widgets.FloatSlider(value=1.0, min=-3, max=3, step=0.01, description="c (atractor):", **sw)
        self.d_abc_w = widgets.FloatSlider(value=0.7, min=-3, max=3, step=0.01, description="d (atractor):", **sw)
        self._todos_param = [self.c_real_w, self.c_imag_w, self.d_w, self.p_w, self.R_w, self.h_w, self.seq_w, self.a_w, self.b_w, self.abc_c_w, self.d_abc_w]

        # Botones
        self.btn_zoom_in = widgets.Button(description="Zoom +", button_style="primary", layout=widgets.Layout(width="auto"))
        self.btn_zoom_out = widgets.Button(description="Zoom −", layout=widgets.Layout(width="auto"))
        self.btn_reset = widgets.Button(description="Reset", layout=widgets.Layout(width="auto"))
        self.btn_up = widgets.Button(description="↑", layout=widgets.Layout(width="40px"))
        self.btn_down = widgets.Button(description="↓", layout=widgets.Layout(width="40px"))
        self.btn_left = widgets.Button(description="←", layout=widgets.Layout(width="40px"))
        self.btn_right = widgets.Button(description="→", layout=widgets.Layout(width="40px"))
        self.btn_png = widgets.Button(description="Guardar PNG", button_style="success", layout=widgets.Layout(width="auto"))
        self.btn_gif = widgets.Button(description="Exportar GIF", button_style="warning", layout=widgets.Layout(width="auto"))
        self.btn_cine = widgets.Button(description="Modo cine", button_style="info", layout=widgets.Layout(width="auto"))
        self.btn_galeria = widgets.Button(description="Galería", button_style="danger", layout=widgets.Layout(width="auto"))

        # Estilos HTML para la feria
        self.header = widgets.HTML(
            "<h1 style='text-align:center; color:#2c3e50; font-family:Helvetica; margin-bottom:0;'>"
            "CREATE YOUR INFINITY 3.3</h1>"
            "<h3 style='text-align:center; color:#3498db; font-family:Helvetica; margin-top:0; margin-bottom:15px;'>"
            "Math Fest · Explorador de Fractales Científicos · motor optimizado</h3>"
        )
        self.titulo = widgets.HTML()
        self.status = widgets.HTML()
        self.hint = widgets.HTML(value="<span style='color:#7f8c8d;font-size:12px'>🖱️ clic = zoom x2 | shift+clic = alejar | alt+clic = centrar</span>")
        self.imagen = widgets.Image(format="png", value=b"")
        self.out = widgets.Output()

        # Observadores
        self.tipo_w.observe(self._on_tipo, names="value")
        self.preset_w.observe(self._on_preset, names="value")
        for w in (self.palette_w, self.invert_w, self.iter_w, self.res_w, *self._todos_param):
            w.observe(self._obs_param, names="value")

        self.btn_zoom_in.on_click(lambda b: self._zoom(0.5))
        self.btn_zoom_out.on_click(lambda b: self._zoom(2.0))
        self.btn_reset.on_click(self._on_reset)
        self.btn_up.on_click(lambda b: self._pan(0, 0.25))
        self.btn_down.on_click(lambda b: self._pan(0, -0.25))
        self.btn_left.on_click(lambda b: self._pan(-0.25, 0))
        self.btn_right.on_click(lambda b: self._pan(0.25, 0))
        self.btn_png.on_click(self._on_png)
        self.btn_gif.on_click(self._on_gif)
        self.btn_cine.on_click(self._on_cine)
        self.btn_galeria.on_click(self._on_galeria)

        try:
            from ipyevents import Event
            self.eventos = Event(source=self.imagen, watched_events=["click"])
            self.eventos.on_msg(self._on_click)
        except Exception:
            pass

        self._actualizar_presets()
        self._actualizar_visibilidad()
        self._render()

    def display(self):
        # Layout con estilo de panel de control
        f1 = widgets.VBox([self.tipo_w, self.preset_w, self.palette_w, self.invert_w, self.auto_w, self.iter_w, self.res_w])
        f2 = widgets.VBox(self._todos_param)
        nav1 = widgets.HBox([self.btn_zoom_in, self.btn_zoom_out, self.btn_reset])
        nav2 = widgets.HBox([self.btn_left, self.btn_up, self.btn_down, self.btn_right])
        acciones = widgets.HBox([self.btn_png, self.btn_gif, self.btn_cine, self.btn_galeria], layout=widgets.Layout(flex_flow="row wrap"))

        controles = widgets.VBox(
            [f1, f2, nav1, nav2, acciones],
            layout=widgets.Layout(width="310px", padding="15px", border="1px solid #bdc3c7", border_radius="10px", background_color="#f8f9fa")
        )
        visor = widgets.VBox([self.titulo, self.imagen, self.hint, self.status, self.out], layout=widgets.Layout(padding="10px"))

        display(self.header)
        display(widgets.HBox([controles, visor], layout=widgets.Layout(flex="wrap", align_items="flex-start")))

    def _obs_param(self, ch):
        if not self._cambios_bloqueados: self._render()

    def _dims(self):
        W, H = self.res_w.value
        if META[self.tipo].get("portrait"): W, H = H, W
        return W, H

    def _zoom(self, factor):
        if not META[self.tipo].get("zoomable", True): return
        self.scale *= factor
        base = META[self.tipo]["view"][2]
        techo = base * (1.0 if META[self.tipo].get("exact_view") else 1.3)
        self.scale = float(np.clip(self.scale, base * 3e-5, techo))
        if self.auto_w.value:
            prof = max(0.0, math.log2(base / self.scale))
            self.iter_w.value = int(min(1000, META[self.tipo]["iter"] + 30 * prof))
        self._render()

    def _pan(self, fx, fy):
        self.center = (self.center[0] + fx * self.scale, self.center[1] + fy * self.scale)
        self._render()

    def _on_reset(self, b=None):
        m = META[self.tipo]
        self.center = tuple(m["view"][:2])
        self.scale = m["view"][2]
        self.iter_w.value = m["iter"]
        self._render()

    def _on_tipo(self, ch):
        self.tipo = ch["new"]
        self._cambios_bloqueados = True
        try:
            if self.auto_w.value:
                m = META[self.tipo]
                self.center = tuple(m["view"][:2])
                self.scale = m["view"][2]
                self.iter_w.value = m["iter"]
                self._cargar_param_defecto()
        finally:
            self._cambios_bloqueados = False
        self._actualizar_presets()
        self._actualizar_visibilidad()
        self._render()

    def _cargar_param_defecto(self):
        m = META[self.tipo]
        c = m.get("c", (-0.4, 0.6))
        self.c_real_w.value, self.c_imag_w.value = c
        self.d_w.value = 3; self.p_w.value = -0.5; self.R_w.value = 1.0; self.h_w.value = 1.0
        a, b, cc, dd = m.get("abc", (-1.4, 1.6, 1.0, 0.7))
        self.a_w.value, self.b_w.value = a, b
        self.abc_c_w.value, self.d_abc_w.value = cc, dd
        self.seq_w.value = "AB"

    def _actualizar_presets(self):
        ops = [("-- elegir preset --", None)] + [(n, i) for i, (n, _) in enumerate(PRESETS.get(self.tipo, []))]
        self.preset_w.options = ops
        self.preset_w.value = None

    def _on_preset(self, ch):
        if ch["new"] is None: return
        nombre, aj = PRESETS[self.tipo][ch["new"]]
        self._cambios_bloqueados = True
        try:
            if "center" in aj or "scale" in aj:
                cx, cy = aj.get("center", META[self.tipo]["view"][:2])
                self.center = (cx, cy)
                self.scale = aj.get("scale", META[self.tipo]["view"][2])
            if "iter" in aj: self.iter_w.value = aj["iter"]
            if "c" in aj: self.c_real_w.value, self.c_imag_w.value = aj["c"]
            if "d" in aj: self.d_w.value = aj["d"]
            if "p" in aj: self.p_w.value = aj["p"]
            if "R_nova" in aj: self.R_w.value = aj["R_nova"]
            if "h_pop" in aj: self.h_w.value = aj["h_pop"]
            if "seq" in aj: self.seq_w.value = aj["seq"]
            if "abc" in aj:
                a, b, cc, dd = aj["abc"]
                self.a_w.value, self.b_w.value = a, b
                self.abc_c_w.value, self.d_abc_w.value = cc, dd
        finally:
            self._cambios_bloqueados = False
        self._render()

    def _actualizar_visibilidad(self):
        activos = META[self.tipo]["params"]
        pares = {"c": (self.c_real_w, self.c_imag_w), "d": (self.d_w,), "p": (self.p_w,), "R": (self.R_w,), "h": (self.h_w,), "seq": (self.seq_w,), "abc": (self.a_w, self.b_w, self.abc_c_w, self.d_abc_w)}
        for w in self._todos_param: w.layout.display = "none"
        for clave in activos:
            for w in pares.get(clave, ()): w.layout.display = ""

    def _on_click(self, event):
        if self._cine: return
        alt, shift = event.get("altKey", False), event.get("shiftKey", False)
        if not META[self.tipo].get("zoomable", True): return
        px, py = event.get("offsetX", None), event.get("offsetY", None)
        if px is None: return
        W, H = self._dims()
        px *= self._factor; py *= self._factor
        x0, x1 = self.xlim; y1, y0 = self.ylim[1], self.ylim[0]
        dx = x0 + (x1 - x0) * px / W
        dy = y1 - (y1 - y0) * py / H
        self.center = (dx, dy)
        if alt: self._render()
        else: self._zoom(0.5 if not shift else 2.0)

    def _on_png(self, b=None):
        nombre = f"infinito_{self.tipo.replace(' ', '_')}_{int(time.time())}.png"
        PILImage.open(io.BytesIO(self.imagen.value)).save(nombre)
        with self.out:
            clear_output(wait=True)
            print(f"✔ PNG guardado: {nombre}")
            _descargar(nombre)

    def _frames_actuales(self):
        return dict(tipo=self.tipo, center=self.center, scale=self.scale, iter=self.iter_w.value, res=self.res_w.value, c=(self.c_real_w.value, self.c_imag_w.value), d=self.d_w.value, p=self.p_w.value, R_nova=self.R_w.value, h_pop=self.h_w.value, seq=self.seq_w.value or "AB", abc=(self.a_w.value, self.b_w.value, self.abc_c_w.value, self.d_abc_w.value), palette_idx=self.palette_w.value, invert=self.invert_w.value)

    @staticmethod
    def _render_frame(cfg, W, H):
        m = META[cfg["tipo"]]
        if m.get("portrait"): W, H = H, W
        cx, cy = cfg["center"]; s = cfg["scale"]
        xlim = (cx - s / 2, cx + s / 2)
        ylim = (cy - s * H / (2 * W), cy + s * H / (2 * W))
        rgb, xl, yl = generar_fractal(cfg["tipo"], W=W, H=H, xlim=xlim, ylim=ylim, max_iter=cfg["iter"], palette_idx=cfg["palette_idx"], invert=cfg["invert"], c=cfg["c"], d=cfg["d"], p=cfg["p"], abc=cfg["abc"], h_pop=cfg["h_pop"], seq=cfg["seq"], R_nova=cfg["R_nova"])
        return rgb, xl, yl

    def _on_gif(self, b=None):
        cfg = self._frames_actuales(); W, H = 480, 336; n = 24
        s0, s1 = cfg["scale"], cfg["scale"] * 0.02
        base = META[cfg["tipo"]]["view"][2]
        factores = np.geomspace(1.0, s1 / s0, n)
        frames = []
        t0 = time.time()

        with self.out:
            clear_output(wait=True)
            prog = widgets.IntProgress(value=0, min=0, max=n, description='Renderizando GIF:')
            display(prog)

        for i, f in enumerate(factores):
            cfg_i = dict(cfg); cfg_i["scale"] = s0 * f
            prof = max(0.0, math.log2(base / cfg_i["scale"]))
            cfg_i["iter"] = int(min(1000, max(60, cfg["iter"] + 30 * prof)))
            rgb, _, _ = self._render_frame(cfg_i, W, H)
            frames.append(PILImage.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)))
            prog.value = i + 1

        nombre = f"infinito_{cfg['tipo'].replace(' ', '_')}_{int(time.time())}.gif"
        frames[0].save(nombre, save_all=True, append_images=frames[1:], duration=120, loop=0)
        with self.out:
            clear_output(wait=True)
            print(f"✔ GIF guardado: {nombre} ({time.time() - t0:.1f} s, {n} frames)")
            display(IPImage(filename=nombre))
            _descargar(nombre)

    def _on_cine(self, b=None):
        guardado = self._frames_actuales()
        self._cine = True; self._cambios_bloqueados = True
        try:
            base = META[self.tipo]["view"][2]
            for i in range(18):
                self.scale /= 1.18
                prof = max(0.0, math.log2(base / self.scale))
                self.iter_w.value = int(min(1000, META[self.tipo]["iter"] + 30 * prof))
                self._render()
            with self.out:
                clear_output(wait=True)
                print("🎬 Modo cine terminado.")
        finally:
            self._cine = False; self._cambios_bloqueados = False
            self.center = guardado["center"]; self.scale = guardado["scale"]
            self.iter_w.value = guardado["iter"]
            self._render()

    def _on_galeria(self, b=None):
        with self.out:
            clear_output(wait=True)
            print("🖼 Generando galería...")
            ruta = galeria(descargar=True)

    def _render(self):
        cfg = self._frames_actuales()
        W, H = self._dims()
        t0 = time.time()
        rgb, xl, yl = self._render_frame(cfg, W, H)
        dt = time.time() - t0
        self.xlim, self.ylim = xl, yl
        self.imagen.value = _rgb_a_bytes(rgb, flip=True)

        disp_w = min(W, 650)
        disp_h = int(H * disp_w / W)
        self._factor = W / disp_w
        self.imagen.layout = widgets.Layout(width=f"{disp_w}px", height=f"{disp_h}px")

        m = META[self.tipo]
        cx, cy = self.center
        self.titulo.value = f"<div style='font-size:18px; margin-bottom:5px;'><b style='color:#2c3e50;'>🌟 {self.tipo}</b> <span style='color:#3498db; font-family:monospace;'>{m['formula']}</span></div>"
        self.status.value = f"<span style='color:#7f8c8d;font-size:12px; font-family:monospace;'>⏱ {dt:.2f} s · {W}x{H} · iter {cfg['iter']} · zoom ×{m['view'][2] / self.scale:.1f} · centro ({cx:.4g}, {cy:.4g})</span>"

# --- Celda 4: Galería Global ---
# --- Celda 4: Galería Global ---

def galeria(W_tile=400, H_tile=280, paleta=0, descargar=True):
    """Lámina con los 19 fractales (vistas por defecto) + barra de progreso.
    Nota 3.3: el clear_output se hace ANTES de plt.show() para no borrar
    la figura ya renderizada (bug de la 3.2)."""
    tipos = list(META); cols, filas = 5, 4
    fig, axes = plt.subplots(filas, cols, figsize=(cols * 3.2, filas * 2.4), facecolor="#ffffff")
    t0 = time.time()

    prog = widgets.IntProgress(value=0, min=0, max=len(tipos), description='Galería:')
    display(prog)

    for i, (ax, tipo) in enumerate(zip(axes.flat, tipos)):
        rgb, _, _ = generar_fractal(tipo, W=W_tile, H=H_tile, palette_idx=paleta)
        ax.imshow(rgb, origin="lower"); ax.set_title(tipo, color="#2c3e50", fontsize=11, fontweight='bold'); ax.axis("off")
        prog.value = i + 1

    for ax in axes.flat[len(tipos):]: ax.axis("off")
    fig.suptitle("CREATE YOUR INFINITY 3.3 · Math Fest · motor optimizado", color="#2c3e50", fontsize=18, fontweight='bold')

    clear_output(wait=True)          # quita la barra sin tocar la figura
    ruta = "galeria_create_your_infinity_3.png"
    fig.savefig(ruta, dpi=150, facecolor="#ffffff", bbox_inches="tight")
    plt.show()
    print(f"🖼 {len(tipos)} fractales en {time.time() - t0:.1f} s · guardada en {ruta}")
    if descargar: _descargar(ruta)
    return ruta

# --- Celda 5: Ejecutar ---
explorer = FractalExplorer()
explorer.display()

# Galería global de los 19 fractales (también hay botón en el panel):
# galeria()
