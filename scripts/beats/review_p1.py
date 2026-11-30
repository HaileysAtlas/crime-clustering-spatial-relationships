# Paper 1 reviewer analyses (Nov 17): (5) FDR hot-spot counts; (2) split-half predictive test; (4) density sensitivity; (6) Houston neighbor counts
import pickle, numpy as np, pandas as pd, sys
sys.path.insert(0, '.')
from gistat import weights, gistar
D = pickle.load(open('p1_inputs.pkl', 'rb')); RES = pickle.load(open('p1_results_ISA.pkl', 'rb')); sets = RES['sets']
THR = {'Chicago': 17163.006227, 'Houston': 63670.631077}
SPECS = ['IVD', 'IVD2', 'FDB', 'ZOID', 'KNN', 'CE', 'CEC']
CATS = ['All', 'Violent', 'Property', 'Narcotics']
def bh(p, a):
    o = np.argsort(p); m = len(p); r = p[o] <= a * np.arange(1, m + 1) / m
    k = np.max(np.where(r)[0]) + 1 if r.any() else 0; s = np.zeros(m, bool); s[o[:k]] = True; return s
Wc = {}
for city in D:
    g, _ = D[city]['Beat']
    for s in SPECS: Wc[(city, s)] = weights(g, s, thr=THR[city], k=4, zoi='inc')
# ---- (5) FDR
rows = []
for city in D:
    g, cnt = D[city]['Beat']
    for cat in CATS:
        for s in SPECS:
            z, p, b = gistar(cnt[cat], Wc[(city, s)])
            hot = (b >= 2); hotf = bh(p, .05) & (z > 0); coldf = bh(p, .05) & (z < 0)
            assert hot.sum() == len(sets[(city, 'Beat', cat, s)])
            rows.append(dict(City=city, Crime=cat, Spec=s, Hot95=int(hot.sum()), Hot95_FDR=int(hotf.sum()), Cold95=int((b <= -2).sum()), Cold95_FDR=int(coldf.sum())))
F = pd.DataFrame(rows)
# agreement under FDR (all crime)
agree = []
for city in D:
    g, cnt = D[city]['Beat']
    S = []
    for s in SPECS:
        z, p, b = gistar(cnt['All'], Wc[(city, s)]); S.append(set(np.where(bh(p, .05) & (z > 0))[0]))
    agree.append(dict(City=city, Any_FDR=len(set.union(*S)), All7_FDR=len(set.intersection(*S))))
A = pd.DataFrame(agree)
# ---- halves
c = pd.read_csv('data/raw/ijzp-q8t2__1_.csv', usecols=['date', 'beat'], low_memory=False)
c['m'] = pd.to_datetime(c.date).dt.month; c['beat_s'] = c.beat.astype(int).astype(str)
h = pd.read_excel('data/raw/Houston_2024_Crime/NIBRSPublicView2024.xlsx', usecols=['Incident', 'RMSOccurrenceDate', 'Beat'])
h['Beat'] = h.Beat.astype(str).str.strip(); h = h.drop_duplicates('Incident'); d = pd.to_datetime(h.RMSOccurrenceDate)
h = h[d.dt.year == 2024]; h['m'] = pd.to_datetime(h.RMSOccurrenceDate).dt.month
halves = {}
for city, df, key in (('Chicago', c, 'beat_s'), ('Houston', h, 'Beat')):
    g, _ = D[city]['Beat']; units = g['unit'].astype(str) if 'unit' in g else None
    if units is None: units = D[city]['Beat'][0].iloc[:, 0].astype(str)
    a = units.map(df[df.m <= 6].groupby(key).size()).fillna(0).values; b = units.map(df[df.m >= 7].groupby(key).size()).fillna(0).values
    halves[city] = (a, b)
    print(city, 'H1', int(a.sum()), 'H2', int(b.sum()), 'annual', int(D[city]['Beat'][1]['All'].sum()))
pr = []
for city in D:
    g, _ = D[city]['Beat']; area = g.geometry.area.values; a, b = halves[city]
    for s in SPECS:
        z, p, bb = gistar(a, Wc[(city, s)]); hot = bb >= 2; n = hot.sum()
        ca = b[hot].sum() / b.sum(); aa = area[hot].sum() / area.sum()
        top = np.argsort(-a)[:n]; tb = np.zeros(len(a), bool); tb[top] = True
        pr.append(dict(City=city, Spec=s, Hot_H1=int(n), Crime_share_H2=round(100 * ca, 1), Area_share=round(100 * aa, 1), PAI=round(ca / aa, 2) if aa else np.nan,
                       Beat_share=round(100 * n / len(a), 1), Crime_per_beat_ratio=round(ca / (n / len(a)), 2) if n else np.nan,
                       TopN_crime_share=round(100 * b[tb].sum() / b.sum(), 1), TopN_PAI=round((b[tb].sum() / b.sum()) / (area[tb].sum() / area.sum()), 2) if n else np.nan))
P = pd.DataFrame(pr)
# ---- (4) density: incidents per square mile (all crime)
dn = []
for city in D:
    g, cnt = D[city]['Beat']; sqmi = g.geometry.area.values / 5280.0 ** 2; x = cnt['All'] / sqmi
    for s in SPECS:
        z, p, b = gistar(x, Wc[(city, s)]); hd = set(np.where(b >= 2)[0]); hc = sets[(city, 'Beat', 'All', s)]
        dn.append(dict(City=city, Spec=s, Hot95_counts=len(hc), Hot95_density=len(hd), Both=len(hd & hc), Jaccard=round(len(hd & hc) / len(hd | hc), 2) if hd | hc else np.nan))
    print(city, 'beat area sq mi: min %.2f median %.2f max %.2f; corr(count, area) %.2f' % (sqmi.min(), np.median(sqmi), sqmi.max(), np.corrcoef(cnt['All'], sqmi)[0, 1]))
Dn = pd.DataFrame(dn)
# ---- (6) neighbors per beat under the distance band
nb = []
for city in D:
    W = Wc[(city, 'FDB')]; k = (W > 0).sum(1) - 1; n = len(k)
    nb.append(dict(City=city, Threshold_ft=THR[city], Mean_neighbors=round(k.mean(), 1), Median=int(np.median(k)), Max=int(k.max()), Share_of_beats_pct=round(100 * k.mean() / (n - 1), 1)))
NB = pd.DataFrame(nb)
pd.set_option('display.width', 250)
for nm, T in (('FDR', F), ('Agree_FDR', A), ('Predict', P), ('Density', Dn), ('Neighbors', NB)): print('==', nm); print(T.to_string(index=False))
with pd.ExcelWriter('Paper1_Reviewer_Analyses_2026-11-17.xlsx') as xw:
    for nm, T in (('FDR_counts', F), ('FDR_agreement', A), ('SplitHalf_PAI', P), ('Density_per_sqmi', Dn), ('FDB_neighbors', NB)): T.to_excel(xw, sheet_name=nm, index=False)
