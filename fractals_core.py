# ============================================================
#  CREATE YOUR INFINITY 3.0  |  Math Fest
#  Núcleo de cálculo — motor NumPy vectorizado
#  Optimizado por orden de complejidad computacional:
#   · kernels de escape recorren TODO el plano a la vez con
#     np.where (sin indexado fancy, que copia memoria) y
#     cortan apenas el último punto escapa (early exit);
#   · los mapas de densidad usan np.bincount (O(N) por paso);
#   · las iteraciones por defecto y el coste estimado viven
#     en la tabla META y se adaptan al nivel de zoom.
# ============================================================

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

# ------------------------------------------------------------
# 1. Paletas de color (0-4 reutilizadas del juego original)
# ------------------------------------------------------------
PALETAS = [
    # 0: Arcoiris
    [(0.0, (0.0, 0.0, 0.05)), (0.2, (0.1, 0.0, 0.3)), (0.4, (0.5, 0.1, 0.6)),
     (0.6, (1.0, 0.3, 0.4)), (0.8, (1.0, 0.7, 0.1)), (1.0, (1.0, 1.0, 0.8))],
    # 1: Neon
    [(0.0, (0.02, 0.0, 0.1)), (0.25, (0.6, 0.0, 0.8)), (0.5, (0.0, 0.9, 0.9)),
     (0.75, (0.8, 0.2, 0.9)), (1.0, (0.9, 0.9, 1.0))],
    # 2: Oceano
    [(0.0, (0.0, 0.0, 0.15)), (0.3, (0.0, 0.2, 0.5)),
     (0.6, (0.1, 0.6, 0.8)), (0.9, (0.7, 0.95, 1.0)), (1.0, (1.0, 1.0, 1.0))],
    # 3: Fuego
    [(0.0, (0.1, 0.0, 0.0)), (0.2, (0.6, 0.1, 0.0)),
     (0.5, (1.0, 0.4, 0.0)), (0.8, (1.0, 0.8, 0.1)), (1.0, (1.0, 1.0, 0.8))],
    # 4: Galaxia
    [(0.0, (0.05, 0.0, 0.1)), (0.25, (0.4, 0.1, 0.6)),
     (0.5, (0.8, 0.3, 0.9)), (0.75, (0.3, 0.6, 1.0)), (1.0, (0.9, 0.9, 1.0))],
    # 5: Aurora (nueva)
    [(0.0, (0.0, 0.02, 0.05)), (0.25, (0.0, 0.35, 0.3)), (0.5, (0.1, 0.7, 0.5)),
     (0.75, (0.55, 0.85, 0.6)), (1.0, (0.95, 1.0, 0.85))],
    # 6: Dulce (nueva)
    [(0.0, (0.05, 0.0, 0.08)), (0.3, (0.55, 0.1, 0.45)), (0.6, (1.0, 0.45, 0.7)),
     (0.85, (1.0, 0.75, 0.85)), (1.0, (1.0, 0.95, 0.97))],
    # 7: Ambar (nueva)
    [(0.0, (0.02, 0.01, 0.0)), (0.35, (0.5, 0.25, 0.02)), (0.7, (1.0, 0.6, 0.1)),
     (1.0, (1.0, 0.92, 0.75))],
]

NOMBRES_PALETAS = ["Arcoiris", "Neon", "Oceano", "Fuego", "Galaxia",
                   "Aurora", "Dulce", "Ambar"]

def get_cmap(i):
    """Colormap de matplotlib a partir de la paleta i."""
    return LinearSegmentedColormap.from_list(f"fractal_pal_{i}", PALETAS[i])


# ------------------------------------------------------------
# 2. Utilidades de vista
# ------------------------------------------------------------
def fit_view(xlim, ylim, W, H):
    """Expande el eje mas corto para que el dominio llene el lienzo
    sin deformar la geometria (relacion de aspecto exacta)."""
    x0, x1 = xlim
    y0, y1 = ylim
    dx, dy = x1 - x0, y1 - y0
    objetivo = H / W
    if dy < dx * objetivo:
        cy = 0.5 * (y0 + y1)
        medio = 0.5 * dx * objetivo
        return (x0, x1), (cy - medio, cy + medio)
    cx = 0.5 * (x0 + x1)
    medio = 0.5 * dy / objetivo
    return (cx - medio, cx + medio), (y0, y1)


# ------------------------------------------------------------
# 3. Kernel de escape (familia z^n + c y variantes)
#    Recorre el plano completo en cada paso; los puntos que ya
#    escaparon se congelan con np.where. Color suavizado:
#    mu = k + 1 - log(log|z|/log R) / log(potencia)
# ------------------------------------------------------------
def _escape_kernel(mapa, z0, C, R2, max_iter, power=2.0):
    Z = z0.copy()
    vivo = np.ones(Z.shape, bool)
    M = np.full(Z.shape, float(max_iter), np.float32)
    logR = 0.5 * np.log(R2)
    lp = np.log(max(float(power), 2.0))
    with np.errstate(all="ignore"):
        for k in range(max_iter):
            Z = np.where(vivo, mapa(Z, C), Z)
            mag2 = Z.real * Z.real + Z.imag * Z.imag
            esc = vivo & (mag2 > R2)
            if esc.any():
                mag = np.sqrt(mag2[esc])
                M[esc] = (k + 1) - np.log(np.log(mag) / logR) / lp
                vivo &= ~esc
                if not vivo.any():
                    break
    return M, vivo


def _phoenix_kernel(z0, cpar, p, max_iter):
    """Phoenix (tipo Julia): z <- z^2 + c + p*z_{n-1}.
    Radio de escape seguro para el parametro p dado."""
    R = float(np.clip((abs(cpar) + 2.0) / max(0.2, 1.0 - 2.0 * abs(p)), 2.0, 60.0))
    R2 = R * R
    Z = z0.copy()
    Zp = np.zeros_like(Z)
    vivo = np.ones(Z.shape, bool)
    M = np.full(Z.shape, float(max_iter), np.float32)
    with np.errstate(all="ignore"):
        for k in range(max_iter):
            Zn = Z * Z + cpar + p * Zp
            Zp = np.where(vivo, Z, Zp)
            Z = np.where(vivo, Zn, Z)
            mag2 = Z.real * Z.real + Z.imag * Z.imag
            esc = vivo & (mag2 > R2)
            if esc.any():
                mag = np.sqrt(mag2[esc])
                M[esc] = (k + 1) - np.log2(np.log2(mag))
                vivo &= ~esc
                if not vivo.any():
                    break
    return M, vivo


def _nova_kernel(C, R, max_iter, p=3, eps=1e-6):
    """Nova: metodo de Newton relajado para z^p - 1 con +c en cada
    paso; z0 = 1. El punto converge cuando deja de moverse (dz < eps);
    la region caotica que nunca converge dibuja la frontera."""
    Z = np.ones_like(C)
    vivo = np.ones(C.shape, bool)
    M = np.full(C.shape, float(max_iter), np.float32)
    with np.errstate(all="ignore"):
        for k in range(max_iter):
            g = (Z**p - 1) / (p * Z**(p - 1))
            Zn = Z - R * g + C
            Zn = np.where(np.isfinite(Zn), Zn, 1e6)
            dz = np.abs(Zn - Z)
            Z = np.where(vivo, Zn, Z)
            conv = vivo & (dz < eps)
            M[conv] = k + 1
            vivo &= ~conv
            if not vivo.any():
                break
    return M, vivo


def _magnet_kernel(C, max_iter, R2=1e4, eps=1e-6):
    """Magnet 1 (percolacion magnetica): z <- ((z^2+c-1)/(2z+c-2))^2,
    z0 = 0, c = pixel. Converge al punto fijo z=1 o escapa a inf."""
    Z = np.zeros_like(C)
    vivo = np.ones(C.shape, bool)
    M = np.full(C.shape, float(max_iter), np.float32)
    logR = 0.5 * np.log(R2)
    with np.errstate(all="ignore"):
        for k in range(max_iter):
            num = Z * Z + C - 1
            den = 2 * Z + C - 2
            Zn = (num / den) ** 2
            Zn = np.where(np.isfinite(Zn), Zn, 1e6)
            Z = np.where(vivo, Zn, Z)
            mag2 = Z.real * Z.real + Z.imag * Z.imag
            esc = vivo & (mag2 > R2)
            conv = vivo & (np.abs(Z - 1) < eps)
            if esc.any():
                mag = np.sqrt(mag2[esc])
                M[esc] = (k + 1) - np.log(np.log(mag) / logR) / np.log(2.0)
            M[conv] = k + 1
            vivo &= ~(esc | conv)
            if not vivo.any():
                break
    return M, vivo


def _newton_kernel(f, df, z0, max_iter, raices, eps=1e-9):
    """Newton/Halley: converge a una raiz de f. Devuelve tambien la
    cuenca de cada raiz para sombrear."""
    Z = z0.copy()
    vivo = np.ones(Z.shape, bool)
    M = np.full(Z.shape, float(max_iter), np.float32)
    basin = np.zeros(Z.shape, np.int8)
    with np.errstate(all="ignore"):
        for k in range(max_iter):
            Zn = Z - f(Z) / df(Z)
            Zn = np.where(np.isfinite(Zn), Zn, 1e6)
            dz = np.abs(Zn - Z)
            Z = np.where(vivo, Zn, Z)
            conv = vivo & (dz < eps)
            if conv.any():
                M[conv] = k + 1
                dist = np.stack([np.abs(Z[conv] - r) for r in raices], axis=0)
                basin[conv] = np.argmin(dist, axis=0)
                vivo &= ~conv
                if not vivo.any():
                    break
    return M, vivo, basin


def _halley_kernel(z0, max_iter, raices, eps=1e-9):
    """Metodo de Halley para f(z)=z^3-1 (convergencia cubica)."""
    Z = z0.copy()
    vivo = np.ones(Z.shape, bool)
    M = np.full(Z.shape, float(max_iter), np.float32)
    basin = np.zeros(Z.shape, np.int8)
    with np.errstate(all="ignore"):
        for k in range(max_iter):
            f = Z**3 - 1
            fp = 3 * Z**2
            fpp = 6 * Z
            den = 2 * fp * fp - f * fpp
            Zn = Z - 2 * f * fp / den
            Zn = np.where(np.isfinite(Zn), Zn, 1e6)
            dz = np.abs(Zn - Z)
            Z = np.where(vivo, Zn, Z)
            conv = vivo & (dz < eps)
            if conv.any():
                M[conv] = k + 1
                dist = np.stack([np.abs(Z[conv] - r) for r in raices], axis=0)
                basin[conv] = np.argmin(dist, axis=0)
                vivo &= ~conv
                if not vivo.any():
                    break
    return M, vivo, basin


def _lyapunov(W, H, xlim, ylim, seq, n_iter, skip=80):
    """Exponente de Lyapunov lambda de z <- r*z*(1-z) con r alternando
    segun la cadena (p.ej. 'AB'). lambda<0 estable (oscuro),
    lambda>0 caos (brillante)."""
    xs = np.linspace(xlim[0], xlim[1], W)
    ys = np.linspace(ylim[0], ylim[1], H)
    rA = np.broadcast_to(xs[None, :], (H, W))
    rB = np.broadcast_to(ys[:, None], (H, W))
    orden = [rA if ch == "A" else rB for ch in (seq or "AB")]
    z = np.full((H, W), 0.5)
    lam = np.zeros((H, W))
    n = max(10, n_iter)
    with np.errstate(all="ignore"):
        for k in range(skip + n):
            r = orden[k % len(orden)]
            if k >= skip:
                lam += np.log(np.abs(r * (1.0 - 2.0 * z)))
            z = r * z * (1.0 - z)
            z = np.nan_to_num(np.clip(z, -1e6, 1e6), nan=0.5)
    return lam / n


# ===== [CELDA: densidad] =====
# ------------------------------------------------------------
# 4. Mapas de densidad: atractores caoticos, Popcorn e IFS
#    n_puntos orbitas x n_iter pasos -> histograma 2D con
#    np.bincount (O(N) por paso), color = log(1+densidad).
# ------------------------------------------------------------
def _extent_auto(mapa, params, n=150_000, pasos=30, margen=0.08):
    """Estima la region ocupada por el atractor: se descartan las
    orbitas que divergen y el resto se re-asienta sobre el atractor
    antes de medir percentiles."""
    rng = np.random.default_rng(7)
    x = rng.uniform(-1, 1, n)
    y = rng.uniform(-1, 1, n)

    def paso(x, y):
        x, y = mapa(x, y, params)
        x = np.nan_to_num(np.clip(x, -1e6, 1e6), nan=0.0)
        y = np.nan_to_num(np.clip(y, -1e6, 1e6), nan=0.0)
        return x, y

    with np.errstate(all="ignore"):
        for _ in range(pasos):
            x, y = paso(x, y)
        vivo = (np.abs(x) < 1e3) & (np.abs(y) < 1e3)
        if vivo.sum() >= 500:                    # solo supervivientes
            x, y = x[vivo], y[vivo]
            for _ in range(20):
                x, y = paso(x, y)
    xa, xb = np.percentile(x, [1, 99])
    ya, yb = np.percentile(y, [1, 99])
    if not (np.isfinite(xa) and np.isfinite(xb) and np.isfinite(ya) and np.isfinite(yb)):
        xa, xb, ya, yb = -2.2, 2.2, -2.2, 2.2
    mx, my = margen * (xb - xa), margen * (yb - ya)
    return (xa - mx, xb + mx), (ya - my, yb + my)


def _densidad(mapa, params, W, H, xlim, ylim, n_puntos, n_iter, seed=7):
    rng = np.random.default_rng(seed)
    x = rng.uniform(-0.5, 0.5, n_puntos)
    y = rng.uniform(-0.5, 0.5, n_puntos)
    dens = np.zeros(H * W, np.int32)
    x0, x1 = xlim
    y0, y1 = ylim
    sx = (W - 1) / (x1 - x0)
    sy = (H - 1) / (y1 - y0)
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
    """Popcorn de Pickover: se itera cada pixel del grid
    x <- x - h*sen(y + tan(3y));  y <- y - h*sen(x + tan(3x))
    y se acumula la densidad de todas las posiciones."""
    xs = np.linspace(xlim[0], xlim[1], W)
    ys = np.linspace(ylim[0], ylim[1], H)
    X, Y = np.meshgrid(xs, ys)
    x, y = X.copy(), Y.copy()
    dens = np.zeros(H * W, np.int32)
    x0, y0v = xlim[0], ylim[0]
    sx = (W - 1) / (xlim[1] - xlim[0])
    sy = (H - 1) / (ylim[1] - ylim[0])
    with np.errstate(all="ignore"):
        for k in range(n_iter):
            xn = x - h * np.sin(y + np.tan(3 * y))
            yn = y - h * np.sin(x + np.tan(3 * x))
            x = np.nan_to_num(xn, nan=0.0, posinf=1e5, neginf=-1e5)
            y = np.nan_to_num(yn, nan=0.0, posinf=1e5, neginf=-1e5)
            if k >= 2:
                ix = ((x - x0) * sx).astype(np.int64)
                iy = ((y - y0v) * sy).astype(np.int64)
                ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
                dens += np.bincount(iy[ok] * W + ix[ok], minlength=H * W)[: H * W]
    return dens.reshape(H, W)


def _fern(W, H, xlim, ylim, n_puntos=350_000, n_iter=26, seed=3):
    """Helecho de Barnsley: IFS de 4 transformaciones afines con
    probabilidades {0.01, 0.85, 0.07, 0.07} (juego del caos)."""
    rng = np.random.default_rng(seed)
    x = rng.uniform(-0.2, 0.2, n_puntos)
    y = rng.uniform(0.0, 0.4, n_puntos)
    dens = np.zeros(H * W, np.int32)
    x0, y0v = xlim[0], ylim[0]
    sx = (W - 1) / (xlim[1] - xlim[0])
    sy = (H - 1) / (ylim[1] - ylim[0])
    for k in range(n_iter):
        u = rng.random(n_puntos)
        i0 = u < 0.01
        i1 = (u >= 0.01) & (u < 0.86)
        i2 = (u >= 0.86) & (u < 0.93)
        xn = np.where(i0, 0.0,
             np.where(i1, 0.85 * x + 0.04 * y,
             np.where(i2, 0.2 * x - 0.26 * y, -0.15 * x + 0.28 * y)))
        yn = np.where(i0, 0.16 * y,
             np.where(i1, -0.04 * x + 0.85 * y + 1.6,
             np.where(i2, 0.23 * x + 0.22 * y + 1.6, 0.26 * x + 0.24 * y + 0.44)))
        x, y = xn, yn
        if k >= 2:
            ix = ((x - x0) * sx).astype(np.int64)
            iy = ((y - y0v) * sy).astype(np.int64)
            ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
            dens += np.bincount(iy[ok] * W + ix[ok], minlength=H * W)[: H * W]
    return dens.reshape(H, W)


def _sierpinski(W, H, xlim, ylim, n_puntos=500_000, n_iter=30, seed=5):
    """Triangulo de Sierpinski: juego del caos con 3 vertices."""
    rng = np.random.default_rng(seed)
    vx = np.array([0.0, 1.0, 0.5])
    vy = np.array([0.0, 0.0, np.sqrt(3) / 2])
    x = rng.uniform(0, 1, n_puntos)
    y = rng.uniform(0, 0.87, n_puntos)
    dens = np.zeros(H * W, np.int32)
    x0, y0v = xlim[0], ylim[0]
    sx = (W - 1) / (xlim[1] - xlim[0])
    sy = (H - 1) / (ylim[1] - ylim[0])
    for k in range(n_iter):
        j = rng.integers(0, 3, n_puntos)
        x = (x + vx[j]) / 2
        y = (y + vy[j]) / 2
        if k >= 2:
            ix = ((x - x0) * sx).astype(np.int64)
            iy = ((y - y0v) * sy).astype(np.int64)
            ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
            dens += np.bincount(iy[ok] * W + ix[ok], minlength=H * W)[: H * W]
    return dens.reshape(H, W)


# ===== [CELDA: meta] =====
# ------------------------------------------------------------
# 5. Tabla META: vista, iteraciones, coste y parametros de
#    cada fractal (grupo 0/1/2 = complejidad baja/media/alta)
# ------------------------------------------------------------
RAICES_CUBICAS = np.exp(2j * np.pi * np.arange(3) / 3)

META = {
    # --- Grupo 0: escape rapido O(W*H*k) con early exit ---
    "Mandelbrot":   dict(grupo=0, view=(-0.6, 0.0, 3.2), iter=150, kernel="escape",
                         formula="z <- z^2 + c,  z0 = 0", costo="Bajo", params=set()),
    "Julia":        dict(grupo=0, view=(0.0, 0.0, 3.4), iter=150, kernel="escape",
                         formula="z <- z^2 + c,  c = parametro", costo="Bajo",
                         params={"c"}, c=(-0.4, 0.6)),
    "Burning Ship": dict(grupo=0, view=(-0.5, 0.0, 4.0), iter=120, kernel="escape",
                         formula="z <- (|Re z| + i|Im z|)^2 + c", costo="Bajo", params=set()),
    "Tricorn":      dict(grupo=0, view=(-0.4, 0.0, 3.6), iter=120, kernel="escape",
                         formula="z <- conj(z)^2 + c", costo="Bajo", params=set()),
    "Multibrot":    dict(grupo=0, view=(0.0, 0.0, 2.8), iter=120, kernel="escape",
                         formula="z <- z^d + c", costo="Bajo", params={"d"}),
    "Celtic":       dict(grupo=0, view=(-0.5, 0.0, 3.4), iter=120, kernel="escape",
                         formula="z <- |Re(z^2)| + i Im(z^2) + c", costo="Bajo", params=set()),
    "Buffalo":      dict(grupo=0, view=(-0.5, 0.0, 3.4), iter=120, kernel="escape",
                         formula="z <- |Re(z^2)| + i |Im(z^2)| + c", costo="Bajo", params=set()),
    # --- Grupo 1: racionales y metodos de raices ---
    "Phoenix":      dict(grupo=1, view=(0.0, 0.0, 2.8), iter=150, kernel="phoenix",
                         formula="z <- z^2 + c + p*z_(n-1)", costo="Medio",
                         params={"c", "p"}, c=(0.56667, 0.0)),
    "Nova":         dict(grupo=1, view=(0.0, 0.0, 1.6), iter=200, kernel="nova",
                         formula="z <- z - R(z^3-1)/(3z^2) + c,  z0 = 1", costo="Medio", params={"R"}),
    "Magnet 1":     dict(grupo=1, view=(0.0, 0.0, 4.0), iter=200, kernel="magnet",
                         formula="z <- ((z^2+c-1)/(2z+c-2))^2", costo="Medio", params=set()),
    "Newton":       dict(grupo=1, view=(0.0, 0.0, 4.4), iter=80, kernel="newton",
                         formula="Newton para z^3 - 1 = 0", costo="Medio", params=set()),
    "Halley":       dict(grupo=1, view=(0.0, 0.0, 4.4), iter=50, kernel="halley",
                         formula="Halley para z^3 - 1 = 0", costo="Medio", params=set()),
    # --- Grupo 2: densidad / caos, sin early exit ---
    "Lyapunov":     dict(grupo=2, view=(3.0, 3.0, 2.0), iter=220, kernel="lyapunov",
                         formula="lambda de z <- r z(1-z), r segun cadena", costo="Alto",
                         params={"seq"}, exact_view=True),
    "Clifford":     dict(grupo=2, view=(0.0, 0.0, 4.4), iter=140, kernel="attractor",
                         formula="x' = sen(a y)+c cos(a x);  y' = sen(b x)+d cos(b y)",
                         costo="Alto", params={"abc"}, mapa=_map_clifford,
                         abc=(-1.4, 1.6, 1.0, 0.7), zoomable=False),
    "De Jong":      dict(grupo=2, view=(0.0, 0.0, 4.4), iter=140, kernel="attractor",
                         formula="x' = sen(a y)-cos(b x);  y' = sen(c x)-cos(d y)",
                         costo="Alto", params={"abc"}, mapa=_map_dejong,
                         abc=(1.4, -2.3, 2.4, -2.1), zoomable=False),
    "Tinkerbell":   dict(grupo=2, view=(0.0, 0.0, 3.6), iter=140, kernel="attractor",
                         formula="x' = x^2-y^2+ax+by;  y' = 2xy+cx+dy",
                         costo="Alto", params={"abc"}, mapa=_map_tinkerbell,
                         abc=(0.9, -0.6, 2.0, 0.5), zoomable=False),
    "Popcorn":      dict(grupo=2, view=(0.0, 0.0, 6.0), iter=36, kernel="popcorn",
                         formula="x <- x - h sen(y+tan 3y);  y <- y - h sen(x+tan 3x)",
                         costo="Alto", params={"h"}),
    "Helecho de Barnsley": dict(grupo=2, view=(0.25, 5.0, 7.0), iter=26, kernel="fern",
                         formula="IFS de Barnsley (juego del caos)", costo="Alto",
                         params=set(), portrait=True, zoomable=False),
    "Triangulo Sierpinski": dict(grupo=2, view=(0.5, 0.433, 1.26), iter=30, kernel="sierpinski",
                         formula="Juego del caos, 3 vertices", costo="Alto",
                         params=set(), zoomable=False),
}

GRUPOS = {0: "Nivel 1 - escape rapido", 1: "Nivel 2 - raices y racionales",
          2: "Nivel 3 - caos y densidad"}


# ------------------------------------------------------------
# 6. Dispatcher: genera la imagen RGB de cualquier fractal
# ------------------------------------------------------------
def _rgb_de(norm, palette_idx, invert=False, oscuro=None):
    if invert:
        norm = 1.0 - norm
    rgb = get_cmap(palette_idx)(np.clip(norm, 0.0, 1.0))[..., :3].astype(np.float32)
    if oscuro is not None:
        rgb[oscuro] = (0.02, 0.02, 0.06)
    return rgb


def _norm_escape(M, vivo, max_iter):
    """Normalizacion adaptativa: escala por el percentil 99 de los
    puntos que SI escaparon (cada vista aprovecha toda la paleta)."""
    esc = M[~vivo]
    ref = np.percentile(esc, 99) if esc.size else float(max_iter)
    return M / max(float(ref), 1.0)


def _norm_converge(M, max_iter, p=98):
    """Normalizacion adaptativa para metodos de raices: 1 - k/ref
    (convergencia rapida = brillante, frontera lenta = oscura)."""
    fin = M[M < max_iter - 0.5]
    ref = np.percentile(fin, p) if fin.size else float(max_iter)
    return 1.0 - M / max(float(ref), 2.0)


def generar_fractal(tipo, W=800, H=560, xlim=None, ylim=None, max_iter=None,
                    palette_idx=0, invert=False, c=None, d=None, p=None,
                    abc=None, h_pop=None, seq="AB", R_nova=1.0):
    """Devuelve (rgb, xlim, ylim) del fractal `tipo`.
    Los parametros sin especificar toman el valor por defecto de META.
    El eje se ajusta siempre a la relacion de aspecto del lienzo."""
    m = META[tipo]
    if max_iter is None:
        max_iter = m["iter"]
    if c is None:
        c = m.get("c", (-0.4, 0.6))
    if d is None:
        d = 3
    if p is None:
        p = -0.5
    if abc is None:
        abc = m.get("abc", (-1.4, 1.6, 1.0, 0.7))
    if h_pop is None:
        h_pop = 1.0
    if m.get("portrait"):
        W, H = H, W

    if m["kernel"] == "attractor":                       # auto-ajuste
        xlim, ylim = _extent_auto(m["mapa"], abc)
        xlim, ylim = fit_view(xlim, ylim, W, H)          # aspecto correcto
    else:
        cx, cy, s = m["view"]
        if xlim is None:
            xlim = (cx - s / 2, cx + s / 2)
        if ylim is None:
            ylim = (cy - s * H / (2 * W), cy + s * H / (2 * W))
        if not m.get("exact_view"):
            xlim, ylim = fit_view(xlim, ylim, W, H)

    xs = np.linspace(xlim[0], xlim[1], W)
    ys = np.linspace(ylim[0], ylim[1], H)
    plano = xs[None, :] + 1j * ys[:, None]
    kernel = m["kernel"]

    if kernel == "escape":
        cpar = complex(*c) if "c" in m["params"] else plano
        z0 = plano if tipo == "Julia" else np.zeros_like(plano)
        pot = float(d) if tipo == "Multibrot" else 2.0
        if tipo == "Burning Ship":
            mapa = lambda Z, C: (np.abs(Z.real) + 1j * np.abs(Z.imag)) ** 2 + C
        elif tipo == "Tricorn":
            mapa = lambda Z, C: np.conj(Z) ** 2 + C
        elif tipo == "Celtic":
            mapa = lambda Z, C: np.abs((Z * Z).real) + 1j * (Z * Z).imag + C
        elif tipo == "Buffalo":
            mapa = lambda Z, C: np.abs((Z * Z).real) + 1j * np.abs((Z * Z).imag) + C
        elif tipo == "Multibrot":
            dd = int(d)
            mapa = lambda Z, C: Z ** dd + C
        else:                                            # Julia y Mandelbrot
            mapa = lambda Z, C: Z * Z + C
        M, vivo = _escape_kernel(mapa, z0, cpar, 4.0, max_iter, pot)
        return _rgb_de(_norm_escape(M, vivo, max_iter), palette_idx, invert,
                       oscuro=vivo), xlim, ylim

    if kernel == "phoenix":
        M, vivo = _phoenix_kernel(plano, complex(*c), float(p), max_iter)
        return _rgb_de(_norm_escape(M, vivo, max_iter), palette_idx, invert,
                       oscuro=vivo), xlim, ylim

    if kernel == "nova":
        M, vivo = _nova_kernel(plano, float(R_nova), max_iter)
        return _rgb_de(_norm_converge(M, max_iter), palette_idx, invert), xlim, ylim

    if kernel == "magnet":
        M, vivo = _magnet_kernel(plano, max_iter)
        return _rgb_de(_norm_converge(M, max_iter), palette_idx, invert), xlim, ylim

    if kernel == "newton":
        M, vivo, basin = _newton_kernel(lambda z: z**3 - 1, lambda z: 3 * z**2,
                                        plano, max_iter, RAICES_CUBICAS)
        rgb = _rgb_de(_norm_converge(M, max_iter), palette_idx, invert)
        rgb[vivo == False] *= np.array([1.0, 0.8, 0.62])[np.maximum(basin[vivo == False], 0)][:, None]
        return rgb, xlim, ylim

    if kernel == "halley":
        M, vivo, basin = _halley_kernel(plano, max_iter, RAICES_CUBICAS)
        rgb = _rgb_de(_norm_converge(M, max_iter), palette_idx, invert)
        rgb[vivo == False] *= np.array([1.0, 0.8, 0.62])[np.maximum(basin[vivo == False], 0)][:, None]
        return rgb, xlim, ylim

    if kernel == "lyapunov":
        lam = _lyapunov(W, H, xlim, ylim, seq, max_iter)
        p1, p99 = np.percentile(lam, [1, 99])
        norm = (lam - p1) / max(p99 - p1, 1e-9)
        return _rgb_de(norm, palette_idx, invert), xlim, ylim

    if kernel == "attractor":
        dens = _densidad(m["mapa"], abc, W, H, xlim, ylim,
                         n_puntos=180_000, n_iter=int(max_iter))
        v = np.log1p(dens)
        ref = np.percentile(v, 99.7)
        return _rgb_de(v / max(ref, 1e-9), palette_idx, invert), xlim, ylim

    if kernel == "popcorn":
        dens = _popcorn(W, H, xlim, ylim, float(h_pop), n_iter=int(max_iter))
        v = np.log1p(dens)
        ref = np.percentile(v, 99.7)
        return _rgb_de(v / max(ref, 1e-9), palette_idx, invert), xlim, ylim

    if kernel == "fern":
        dens = _fern(W, H, xlim, ylim, n_iter=int(max_iter))
        v = np.log1p(dens)
        ref = np.percentile(v, 99.5)
        return _rgb_de(v / max(ref, 1e-9), palette_idx, invert), xlim, ylim

    if kernel == "sierpinski":
        dens = _sierpinski(W, H, xlim, ylim, n_iter=int(max_iter))
        v = np.log1p(dens)
        ref = np.percentile(v, 99.5)
        return _rgb_de(v / max(ref, 1e-9), palette_idx, invert), xlim, ylim

    raise ValueError(f"Tipo de fractal no reconocido: {tipo}")


# ------------------------------------------------------------
# 6bis. Presets famosos: (nombre, dict de ajustes)
#   center/scale -> vista;  el resto -> parametros del fractal
# ------------------------------------------------------------
PRESETS = {
    "Mandelbrot": [
        ("Vista completa", dict(center=(-0.6, 0.0), scale=3.2, iter=150)),
        ("Valle de los caballitos de mar", dict(center=(-0.7453, 0.1127), scale=0.05, iter=350)),
        ("Valle de los elefantes", dict(center=(0.275, 0.008), scale=0.08, iter=250)),
        ("Espiral triple (Misiurewicz)", dict(center=(-0.77568377, 0.13646737), scale=0.01, iter=400)),
        ("Espiral profunda", dict(center=(-0.743643887037151, 0.13182590420533), scale=0.008, iter=600)),
    ],
    "Julia": [
        ("Clasico  c = -0.4+0.6i", dict(c=(-0.4, 0.6), iter=150)),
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
    "Tricorn": [
        ("Vista completa", dict(center=(-0.4, 0.0), scale=3.6, iter=120)),
        ("Centro detallado", dict(center=(0.0, 0.0), scale=1.0, iter=220)),
    ],
    "Multibrot": [
        ("Vista d=3", dict(d=3, iter=120)),
        ("Vista d=5", dict(d=5, iter=160)),
        ("Vista d=8", dict(d=8, iter=220)),
    ],
    "Celtic": [
        ("Vista completa", dict(center=(-0.5, 0.0), scale=3.4, iter=120)),
    ],
    "Buffalo": [
        ("Vista completa", dict(center=(-0.5, 0.0), scale=3.4, iter=120)),
    ],
    "Phoenix": [
        ("Fenix clasico  c=0.5667, p=-0.5", dict(c=(0.56667, 0.0), p=-0.5, iter=150)),
        ("Alas  c=0.4, p=-0.6", dict(c=(0.4, 0.0), p=-0.6, iter=220)),
    ],
    "Nova": [
        ("Vista completa R=1.0", dict(R_nova=1.0, iter=220)),
        ("Relajado R=1.5", dict(center=(0.0, 0.0), scale=1.2, R_nova=1.5, iter=280)),
    ],
    "Magnet 1": [
        ("Vista completa", dict(iter=200)),
        ("Nucleo", dict(center=(0.0, 0.0), scale=1.2, iter=300)),
    ],
    "Newton": [
        ("Vista completa", dict(iter=80)),
        ("Fronteras", dict(center=(0.0, 0.6), scale=2.0, iter=120)),
    ],
    "Halley": [
        ("Vista completa", dict(iter=50)),
    ],
    "Lyapunov": [
        ("Zera (cadena AB)", dict(seq="AB", iter=220)),
        ("Cadena AAB", dict(seq="AAB", iter=220)),
        ("Cadena ABBB", dict(seq="ABBB", iter=220)),
    ],
    "Clifford": [
        ("Clasico", dict(abc=(-1.4, 1.6, 1.0, 0.7))),
        ("Fantasma", dict(abc=(-2.24, 0.43, -0.65, -2.43))),
        ("Mariposa", dict(abc=(1.6, -1.2, 0.1, -1.2))),
    ],
    "De Jong": [
        ("Clasico", dict(abc=(1.4, -2.3, 2.4, -2.1))),
        ("Nebulosa", dict(abc=(-2.24, 0.43, -0.65, -2.43))),
    ],
    "Tinkerbell": [
        ("Clasico", dict(abc=(0.9, -0.6, 2.0, 0.5))),
    ],
    "Popcorn": [
        ("Clasico h=1.0", dict(h_pop=1.0, iter=36)),
        ("Fino h=0.5", dict(h_pop=0.5, iter=48)),
    ],
    "Helecho de Barnsley": [
        ("Helecho completo", dict(iter=26)),
    ],
    "Triangulo Sierpinski": [
        ("Vista completa", dict(iter=30)),
    ],
}
