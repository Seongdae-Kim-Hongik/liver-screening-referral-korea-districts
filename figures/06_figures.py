import csv, json, os, math
import numpy as np, geopandas as gpd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap

B = os.environ['PROJECT_ROOT']
F = B + '/MS/figures'; os.makedirs(F, exist_ok=True)
rd = lambda f: list(csv.DictReader(open(f, encoding='utf-8-sig')))
plt.rcParams.update({'font.family': 'Arial', 'font.size': 11, 'axes.labelsize': 12, 'xtick.labelsize': 10, 'ytick.labelsize': 10, 'pdf.fonttype': 42})
LETTER = 36

def north_and_scale(ax):
    from matplotlib.patches import Polygon, Rectangle
    t = ax.transAxes
    ax.add_patch(Polygon([[0.92, 0.95], [0.885, 0.84], [0.92, 0.868]], closed=True, facecolor='black', edgecolor='black', lw=0.8, transform=t, clip_on=False))
    ax.add_patch(Polygon([[0.92, 0.95], [0.955, 0.84], [0.92, 0.868]], closed=True, facecolor='white', edgecolor='black', lw=0.8, transform=t, clip_on=False))
    ax.text(0.92, 0.825, 'N', transform=t, ha='center', va='top', fontsize=16, fontweight='bold')
    (x0, x1), (y0, y1) = ax.get_xlim(), ax.get_ylim()
    xs, ys, h = x0 + 0.56 * (x1 - x0), y0 + 0.015 * (y1 - y0), 0.012 * (y1 - y0)
    for i, fc in enumerate(('black', 'white')):
        ax.add_patch(Rectangle((xs + i * 50000, ys), 50000, h, facecolor=fc, edgecolor='black', lw=0.8, clip_on=False))
    for km in (0, 50, 100):
        ax.text(xs + km * 1000 - (9000 if km == 100 else 0), ys + h * 1.4, str(km) + (' km' if km == 100 else ''),
                ha='left' if km == 100 else 'center', va='bottom', fontsize=8)
N = json.load(open(B + '/산출/05_derived.json'))
area = {int(r['area']): r['sigungu_cd'] for r in rd(B + '/키트/area_map_229.csv')}
eff = {}
for r in rd(B + '/산출/05_district_effects.csv'):
    eff.setdefault(r['id'], {})[area[int(r['area'])]] = math.exp(float(r['mean']))
shp = gpd.read_file(os.environ['BOUNDARY_SHP'])
assert set(shp.sigungu_cd.astype(str)) == set(area.values())
shp['sigungu_cd'] = shp.sigungu_cd.astype(str)

cuts = [0, 0.5, 0.67, 0.83, 1.2, 1.5, 2.0, 99]
cols = ['#2166ac', '#67a9cf', '#d1e5f0', '#f2f2f2', '#fddbc7', '#ef8a62', '#b2182b']
labs = ['<0.50', '0.50 to <0.67', '0.67 to <0.83', '0.83 to <1.20', '1.20 to <1.50', '1.50 to <2.00', '≥2.00']

def mapax(ax, key, letter, title):
    v = shp.sigungu_cd.map(eff[key]).values
    idx = np.clip(np.searchsorted(cuts, v, side='right') - 1, 0, 6)
    shp.plot(ax=ax, color=[cols[i] for i in idx], edgecolor='#555555', linewidth=0.2)
    ax.set_axis_off(); ax.set_aspect('equal')
    ax.text(-0.03, 1.04, letter, transform=ax.transAxes, fontsize=LETTER, fontweight='bold', va='top')
    north_and_scale(ax)

fig = plt.figure(figsize=(7.0, 8.0))
gs = fig.add_gridspec(2, 2, height_ratios=[1.35, 1], hspace=0.42, wspace=0.05)
mapax(fig.add_subplot(gs[0, 0]), 'O_b03', 'A', 'Follow-up within 3 months')
mapax(fig.add_subplot(gs[0, 1]), 'O_b04', 'B', 'Suspected liver cancer')
handles = [matplotlib.patches.Patch(facecolor=c, edgecolor='#555555', linewidth=0.3, label=l) for c, l in zip(cols, labs)]
ax = fig.add_subplot(gs[1, :])
codes = sorted(area.values())
x = np.array([eff['O_b03'][c] for c in codes]); y = np.array([eff['O_b04'][c] for c in codes])
ax.scatter(x, y, s=12, color='#31688e', alpha=0.75, linewidths=0)
ax.set_xscale('log'); ax.set_yscale('log')
ax.set_xticks([0.25, 0.5, 1, 2, 4]); ax.set_xticklabels(['0.25', '0.5', '1', '2', '4'])
ax.set_yticks([0.5, 1, 2]); ax.set_yticklabels(['0.5', '1', '2'])
ax.minorticks_off()
ax.axvline(1, color='#999999', lw=0.7, ls='--'); ax.axhline(1, color='#999999', lw=0.7, ls='--')
ax.set_xlabel('District odds ratio, follow-up within 3 months')
ax.set_ylabel('District odds ratio,\nsuspected liver cancer')
ax.text(-0.17, 1.14, 'C', transform=ax.transAxes, fontsize=LETTER, fontweight='bold', va='top')
ax.spines[['top', 'right']].set_visible(False)
fig.canvas.draw()
mb = min(a_.get_position().y0 for a_ in fig.axes[:2])
fig.legend(handles=handles, loc='upper center', bbox_to_anchor=(0.5, mb - 0.005), ncol=4, frameon=False, fontsize=10,
           title='District odds ratio (1 = national average)', title_fontsize=10)
fig.savefig(F + '/Figure2.tif', dpi=1200, bbox_inches='tight', pil_kwargs={'compression': 'tiff_lzw'})
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
Image.open(F + '/Figure2.tif').convert('RGB').save(F + '/Figure2.tif', compression='tiff_lzw', dpi=(1200, 1200))
fig.savefig(F + '/Figure2_preview.png', dpi=200, bbox_inches='tight')
plt.close(fig)

rows = [r for r in rd(B + '/산출/05_funnel.csv') if r['outcome'] == 'rec']
O = np.array([float(r['O']) for r in rows]); E = np.array([float(r['E']) for r in rows]); n = np.array([float(r['n']) for r in rows])
oe = O / E
phi = N['funnel']['rec']['phi']
p = E.sum() / n.sum()
ee = np.linspace(E.min() * 0.9, E.max() * 1.05, 400)
se = np.sqrt(phi * (1 - p) / ee)
z = np.array([float(r['z_adj']) for r in rows])
fig, ax = plt.subplots(figsize=(6.8, 4.2))
grp = [(np.abs(z) <= 1.96, '#8c8c8c', 'Within 95% limits'),
       ((np.abs(z) > 1.96) & (np.abs(z) <= 3.09), '#e08214', 'Outside 95% limits'),
       (np.abs(z) > 3.09, '#b2182b', 'Outside 99.8% limits')]
for m, c, l in grp:
    ax.scatter(E[m], oe[m], s=14, color=c, label=l, linewidths=0)
for k, ls, l in ((1.96, '--', '95% limit'), (3.09, '-', '99.8% limit')):
    ax.plot(ee, 1 + k * se, color='#31688e', lw=0.9, ls=ls, label=l)
    ax.plot(ee, np.maximum(1 - k * se, 0), color='#31688e', lw=0.9, ls=ls)
ax.axhline(1, color='black', lw=0.7)
ax.set_xscale('log'); ax.set_ylim(0, 4)
ax.set_xlabel('Expected referrals, 2018–2024 (log scale)')
ax.set_ylabel('Observed/expected referrals')
ax.legend(frameon=False, fontsize=10, loc='upper right')
ax.spines[['top', 'right']].set_visible(False)
fig.savefig(F + '/Figure1.pdf', bbox_inches='tight')
fig.savefig(F + '/Figure1_preview.png', dpi=200, bbox_inches='tight')
zz = (oe - 1) * E / np.sqrt(phi * E * (1 - E / n))
assert np.allclose(zz, z, atol=1e-6)
print('ok', int((np.abs(z) > 1.96).sum()), int((np.abs(z) > 3.09).sum()), float(p), float((E / n).min()), float((E / n).max()))
