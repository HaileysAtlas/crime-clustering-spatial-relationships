# Python reproduction of ArcGIS Pro Optimized Hot Spot Analysis for polygon counts, following Esri's documented steps:
# (1) locational outliers = features whose nearest-neighbor distance exceeds mean + 3 SD (excluded from scale calculations);
# (2) scale = first peak of incremental spatial autocorrelation (fixed distance band, Moran's I z-score, 10 bands);
#     no peak -> average distance to K = 0.05N neighbors (3 <= K <= 30), capped at one standard distance;
# (3) Getis-Ord Gi* with a fixed distance band at that scale; (4) False Discovery Rate correction (Benjamini-Hochberg) at 90/95/99%.
import pickle, numpy as np, pandas as pd, sys, itertools
sys.path.insert(0, '.')
from spstats import moran
from gistat import weights, gistar, centroids
from scipy.spatial import cKDTree
D = pickle.load(open('p1_inputs.pkl', 'rb')); RES = pickle.load(open('p1_results_ISA.pkl', 'rb')); sets = RES['sets']
SPECS = ['IVD', 'IVD2', 'FDB', 'ZOID', 'KNN', 'CE', 'CEC']
def bh(p, a):
    o = np.argsort(p); m = len(p); r = p[o] <= a * np.arange(1, m + 1) / m
    k = np.max(np.where(r)[0]) + 1 if r.any() else 0; s = np.zeros(m, bool); s[o[:k]] = True; return s
rows, out = [], {}
for city in D:
    g, cnt = D[city]['Beat']; XY = centroids(g); n = len(g)
    d, _ = cKDTree(XY).query(XY, 2); nn = d[:, 1]; outl = nn > nn.mean() + 3 * nn.std()
    keep = ~outl; d2, _ = cKDTree(XY[keep]).query(XY[keep], 2); start = d2[:, 1].max(); inc = d2[:, 1].mean()
    DM = np.sqrt(((XY[:, None] - XY[None]) ** 2).sum(-1))
    for cat, x in cnt.items():
        zs = [moran(x, (DM <= start + b * inc).astype(float))[2] for b in range(10)]
        pk = [i for i in range(1, 9) if zs[i] > zs[i - 1] and zs[i] >= zs[i + 1]]
        if pk: thr = start + pk[0] * inc; rule = 'ISA first peak'
        else:
            K = int(min(30, max(3, round(0.05 * n)))); dk, _ = cKDTree(XY).query(XY, K + 1); thr = dk[:, K].mean()
            sd = np.sqrt(((XY - XY.mean(0)) ** 2).sum(1).mean()); thr = min(thr, sd); rule = f'no peak; mean distance to {K} neighbors'
        W = weights(g, 'FDB', thr=thr); z, p, b = gistar(x, W)
        sig = {lv: bh(p, a) for lv, a in ((3, .01), (2, .05), (1, .10))}
        bf = np.zeros(n, int)
        for lv in (1, 2, 3): bf[sig[lv]] = lv
        bf = bf * np.sign(z).astype(int)
        hot = set(np.where(bf >= 2)[0]); out[(city, cat)] = bf
        S = [sets[(city, 'Beat', cat, s)] for s in SPECS]
        J = {s: (len(hot & S_) / len(hot | S_) if hot | S_ else np.nan) for s, S_ in zip(SPECS, S)}
        rows.append(dict(City=city, Crime=cat, Outliers=int(outl.sum()), Start_ft=round(start, 2), Increment_ft=round(inc, 2), Scale_ft=round(thr, 2), Rule=rule,
                         Hot95_noFDR=int((b >= 2).sum()), Hot95_FDR=len(hot), Hot99_FDR=int((bf == 3).sum()), Cold95_FDR=int((bf <= -2).sum()),
                         In_all7=len(hot & set.intersection(*S)), Outside_any7=len(hot - set.union(*S)), **{f'J_{s}': round(v, 2) for s, v in J.items()}))
R = pd.DataFrame(rows); pd.set_option('display.width', 250); print(R.to_string())
R.to_excel('Paper1_OHSA_Python_2024.xlsx', index=False); pickle.dump(out, open('p1_ohsa_bins.pkl', 'wb'))
