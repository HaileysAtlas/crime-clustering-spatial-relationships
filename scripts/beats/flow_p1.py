import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, FancyArrowPatch
plt.rcParams.update({'font.family': 'Liberation Serif'})
BLUE, GRAY, GREEN, MAUVE, TAN, LINE = '#AEB9EC', '#D9D9D9', '#C5DAC8', '#D9C2D0', '#EED9A9', '#222222'
fig, ax = plt.subplots(figsize=(13.3, 7.2)); ax.set_xlim(0, 133); ax.set_ylim(0, 72); ax.axis('off')
def box(x, y, w, h, txt, fc, rnd=True, bold=False, fs=9.5, ec='none'):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=f"round,pad=0,rounding_size={1.6 if rnd else 0}", fc=fc, ec=ec, lw=1.2))
    ax.text(x, y, txt, ha='center', va='center', fontsize=fs, weight='bold' if bold else 'normal', linespacing=1.2)
def diamond(x, y, w, h, txt, fs=9.5):
    ax.add_patch(Polygon([(x - w / 2, y), (x, y + h / 2), (x + w / 2, y), (x, y - h / 2)], fc=GRAY, ec='none'))
    ax.text(x, y, txt, ha='center', va='center', fontsize=fs, linespacing=1.2)
def arr(x0, y0, x1, y1):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle='-|>', mutation_scale=13, lw=1.6, color=LINE, shrinkA=0, shrinkB=0))
def head(x, txt): ax.text(x, 70, txt, ha='center', va='center', fontsize=10, style='italic', color='#444444')
for x, t in [(9, 'Data'), (27, 'Representation'), (49, 'Threshold'), (66.5, 'Spatial relationships'), (86, 'Statistics'), (107.5, 'Comparison'), (127, 'Synthesis')]: head(x, t)
# 1 data
box(9, 46, 16, 17, 'Chicago, 2024\n259,311 incidents\n277 beats\n22 districts', BLUE, rnd=False, ec=LINE)
box(9, 25, 16, 17, 'Houston, 2024\n220,245 incidents\n118 beats\n17 divisions', BLUE, rnd=False, ec=LINE)
arr(17, 46, 19.5, 40); arr(17, 25, 19.5, 31)
# 2 representation
box(27, 44, 14, 13, 'Crime category\nAll crime\nViolent\nProperty\nNarcotics', GREEN)
box(27, 27, 14, 11, 'Unit of analysis\nBeats\nDistricts /\ndivisions', GREEN)
arr(34, 44, 41.5, 40); arr(34, 27, 41.5, 31)
# 3 threshold
diamond(49, 35.5, 15, 22, 'Distance\nthreshold\nBeats: ISA peak\nDistricts: 4th-\nnearest neighbor', fs=8.8)
arr(56.5, 35.5, 59, 35.5)
# 4 relationships (bracket)
rels = ['Inverse Distance', 'Inverse Distance\nSquared', 'Fixed Distance Band', 'Zone of Indifference', 'K-Nearest Neighbors\n(k = 4)', 'Contiguity Edges Only', 'Contiguity Edges\nand Corners']
ys = [62 - i * 8.6 for i in range(7)]
for y, r in zip(ys, rels): box(66.5, y, 14.6, 7, r, GREEN, fs=8.5)
for xb, s in ((58.6, 1), (74.4, -1)):
    ax.plot([xb + s * 1.2, xb, xb, xb + s * 1.2], [ys[0] + 4.2, ys[0] + 4.2, ys[-1] - 4.2, ys[-1] - 4.2], color=LINE, lw=4, solid_capstyle='butt')
arr(74.5, 46, 78.5, 50); arr(74.5, 25, 78.5, 21)
# 5 statistics
diamond(86, 52, 15, 15, 'Global:\nMoran’s I\nGeneral G')
diamond(86, 19, 15, 15, 'Local:\nGetis-Ord Gi*')
box(86, 35.5, 13, 6, 'Optimized Hot Spot\nAnalysis (ArcGIS Pro)', GRAY, fs=8.5)
ax.annotate('', xy=(86, 26.6), xytext=(86, 32.4), arrowprops=dict(arrowstyle='<|-|>', lw=1.2, color='#666666', ls='--'))
ax.text(87.2, 29.5, 'compare', fontsize=7.5, color='#555555', style='italic', va='center')
# 6 comparison outputs
outs = [(56, 'Moran’s I and General G\nby relationship, category,\nand unit'), (44, 'Hot- and cold-spot counts\n(95% confidence)'),
        (32, 'Agreement: Jaccard overlap;\nbeats hot under any / all 7'), (20, 'Concentration: share of\nbeats with half of incidents')]
for y, t in outs: box(107.5, y, 20, 8.5, t, MAUVE, rnd=False, fs=8.3)
arr(93.5, 52, 97.5, 56); arr(93.5, 52, 97.5, 44.5); arr(93.5, 19, 97.5, 31.5); arr(93.5, 19, 97.5, 43.5)
ax.text(107.5, 13.2, 'Concentration does not depend\non the spatial relationship', ha='center', fontsize=7.5, style='italic', color='#555555')
# 7 synthesis
box(127, 38, 11, 16, 'Implications\nfor hotspot\nanalysis and\nhot spots\npolicing', TAN, rnd=False, bold=True, fs=9, ec=LINE)
for y in (56, 44, 32, 20): arr(117.5, y, 121.5, 38 + (y - 38) * 0.25)
fig.savefig('figs/Fig_Methods_Flowchart_2024.png', dpi=300, bbox_inches='tight', pad_inches=0.05)
