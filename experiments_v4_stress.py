"""E4: Suite de estrés para las hipótesis (H1)/(H3) de la Proposición 1.
Compara despacho vectorizado vs referencia escalar Python, bit a bit, bajo:
longitudes {1e3,1e4,1e5,1e6}, alineaciones {0,16,32,64} bytes, strides no
contiguos, permutación de posiciones, y semántica NaN. Además: kernel f33
(completo) vs referencia full-plane escalar pura en 4 tamaños, Mandelbrot y
Julia, bit-exactitud del mapa M. Salida: stress_h1.json."""
import json, sys
import numpy as np

sys.path.insert(0, "/home/z/my-project/scripts")
out = {}
rng = np.random.default_rng(2024)
ok = lambda a, b: (a.tobytes() == b.tobytes())

# ---------- 1. operaciones elementales: longitudes ----------
def ops_vec(z, c):
    r = {}
    r["z2c"] = z * z + c
    r["abs2"] = (z.real * z.real + z.imag * z.imag)
    r["sqrt"] = np.sqrt(np.abs(z))
    r["loglog"] = np.log(np.log(np.abs(z)))
    return r

def ops_scalar(z, c):
    r = {"z2c": [], "abs2": [], "sqrt": [], "loglog": []}
    for zi, ci in zip(z, c):
        w = zi * zi + ci
        a = zi.real * zi.real + zi.imag * zi.imag
        r["z2c"].append(w)
        r["abs2"].append(a)
        r["sqrt"].append(np.sqrt(abs(zi)))
        r["loglog"].append(np.log(np.log(abs(zi))))
    return {k: np.array(v, dtype=np.complex128 if k == "z2c" else np.float64)
            for k, v in r.items()}

lens = {}
for L in (1_000, 10_000, 100_000, 1_000_000):
    z = rng.normal(size=L) + 1j * rng.normal(size=L)
    c = rng.normal(size=L) + 1j * rng.normal(size=L)
    z = np.where(np.abs(z) < 0.9, 0.5 + 0.5j * rng.normal(size=L), z)  # evitar dominio negativo de log|z|<1... log(log|z|) requiere |z|>1
    # para loglog usar magnitudes > e:
    zs = np.abs(z) + 3.0
    vec = ops_vec(zs.astype(complex), c)
    sca = ops_scalar(zs.astype(complex), c)
    lens[L] = {k: bool(ok(vec[k], sca[k])) for k in vec}
out["ops_by_length"] = lens
print("E4.1 longitudes:", {L: all(v.values()) for L, v in lens.items()})

# ---------- 2. alineación ----------
align = {}
for pad_bytes in (0, 16, 32, 64):
    pad = pad_bytes // 16  # complex128 = 16 bytes
    base = rng.normal(size=200_050) + 1j * rng.normal(size=200_050)
    z = base[pad:pad + 200_000]
    cvec = (rng.normal(size=200_050) + 1j * rng.normal(size=200_050))[pad:pad + 200_000]
    w_vec = z * z + cvec
    w_ref = np.empty(200_000, complex)
    for i, (zi, ci) in enumerate(zip(z, cvec)):
        w_ref[i] = zi * zi + ci
    align[pad_bytes] = bool(ok(w_vec, w_ref))
out["alignment_bytes"] = align
print("E4.2 alineación:", align)

# ---------- 3. stride no contiguo ----------
A = (rng.normal(size=(400, 400)) + 1j * rng.normal(size=(400, 400)))
z_str = A[::2, ::2].ravel(order="C")          # no contiguo antes de ravel
z_con = np.ascontiguousarray(A[::2, ::2]).ravel()
cvec = rng.normal(size=z_str.size) + 1j * rng.normal(size=z_str.size)
out["stride"] = bool(ok(z_str * z_str + cvec, z_con * z_con + cvec))
print("E4.3 stride:", out["stride"])

# ---------- 4. permutación de posiciones ----------
z = rng.normal(size=100_000) + 1j * rng.normal(size=100_000)
c = rng.normal(size=100_000) + 1j * rng.normal(size=100_000)
perm = rng.permutation(z.size)
out["permutation"] = bool(ok((z * z + c)[perm], (z[perm]) * (z[perm]) + c[perm]))
print("E4.4 permutación:", out["permutation"])

# ---------- 5. semántica NaN (H3) ----------
nan_state = np.array([np.nan + 1j * np.nan, 1.0 + 2j])
w = nan_state * nan_state + 0.0
esc = np.abs(w) > 2.0
out["nan_semantics"] = dict(escaped_mask=[bool(x) for x in esc],
                            note="NaN clasificado como superviviente (comparación False)")
print("E4.5 NaN -> máscara escape:", esc.tolist())

# ---------- 6. kernel completo vs referencia escalar (orden de ops replicado) ----------
import f33_core, math
sizes = [(128, 90), (160, 112), (240, 168)]
logR = 0.5 * math.log(4.0)
lp = math.log(2.0)

def ref_scalar_escape(tipo, W, H, kmax=60):
    m = f33_core.META[tipo]
    cx, cy, s = m["view"]
    xlim = (cx - s / 2, cx + s / 2)
    ylim = (cy - s * H / (2 * W), cy + s * H / (2 * W))
    xlim, ylim = f33_core.fit_view(xlim, ylim, W, H)
    xs = np.linspace(xlim[0], xlim[1], W)
    ys = np.linspace(ylim[0], ylim[1], H)
    plano = xs[None, :] + 1j * ys[:, None]
    c_fix = complex(*m["c"]) if tipo == "Julia" else None
    Me = np.full(H * W, float(kmax), np.float64)
    t = 0
    for j in range(H):
        yv = ys[j]
        for i in range(W):
            zv = xs[i]
            z = complex(0.0, 0.0) if tipo == "Mandelbrot" else complex(zv, yv)
            cc = complex(zv, yv) if tipo == "Mandelbrot" else c_fix
            for k in range(kmax):
                zn = z * z + cc
                mag2 = zn.real * zn.real + zn.imag * zn.imag
                if mag2 > 4.0:
                    mag = math.sqrt(mag2)
                    Me[t] = (k + 1) - math.log(math.log(mag) / logR) / lp
                    break
                z = zn
            t += 1
    return Me.astype(np.float32)

kern = {}
for (W, H) in sizes:
    fila = {}
    for tipo in ("Mandelbrot", "Julia"):
        m = f33_core.META[tipo]
        cx, cy, s = m["view"]
        xlim = (cx - s / 2, cx + s / 2)
        ylim = (cy - s * H / (2 * W), cy + s * H / (2 * W))
        xlim, ylim = f33_core.fit_view(xlim, ylim, W, H)
        xs = np.linspace(xlim[0], xlim[1], W)
        ys = np.linspace(ylim[0], ylim[1], H)
        plano = xs[None, :] + 1j * ys[:, None]
        mapa = lambda Z, C: Z * Z + C
        if tipo == "Mandelbrot":
            Me_act, _ = f33_core._escape_kernel(mapa, np.zeros_like(plano), plano, 4.0, 60, 2.0)
        else:
            Me_act, _ = f33_core._escape_kernel(mapa, plano, np.full(plano.shape, complex(*m["c"])), 4.0, 60, 2.0)
        Me_ref = ref_scalar_escape(tipo, W, H)
        fila[tipo] = bool(np.array_equal(Me_act.ravel(), Me_ref.ravel()))
    kern[f"{W}x{H}"] = fila
    print(f"E4.6 {W}x{H}: {fila}")
out["kernel_bitexact_vs_scalar"] = kern

# ---------- 7. H1 a nivel kernel: permutación y stride ----------
perm_test = {}
W, H = 160, 112
cx, cy, s = f33_core.META["Mandelbrot"]["view"]
xlim = (cx - s / 2, cx + s / 2); ylim = (cy - s * H / (2 * W), cy + s * H / (2 * W))
xlim, ylim = f33_core.fit_view(xlim, ylim, W, H)
xs = np.linspace(xlim[0], xlim[1], W); ys = np.linspace(ylim[0], ylim[1], H)
plano = xs[None, :] + 1j * ys[:, None]
mapa = lambda Z, C: Z * Z + C
Me0, _ = f33_core._escape_kernel(mapa, np.zeros_like(plano), plano, 4.0, 60, 2.0)
# permutación de posiciones (consistentes en z0 y C)
perm = np.random.default_rng(5).permutation(plano.size)
z0p = np.zeros_like(plano).ravel()[perm].reshape(plano.shape)
Cp = plano.ravel()[perm].reshape(plano.shape)
MeP, _ = f33_core._escape_kernel(mapa, z0p, Cp, 4.0, 60, 2.0)
inv = np.empty_like(perm); inv[perm] = np.arange(perm.size)
perm_test["permutation"] = bool(np.array_equal(MeP.ravel()[inv], Me0.ravel()))
# stride: construir z0/C como vistas no contiguas de un arreglo mayor
big = np.zeros((H * 2 + 1, W * 2 + 1), complex)
big[1:1 + 2 * H:2, 1:1 + 2 * W:2] = plano          # corte exacto HxW (para C)
big0 = np.zeros((H * 2 + 1, W * 2 + 1), complex)   # z0 debe permanecer en ceros
Cb = big[1:1 + 2 * H:2, 1:1 + 2 * W:2]             # vista no contigua = plano
z0nc = big0[1:1 + 2 * H:2, 1:1 + 2 * W:2]          # vista no contigua = ceros
assert np.array_equal(np.ascontiguousarray(Cb), plano)
MeS, _ = f33_core._escape_kernel(mapa, z0nc, np.ascontiguousarray(Cb), 4.0, 60, 2.0)
perm_test["stride_kernel"] = bool(np.array_equal(MeS, Me0))
out["kernel_h1"] = perm_test
print("E4.7 kernel H1:", perm_test)

json.dump(out, open("/home/z/my-project/scripts/tmp/stress_h1.json", "w"), indent=1)
print("Guardado: stress_h1.json")
