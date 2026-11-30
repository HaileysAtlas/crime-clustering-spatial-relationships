import pickle, numpy as np, sys, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Patch
from matplotlib.lines import Line2D
from matplotlib.colors import LinearSegmentedColormap
sys.path.insert(0, '.'); from gistat import weights
plt.rcParams.update({'font.family': 'Liberation Serif'})
D = pickle.load(open('p1_inputs.pkl', 'rb')); g, _ = D['Chicago']['Beat']; THR = 17163.01
i = int(np.where(g.unit.astype(str) == '1523')[0][0])
c = g.geometry.centroid; X, Y = c.x.values, c.y.values; x0, y0 = X[i], Y[i]; d = np.hypot(X - x0, Y - y0)
cm = LinearSegmentedColormap.from_list('w', ['#FFFFFF', '#2F6F4F'])
SP = [('IVD', 'Inverse Distance', 'Weight 1/d within the threshold'), ('IVD2', 'Inverse Distance Squared', 'Weight 1/d² within the threshold'),
      ('FDB', 'Fixed Distance Band', 'Weight 1 within the threshold'), ('ZOID', 'Zone of Indifference', '1 within; 1/(d − t + 1) beyond'),
      ('KNN', 'K-Nearest Neighbors (k = 4)', 'Four nearest beat centroids'), ('CE', 'Contiguity Edges Only', 'Beats sharing a boundary'),
      ('CEC', 'Contiguity Edges and Corners', 'Beats sharing a boundary or corner')]
R = THR * 1.25
fig, axs = plt.subplots(2, 4, figsize=(12, 6.9), gridspec_kw=dict(wspace=0.05, hspace=0.22))
for k, (s, nm, sub) in enumerate(SP):
    ax = axs.flat[k]; W = weights(g, s, thr=THR, k=4, zoi='inc')[i].copy(); W[i] = 0
    rel = W / W.max() if W.max() > 0 else W
    if s in ('IVD', 'IVD2'): rel = np.where(W > 0, 0.15 + 0.85 * rel, 0)
    g.plot(ax=ax, color=[cm(v) for v in rel], edgecolor='#9A9A9A', linewidth=0.4)
    g.iloc[[i]].plot(ax=ax, color='#222222', edgecolor='black')
    nb = W > 0
    if s == 'ZOID': nb = d <= THR; nb[i] = False
    ax.scatter(X[nb], Y[nb], s=4, color='#1B3D2B', zorder=5)
    if s in ('IVD', 'IVD2', 'FDB', 'ZOID'): ax.add_patch(Circle((x0, y0), THR, fill=False, ls='--', lw=1.0, ec='#B2182B', zorder=6))
    ax.set_xlim(x0 - R, x0 + R); ax.set_ylim(y0 - R, y0 + R); ax.set_aspect('equal'); ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values(): sp.set_edgecolor('#7F7F7F')
    lab = f'{int(nb.sum())} within the threshold; all others ≈ 0' if s == 'ZOID' else f'{int(nb.sum())} neighbors'
    ax.set_title(f'{nm}\n{sub}\n{lab}', fontsize=9, loc='left'); ax.set_xlabel(''); ax.set_ylabel('')
ax = axs.flat[7]; ax.axis('off')
ents = [Patch(fc='#222222', ec='black', label='Focal beat (Beat 1523)'), Patch(fc=cm(1.0), ec='#9A9A9A', label='Neighbor, largest weight'),
        Patch(fc=cm(0.4), ec='#9A9A9A', label='Neighbor, smaller weight'), Patch(fc='white', ec='#9A9A9A', label='Not a neighbor (weight 0)'),
        Line2D([], [], color='#B2182B', ls='--', label='Distance threshold\n(17,163 ft, ISA first peak)'), Line2D([], [], ls='', marker='o', ms=3, color='#1B3D2B', label='Neighbor centroid')]
lg = ax.legend(handles=ents, loc='upper center', bbox_to_anchor=(0.5, 1.0), title='Chicago police beats, 2024\nWeights shown relative to the\nlargest neighbor weight', fontsize=8.5, title_fontsize=9,
               frameon=True, fancybox=False, edgecolor='#404040', alignment='left', labelspacing=0.7)
ax.text(0.5, -0.02, 'Zone of indifference weights beyond the\nthreshold fall below 0.01 within 100 ft,\nso they are not visible at this scale.', transform=ax.transAxes, ha='center', fontsize=8, style='italic', color='#555555')
fig.savefig('figs/Fig_Spatial_Relationships_Beat1523.png', dpi=300, bbox_inches='tight', pad_inches=0.05)
