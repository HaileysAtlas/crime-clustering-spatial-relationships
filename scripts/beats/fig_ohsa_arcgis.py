# Figure 9: ArcGIS Pro Optimized Hot Spot Analysis, all crime, police beats, 2024.
# Bins are the ArcGIS output reproduced exactly in Python (fixed-band Gi* at the tool's chosen distance + FDR): Chicago 47 hot / 23 cold; Houston 3 / 8.
src = open('figs_p1.py').read(); exec(src.split('# ---- Figures 1-2')[0])
OB = pickle.load(open('p1_ohsa_arcgis_bins.pkl', 'rb'))
INFO = {'Chicago': ('first peak of incremental spatial autocorrelation', 16375.79, 47, 23),
        'Houston': ('no peak found; mean distance to 5 nearest neighbors', 17553.00, 3, 8)}
fig, axs = plt.subplots(1, 3, figsize=(13.2, 5.8), gridspec_kw=dict(width_ratios=[1, 1.32, 0.62], wspace=0.05))
for ax, c in zip(axs[:2], ['Chicago', 'Houston']):
    g = L[c]['b']; bn = OB[c]; base(ax, c)
    g.plot(ax=ax, color=[GCOL[v] for v in bn], edgecolor='none', zorder=3); overlay(ax, c)
    rule, d, h, k = INFO[c]
    ax.set_title(f'{c}: distance band {d:,.0f} ft ({d/5280:.2f} mi)\n{rule}\nHot spots (95%+, FDR): {h}; cold spots: {k}', fontsize=9.5, loc='left')
    scale_north(ax, c, MILES[c])
axs[2].axis('off')
lg(axs[2], 'Gi* bin (FDR corrected)\nBeats, all crime,\nannual window, 2024', [patch(cc, l) for b_, cc, l in GIBIN] + [Line2D([], [], color='#404040', lw=1.0, label='District/Division boundary'), Line2D([], [], color='#9A9A9A', lw=0.6, label='Police Beat boundary')], loc='center')
save(fig, 'Fig_OHSA_ArcGIS_AllCrime_2024.png'); print('ok')
