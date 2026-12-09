"""V1b: direccion y p-valores exactos por familia (Wilcoxon emparejado en
log-tiempos y Mann-Whitney), para caracterizar los 3 'nulos' del manuscrito."""
import csv, math
import numpy as np
from collections import defaultdict

data = defaultdict(lambda: defaultdict(list))
with open(str(__import__("pathlib").Path(__file__).resolve().parent.parent) + "/tmp/bench_50runs.csv") as f:
    for row in csv.DictReader(f):
        data[row["fractal"]][row["kernel"]].append(float(row["seconds"]))

def wilcoxon(x, y):
    d = np.log(np.asarray(x)) - np.log(np.asarray(y))
    d0 = d[d != 0]; n = len(d0)
    order = np.argsort(np.abs(d0), kind="mergesort")
    s = np.abs(d0)[order]; mid = np.empty(n); i = 0
    while i < n:
        j = i
        while j + 1 < n and abs(s[j+1]-s[i]) < 1e-15: j += 1
        mid[i:j+1] = (i+j)/2 + 1; i = j+1
    r = np.empty(n); r[order] = mid
    W = min(r[d0 > 0].sum(), r[d0 < 0].sum())
    mu = n*(n+1)/4
    _, c = np.unique(np.abs(d0).round(12), return_counts=True); t = c[c > 1]
    var = n*(n+1)*(2*n+1)/24 - (t**3-t).sum()/48
    z = (W-mu)/math.sqrt(var)
    return 2*0.5*math.erfc(abs(z)/math.sqrt(2))

def mwu(x, y):
    x = np.log(np.asarray(x)); y = np.log(np.asarray(y))
    n1, n2 = len(x), len(y); allv = np.concatenate([x, y])
    order = np.argsort(allv, kind="mergesort"); r = np.empty(len(allv))
    r[order] = np.arange(1, len(allv)+1)
    sa = np.sort(allv); i = 0
    while i < len(sa):
        j = i
        while j+1 < len(sa) and abs(sa[j+1]-sa[i]) < 1e-15: j += 1
        if j > i:
            r[np.isin(allv, sa[i:j+1])] = (i+j)/2+1
        i = j+1
    U1 = r[:n1].sum() - n1*(n1+1)/2; mu = n1*n2/2
    _, c = np.unique(np.round(allv, 12), return_counts=True); t = c[c > 1]
    N = n1+n2
    var = n1*n2/12*((N+1)-(t**3-t).sum()/(N*(N-1)))
    z = (U1-mu)/math.sqrt(var)
    return 2*0.5*math.erfc(abs(z)/math.sqrt(2))

print(f"{'familia':22s} {'speedup':>8s} {'med_logdiff':>11s} {'p_wilcox':>10s} {'p_MWU':>10s} direccion")
for fr in sorted(data):
    tf = np.array(data[fr]["full_plane"]); ta = np.array(data[fr]["active_set"])
    d = np.log(tf) - np.log(ta)  # >0 => active mas rapido
    p1 = wilcoxon(tf, ta); p2 = mwu(tf, ta)
    sp = np.median(tf)/np.median(ta)
    dirn = "ACELERA" if np.median(d) > 0 else ("FRENA" if np.median(d) < 0 else "neutro")
    print(f"{fr:22s} x{sp:6.2f} {np.median(d):11.4f} {p1:10.2e} {p2:10.2e} {dirn}")
