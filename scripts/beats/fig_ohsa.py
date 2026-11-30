# Figure 9: Python reproduction of Optimized Hot Spot Analysis (FDR-corrected Gi*, fixed band at ISA first peak), all crime, Beats, 2024
src = open('figs_p1.py').read(); exec(src.split('# ---- Figures 1-2')[0])
import pandas as pd
OB = pickle.load(open('p1_ohsa_bins.pkl', 'rb')); T = pd.read_excel('Paper1_OHSA_Python_2024.xlsx')
fig, axs = plt.subplots(1, 3, figsize=(13.2, 5.6), gridspec_kw=dict(width_ratios=[1, 1.32, 0.62], wspace=0.05))
for ax, c in zip(axs[:2], ['Chicago', 'Houston']):
    g = L[c]['b']; bn = OB[(c, 'All')]; base(ax, c)
    g.plot(ax=ax, color=[GCOL[v] for v in bn], edgecolor='none', zorder=3); overlay(ax, c)
    r = T[(T.City == c) & (T.Crime == 'All')].iloc[0]
    ax.set_title(f'{c}: scale of analysis {r.Scale_ft:,.0f} ft ({r.Scale_ft/5280:.2f} mi)\nHot spots (95%+, FDR): {r.Hot95_FDR}; cold spots: {r.Cold95_FDR}', fontsize=9.5, loc='left')
    scale_north(ax, c, MILES[c])
axs[2].axis('off')
lg(axs[2], 'Gi* bin (FDR corrected)\nBeats, all crime,\nannual window, 2024', [patch(cc, l) for b_, cc, l in GIBIN] + [Line2D([], [], color='#404040', lw=1.0, label='District/Division boundary'), Line2D([], [], color='#9A9A9A', lw=0.6, label='Police Beat boundary')], loc='center')
save(fig, 'Fig_OHSA_Python_AllCrime_2024.png')
print('ok')
