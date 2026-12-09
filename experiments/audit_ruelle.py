"""V6: verificacion independiente de la expansion de Ruelle D(J_c)=1+|c|^2/(4 ln 2)+o(|c|^2).

Metodo independiente del box-counting: para c hiperbolico, la dimension de
Hausdorff con respecto a la medida balanceada es D = h_mu / lambda_mu con
h_mu = ln 2 (entropia de la medida de equilibrio para z^2+c) y
lambda_mu = int log|f'| dmu. Se aproxima lambda_mu por iteracion inversa
aleatoria (cadena estacionaria = medida balanceada): muestreo 2^21 cadenas
desde beta, 100 pasos transitorios, luego se promedia log|2 z| durante 60 pasos.
Control c=0: D=1 exacto. Si D_est ~ 1+|c|^2/(4 ln 2), la constante del
manuscrito queda verificada por una via independiente.
"""
import json, math
import numpy as np

N_CHAINS = 2**21
TRANSIENTS = 100
AVG_STEPS = 60
rng = np.random.default_rng(2026)
OUT = str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/tmp/ruelle_check.json"

def beta_fijo(c):
    return (1 + np.sqrt(1 - 4 * c)) / 2

res = {}
for c in [0.0 + 0j, 0.1 + 0j, -0.1 + 0j, 0.2 + 0j, -0.2 + 0j]:
    z = np.full(N_CHAINS, beta_fijo(c), dtype=np.complex128)
    with np.errstate(all="ignore"):
        for _ in range(TRANSIENTS):
            w = np.sqrt(z - c)
            sgn = rng.choice(np.array([1, -1], dtype=np.complex128), N_CHAINS)
            z = sgn * w
        acum = 0.0
        for _ in range(AVG_STEPS):
            acum += np.log(np.abs(2 * z)).sum()
            w = np.sqrt(z - c)
            sgn = rng.choice(np.array([1, -1], dtype=np.complex128), N_CHAINS)
            z = sgn * w
    lam = acum / (N_CHAINS * AVG_STEPS)
    D = math.log(2) / lam
    ruelle = 1 + abs(c) ** 2 / (4 * math.log(2))
    res[str(c)] = dict(D_est=D, lambda_mu=lam, D_ruelle=ruelle, delta=D - ruelle)
    print(f"c={c:+.1f}: lambda_mu={lam:.6f}  D_est={D:.5f}  Ruelle={ruelle:.5f}  delta={D-ruelle:+.5f}", flush=True)

json.dump(res, open(OUT, "w"), indent=1)
print("\nGuardado:", OUT)
print("Interpretacion: |delta| < ~0.005 confirma la constante 1/(4 ln 2) por via independiente.")
