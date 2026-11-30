# Paper 1 figures (2024, Beats; ISA thresholds) in the dissertation map style
import pickle, numpy as np, pandas as pd, geopandas as gpd, sys, warnings, matplotlib
warnings.filterwarnings('ignore'); matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrow, Patch
from matplotlib.lines import Line2D
sys.path.insert(0, '.'); from gistat import weights, gistar
plt.rcParams.update({'font.family': 'Liberation Serif'})
SP = 'data/raw/'
OUT = SP + 'pub1/figs/'
D = pickle.load(open('p1_inputs.pkl', 'rb'))
THR = {'Chicago': 17163.01, 'Houston': 63670.63}
WATER, OTHER, CITY = '#CFD3D4', '#F0F0F0', '#F4EFE6'
LAKE_CHI = '#BFE3F5'   # light powder blue for Lake Michigan and the Chicago River
GIBIN = [(-3, '#4575B5', 'Cold spot, 99% confidence'), (-2, '#849EBA', 'Cold spot, 95% confidence'), (-1, '#C0CCBE', 'Cold spot, 90% confidence'),
         (0, '#FFFFBF', 'Not significant'), (1, '#FAB984', 'Hot spot, 90% confidence'), (2, '#ED7551', 'Hot spot, 95% confidence'), (3, '#D62F27', 'Hot spot, 99% confidence')]
GCOL = {b: c for b, c, l in GIBIN}
SPEC = [('IVD', 'Inverse Distance'), ('IVD2', 'Inverse Distance Squared'), ('FDB', 'Fixed Distance Band'), ('ZOID', 'Zone of Indifference'),
        ('KNN', 'K-Nearest Neighbors (k = 4)'), ('CE', 'Contiguity Edges Only'), ('CEC', 'Contiguity Edges and Corners')]
UNITN = {'Chicago': ('Beat', 'District'), 'Houston': ('Beat', 'Division')}
chi_w = gpd.read_file(SP + 'local/chi.gdb', layer='ChicagoWater_Project')
L = {}
for c in D:
    b, cnt = D[c]['Beat']; d, _ = D[c]['District']
    city = gpd.GeoDataFrame(geometry=[b.union_all()], crs=b.crs)
    if c == 'Chicago':
        lakes = chi_w[chi_w.name == 'LAKE MICHIGAN'].to_crs(b.crs); rivers = chi_w[chi_w.name != 'LAKE MICHIGAN'].to_crs(b.crs)
    else:
        lk = gpd.read_file(SP + 'nat3/ne/ne_50m_lakes.geojson').to_crs(b.crs); x0, y0, x1, y1 = b.total_bounds
        lakes = lk.cx[x0 - 30000:x1 + 30000, y0 - 30000:y1 + 30000]; rivers = lakes.iloc[0:0]
    x0, y0, x1, y1 = city.total_bounds; pad = 0.04 * (x1 - x0)
    ext = (x0 - pad, x1 + pad, y0 - pad, y1 + pad)
    L[c] = dict(b=b, d=d, cnt=cnt, city=city, lakes=lakes, rivers=rivers, ext=ext)
def base(ax, c):
    e = L[c]['ext']; ax.set_facecolor(OTHER)
    if len(L[c]['lakes']): L[c]['lakes'].plot(ax=ax, color=LAKE_CHI if c == 'Chicago' else WATER, zorder=1)
    L[c]['city'].plot(ax=ax, color=CITY, edgecolor='none', zorder=1.5)
    ax.set_xlim(e[0], e[1]); ax.set_ylim(e[2], e[3]); ax.set_aspect('equal', adjustable='box'); ax.set_autoscale_on(False)
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_edgecolor('#7F7F7F'); s.set_linewidth(0.8)
    if c == 'Chicago': ax.text(e[1] - 0.1 * (e[1] - e[0]), e[2] + 0.62 * (e[3] - e[2]), 'Lake\nMichigan', fontsize=7, color='#4F7A93', style='italic', ha='center', zorder=2)
def overlay(ax, c, rivers=True):
    if rivers and len(L[c]['rivers']): L[c]['rivers'].plot(ax=ax, color=LAKE_CHI if c == 'Chicago' else WATER, edgecolor='none', zorder=5.5)
    L[c]['b'].boundary.plot(ax=ax, color='#9A9A9A', linewidth=0.15, zorder=6)
    L[c]['d'].boundary.plot(ax=ax, color='#404040', linewidth=0.6, zorder=7)
    L[c]['city'].boundary.plot(ax=ax, color='#303030', linewidth=0.8, zorder=7.5)
def scale_north(ax, c, miles, fs=6.5):
    # scale bar and north arrow inside one white box; box height is set in points so the arrow and 'N' always fit
    e = L[c]['ext']; W, H = e[1] - e[0], e[3] - e[2]; sx, sy = e[0] + 0.06 * W, e[2] + 0.04 * H; Lm = miles * 5280.0
    fig = ax.figure; fig.canvas.draw() if not hasattr(fig, '_drawn_once') else None
    bb = ax.get_window_extent(); pt = H / (bb.height * 72.0 / fig.dpi)          # data units per typographic point (vertical)
    ptx = W / (bb.width * 72.0 / fig.dpi)
    arrow_len, head_len = 10 * pt, 4.5 * pt; n_gap = 1.0 * pt; n_h = (fs + 1.5) * pt
    y_low = sy - 4 * pt; y_top = sy - 2 * pt + arrow_len + n_gap + n_h + 3 * pt
    y_top = max(y_top, sy + 0.008 * H + 2 * pt + fs * pt + 3 * pt)
    nx_ = sx + Lm + 0.03 * W + 22 * ptx + 9 * ptx
    x_right = nx_ + 9 * ptx
    ax.add_patch(Rectangle((sx - 0.035 * W, y_low), x_right - (sx - 0.035 * W), y_top - y_low, fc='white', ec='#404040', lw=0.7, zorder=19))
    for u, v, f in [(0, 0.25, 'black'), (0.25, 0.5, 'white'), (0.5, 1.0, 'black')]:
        ax.add_patch(Rectangle((sx + u * Lm, sy), (v - u) * Lm, 0.008 * H, fc=f, ec='black', lw=0.5, zorder=20))
    for v in (0, miles / 2, miles): ax.text(sx + v / miles * Lm, sy + 0.008 * H + 2 * pt, f'{v:g}', ha='center', va='bottom', fontsize=fs, zorder=20)
    ax.text(sx + Lm + 0.03 * W, sy + 0.004 * H, 'Miles', ha='left', va='center', fontsize=fs, zorder=20)
    ax.add_patch(FancyArrow(nx_, sy - 2 * pt, 0, arrow_len - head_len, width=3.2 * ptx, head_width=8 * ptx, head_length=head_len, length_includes_head=False, fc='black', ec='black', zorder=20))
    ax.text(nx_, sy - 2 * pt + arrow_len + n_gap, 'N', ha='center', va='bottom', fontsize=fs + 0.5, zorder=20)
def lg(obj, title, ents, **kw):
    l = obj.legend(handles=ents, title=title, frameon=True, fancybox=False, edgecolor='#404040', framealpha=1, fontsize=7.5, title_fontsize=8,
                   borderpad=0.7, labelspacing=0.45, handlelength=2.0, handleheight=1.1, alignment='left', **kw)
    l.get_frame().set_linewidth(0.8); l.set_zorder(20); return l
def patch(fc, label): return Patch(facecolor=fc, edgecolor='#6E6E6E', linewidth=0.5, label=label)
BND = lambda c: [Line2D([], [], color='#404040', lw=1.0, label=f'Police {UNITN[c][1]} boundary'), Line2D([], [], color='#9A9A9A', lw=0.6, label='Police Beat boundary')]
MILES = {'Chicago': 5, 'Houston': 10}
def save(fig, fn):
    for a in fig.axes: a.set_xlabel('') if a.get_xlabel().startswith(('East','North')) else None; a.set_ylabel('') if a.get_ylabel().startswith(('East','North')) else None
    fig.savefig(OUT + fn, dpi=300, bbox_inches='tight', pad_inches=0.05); plt.close(fig)

# ---- Figures 1-2: all-crime totals by Beat (proportional symbols)
for c in D:
    b = L[c]['b']; x = L[c]['cnt']['All']; cen = b.geometry.representative_point()
    vmax = x.max(); sz = lambda v: 2 + 160 * (np.asarray(v) / vmax)
    w, h = (7.4, 7.4) if c == 'Chicago' else (9.2, 6.6)
    fig, ax = plt.subplots(figsize=(w, h)); base(ax, c); overlay(ax, c)
    ax.scatter(cen.x, cen.y, s=sz(x), c='#E31A1C', edgecolors='#5A0000', linewidths=0.35, zorder=9)
    brk = [500, 1000, 2000, 4000] if c == 'Chicago' else [500, 1000, 3000, 6000]
    ents = [Line2D([], [], ls='', marker='o', markersize=np.sqrt(sz(v)), mfc='#E31A1C', mec='#5A0000', mew=0.35, label=f'{v:,}') for v in brk]
    l1 = ax.legend(handles=ents, title='Recorded incidents, 2024\n(all crime, per Beat)', frameon=True, fancybox=False, edgecolor='#404040', framealpha=1,
                   fontsize=7.5, title_fontsize=8, borderpad=1.0, labelspacing=1.9, handletextpad=1.6, borderaxespad=0.0, alignment='left',
                   loc='lower left', bbox_to_anchor=(1.02, 0.15))
    l1.get_frame().set_linewidth(0.8); ax.add_artist(l1)
    lg(ax, 'Boundaries', BND(c), loc='lower left', bbox_to_anchor=(1.02, 0.0), borderaxespad=0.0)
    scale_north(ax, c, MILES[c])
    save(fig, f'Fig_{c}_Beat_Totals_2024.png')

# ---- Figures 3-4: Gi* by spatial relationship (all crime, Beats, 2024)
BINS = {}
for c in D:
    g = L[c]['b']; x = L[c]['cnt']
    for s, _ in SPEC:
        W = weights(g, s, thr=THR[c], k=4, zoi='inc')
        for cat in x: BINS[(c, s, cat)] = gistar(x[cat], W)[2]
pickle.dump(BINS, open('p1_gi_bins_ISA.pkl', 'wb'))
for c in D:
    g = L[c]['b']; e = L[c]['ext']; asp = (e[3] - e[2]) / (e[1] - e[0])
    pw = 3.0; fig, axs = plt.subplots(2, 4, figsize=(4 * pw, 2 * pw * asp + 1.2), gridspec_kw=dict(wspace=0.04, hspace=0.18))
    for k, (s, nm) in enumerate(SPEC):
        ax = axs.flat[k]; base(ax, c); bn = BINS[(c, s, 'All')]
        g.assign(bn=bn).plot(ax=ax, color=[GCOL[v] for v in bn], edgecolor='none', zorder=3); overlay(ax, c)
        ax.set_title(f'{nm}\nHot spots (p < .05): {(bn >= 2).sum()}; cold spots: {(bn <= -2).sum()}', fontsize=9, loc='left')
        if k == 6: scale_north(ax, c, MILES[c])
    axs.flat[7].axis('off')
    lg(axs.flat[7], f'Getis-Ord Gi* bin\n{c} Beats, all crime, annual window, 2024', [patch(cc, l) for b_, cc, l in GIBIN] + BND(c), loc='center')
    save(fig, f'Fig_{c}_Gi_7Specs_AllCrime_2024.png')

# ---- Figure 6: agreement (number of specifications, of 7, with a 95%+ hot spot), 2 cities x 4 crime types
CATS = [('All', 'All crime'), ('Violent', 'Violent'), ('Property', 'Property'), ('Narcotics', 'Narcotics')]
AG = ['#FFFFFF', '#FEE5D9', '#FCBBA1', '#FC9272', '#FB6A4A', '#EF3B2C', '#CB181D', '#99000D']
fig = plt.figure(figsize=(12, 7.6)); gs = fig.add_gridspec(2, 5, width_ratios=[1, 1, 1, 1, 0.75], height_ratios=[1.25, 1], wspace=0.04, hspace=0.12)
for r, c in enumerate(['Chicago', 'Houston']):
    g = L[c]['b']
    for k, (cat, nm) in enumerate(CATS):
        ax = fig.add_subplot(gs[r, k]); base(ax, c)
        n = sum((BINS[(c, s, cat)] >= 2).astype(int) for s, _ in SPEC)
        g.plot(ax=ax, color=[AG[v] for v in n], edgecolor='none', zorder=3); overlay(ax, c, rivers=False)
        ax.set_title(f'{c}: {nm}\nAny: {(n > 0).sum()}; all 7: {(n == 7).sum()}', fontsize=9, loc='left')
        if k == 0: scale_north(ax, c, MILES[c], fs=5.5)
lax = fig.add_subplot(gs[:, 4]); lax.axis('off')
lg(lax, 'Specifications (of 7) in which\nthe Beat is a 95%+ hot spot\nBeats, annual window, 2024', [patch(AG[v], str(v) if v else '0 (never)') for v in range(8)] +
   [Line2D([], [], color='#404040', lw=1.0, label='District/Division boundary')], loc='center')
save(fig, 'Fig_Hotspot_Agreement_2024.png')

# ---- Figure 7: concentration curves
fig, axs = plt.subplots(1, 2, figsize=(9, 3.9), sharey=True)
COL = {'All': '#222222', 'Violent': '#2166AC', 'Property': '#E08214', 'Narcotics': '#B2182B'}
for ax, c in zip(axs, ['Chicago', 'Houston']):
    for cat, nm in CATS:
        x = np.sort(L[c]['cnt'][cat])[::-1]; cs = np.r_[0, np.cumsum(x) / x.sum()]; fx = np.arange(len(cs)) / len(x)
        k = np.searchsorted(cs, 0.5); ax.plot(fx * 100, cs * 100, color=COL[cat], lw=1.6, label=f'{nm} ({100 * k / len(x):.1f}%)')
    ax.axhline(50, color='#888888', lw=0.7, ls='--'); ax.plot([0, 100], [0, 100], color='#BBBBBB', lw=0.7)
    ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.set_title(f'{c} ({len(x)} Beats), 2024', fontsize=10, loc='left')
    ax.set_xlabel('Beats, ranked by incidents (cumulative %)'); ax.grid(color='#EEEEEE', lw=0.5)
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    ax.legend(title='Crime type (% of Beats with\nhalf of incidents)', fontsize=8, title_fontsize=8, frameon=False, loc='lower right')
axs[0].set_ylabel('Incidents (cumulative %)')
save(fig, 'Fig_Concentration_Curves_2024.png')
print('done')
