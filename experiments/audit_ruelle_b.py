"""V6b: validacion del estimador lambda_mu en parametros de dimension conocida/
grande (c=-0.5, -0.75 San Marco, -1 basilica, i) + diagnostico de |z| para c=0.1.
Si D_est(basilica) ~ 1.227 (el valor del manuscrito y de la literatura), el
pipeline es valido y el resultado D~1.0000 en |c|<=0.2 es un hallazgo real:
la senal de Ruelle |c|^2/(4 ln 2) no es observable ni por box-counting ni por
la via de la medida de equilibrio."""
import json, math
import numpy as np

N_CHAINS = 2**21
TRANSIENTS = 100
AVG_STEPS = 60
rng = np.random.default_rng(2026)
OUT = str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/tmp/ruelle_check_b.json"

def beta_fijo(c):
    return (1 + np.sqrt(1 - 4 * c)) / 2

def run(c, chains=N_CHAINS):
    r = np.random.default_rng(2026)
    z = np.full(chains, beta_fijo(c), dtype=np.complex128)
    uno = np.array([1, -1], dtype=np.complex128)
    with np.errstate(all="ignore"):
        for _ in range(TRANSIENTS):
            s = r.choice(uno, chains)
            z = s * np.sqrt(z - c)
        acum = 0.0; acum_logz = 0.0
        for _ in range(AVG_STEPS):
            acum += np.log(np.abs(2 * z)).sum()
            acum_logz += np.log(np.abs(z)).sum()
            s = r.choice(uno, chains)
            z = s * np.sqrt(z - c)
    lam = acum / (chains * AVG_STEPS)
    return lam, acum_logz / (chains * AVG_STEPS)

res = {}
for c in [-0.5 + 0j, -0.75 + 0j, -1.0 + 0j, 1j, 0.1 + 0j]:
    lam, mlz = run(c)
    D = math.log(2) / lam
    res[str(c)] = dict(lambda_mu=lam, D_est=D, mean_log_abs_z=mlz)
    print(f"c={c}: lambda={lam:.6f}  D_est={D:.5f}  E[log|z|]={mlz:+.6f}", flush=True)

# diagnostico c=0.1: quantiles de |z|
lam, _ = run(0.1 + 0j)
z = np.full(N_CHAINS, beta_fijo(0.1), dtype=np.complex128)
uno = np.array([1, -1], dtype=np.complex128)
with np.errstate(all="ignore"):
    for _ in range(TRANSIENTS):
        s = rng.choice(uno, N_CHAINS); z = s * np.sqrt(z - 0.1)
    qs = np.percentile(np.abs(z), [1, 25, 50, 75, 99])
res["c=0.1 quantiles |z|"] = [float(q) for q in qs]
print("c=0.1 quantiles de |z| [1,25,50,75,99]%:", np.round(qs, 4))

json.dump(res, open(OUT, "w"), indent=1)
print("Guardado:", OUT)
