"""Check each event step against the risk set and plot the cumulative incidence."""

from pathlib import Path
import os, hashlib, re, shutil, xml.etree.ElementTree as ET
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.offsetbox import HPacker, TextArea, AnnotationBbox
import pandas as pd, numpy as np
from PIL import Image, ImageChops
from scipy.stats import chi2
from plot_style import col, dc, ink, muted
from display import root, master, I
qa = root / 'QA'
der = root / 'cohort/04_Derived_Data'
out = root / 'Figures/Main/F4_Incidence'
ticks = [1, 4, 7, 10, 14, 18, 21, 24, 28]

def load(p):
    return pd.read_csv(p, float_precision='round_trip')
results = master()
cif = results['CIF']
gray = results['Gray'].set_index('db')
pd.concat([results[key].assign(source=key) for key in ['CIF', 'Gray']], ignore_index=True).to_csv(I / 'F4_Incidence.csv', index=False, float_format='%.14g')

def verify():
    checks = []
    for d in 'me':
        events = load(der / (d + 'cif.csv'))
        gr = gray.loc[d]
        cross = load(der / (d + 'gray_check.csv'))
        assert abs(cross.test.iloc[0] - gr.chi2) < 1e-08 and np.isclose(chi2.sf(gr.chi2, gr.df), gr.p, atol=0, rtol=1e-08)
        for k in range(4):
            a = events.query('grp==@k')
            tab = pd.crosstab(a.exitday, a.event).reindex(columns=[0, 1, 2], fill_value=0).sort_index()
            times = np.unique(np.r_[ticks, tab.index])
            z = tab.reindex(times, fill_value=0).to_numpy()
            risk = len(a) - np.r_[0, np.cumsum(z.sum(axis=1))[:-1]]
            surv = np.r_[1.0, np.cumprod(1 - z[:, 1:].sum(axis=1) / risk)[:-1]]
            y = np.cumsum(surv * z[:, 1] / risk)
            t = cif.query('db==@d and grp==@k')
            np.testing.assert_allclose(times, t.day, atol=5.1e-11, rtol=0)
            np.testing.assert_array_equal(risk, t.at_risk)
            np.testing.assert_allclose(y, t.death, atol=5.1e-13, rtol=0)
            assert abs(cross.endpoint.iloc[k] - y[-1]) < 1e-12
            checks.append([d, 'ABCD'[k], len(a), len(t), z[:, 1].sum(), t.death.iloc[-1], len(ticks), gr.chi2, int(gr.df), gr.p, 'PASS'])
    pd.DataFrame(checks, columns=['db', 'group', 'N', 'time_rows', 'deaths', 'CIF28', 'displayed_risk_counts', 'Gray_chi2', 'df', 'p', 'check']).to_csv(qa / 'Checks.csv', index=False)
    print('CIF records', len(cif), 'Gray', gray.p.to_dict(), flush=True)

def draw():
    mpl.rcParams.update({'font.family': 'Times New Roman', 'font.size': 8.5, 'axes.labelcolor': ink, 'text.color': ink, 'axes.edgecolor': muted, 'xtick.color': muted, 'ytick.color': ink, 'axes.spines.right': False, 'axes.spines.top': False, 'axes.linewidth': 2, 'svg.fonttype': 'path', 'pdf.fonttype': 42, 'legend.frameon': False, 'savefig.facecolor': 'white', 'lines.antialiased': True, 'path.simplify': False, 'path.snap': False, 'agg.path.chunksize': 0, 'lines.scale_dashes': False, 'svg.hashsalt': 'F4HFV23'})
    f = plt.figure(figsize=(180 / 25.4, 119 / 25.4), dpi=180, facecolor='white')
    handles = []
    items = []
    counts = []
    axes = []
    labels = ['A   15 → 15', 'B   <15 → 15', 'C   15 → <15', 'D   <15 → <15']
    for j, d in enumerate('me'):
        a = f.add_axes([[0.063, 0.558][j], 0.298, 0.429, 0.565])
        axes.append(a)
        a.set(xticks=ticks, yticks=range(0, 26, 5), xlim=(0.5, 28.6), ylim=(0, 26))
        a.set_xlabel('Days since ICU admission', fontsize=9.05, labelpad=2.7)
        if not j:
            a.set_ylabel('Cumulative incidence (%)', fontsize=9.05, labelpad=3)
        a.tick_params(axis='both', which='major', labelsize=8.45, pad=2.7, length=2.7, width=2)
        a.set_axisbelow(True)
        a.grid(axis='y', color='#E5EBEF', lw=2, alpha=0.48)
        a.text(0, 1.047, '(A)    MIMIC-IV' if j == 0 else '(B)    eICU-CRD', transform=a.transAxes, fontsize=10.3, color=dc[j], va='bottom', weight='bold')
        parts = [TextArea(text, textprops=dict(fontsize=8.6, color=ink, fontstyle=style)) for text, style in [('Gray’s test, ', 'normal'), ('P', 'italic'), (' < 0.001' if gray.loc[d, 'p'] < 0.001 else f" = {gray.loc[d, 'p']:.3f}", 'normal')]]
        note = AnnotationBbox(HPacker(children=parts, pad=0, sep=0, align='baseline'), (0.032, 0.903), xycoords='axes fraction', box_alignment=(0, 0.5), frameon=False, pad=0)
        a.add_artist(note)
        a.text(-0.04, -0.195, 'Number at risk', transform=a.transAxes, fontsize=8.75, weight='bold', va='center')
        for k in range(4):
            t = cif.query('db==@d and grp==@k')
            line, = a.step(t.day, t.death * 100, where='post', color=col[k], lw=2, ls=(0, (8.6, 4.72)) if k == 1 else '-', antialiased=True, solid_capstyle='round', solid_joinstyle='round', dash_capstyle='round', dash_joinstyle='round', label=labels[k], gid='cif_' + d + 'ABCD'[k], zorder=3 + k)
            np.testing.assert_array_equal(line.get_xdata(), t.day)
            np.testing.assert_array_equal(line.get_ydata(), t.death * 100)
            assert len(line.get_path().vertices) == 2 * len(t) - 1 and (not line.get_path().should_simplify)
            if not j:
                handles.append(line)
            ypos = -0.266 - 0.069 * k
            a.text(-0.037, ypos, 'ABCD'[k], transform=a.transAxes, color=col[k], ha='right', va='center', weight='bold', size=8.55)
            for day in ticks:
                n = int(t.loc[t.day == day, 'at_risk'].item())
                obj = a.text(day, ypos, str(n), ha='center', va='center', transform=a.get_xaxis_transform(), size=8.12, gid=f'risk_{d}_{k}_{day}')
                items.append((obj, a, day))
                counts.append([d, k, day, n])
    f.legend(handles, labels, loc='upper center', bbox_to_anchor=(0.501, 1.002), ncol=4, fontsize=9, handlelength=2.45, handletextpad=0.65, columnspacing=2.0, borderaxespad=0.48)
    f.canvas.draw()
    rend = f.canvas.get_renderer()
    for obj, a, day in items:
        b = obj.get_window_extent(rend)
        assert abs((b.x0 + b.x1) / 2 - a.transData.transform((day, 0))[0]) < 0.001
        assert min(b.x0, b.y0) > 0 and b.x1 < f.bbox.width
    pd.DataFrame(counts, columns=['db', 'grp', 'day', 'at_risk']).to_csv(qa / 'Risk.csv', index=False)
    for fmt in ('svg', 'pdf', 'png'):
        f.savefig(out.with_suffix('.' + fmt), dpi=600, facecolor='white')
    plt.close(f)
    im = Image.open(out.with_suffix('.png')).convert('RGB')
    im.save(out.with_suffix('.png'), dpi=(600, 600))
    im.save(out.with_suffix('.tiff'), dpi=(600, 600), compression='tiff_lzw')
    im.thumbnail((1270, 900))
    im.save(qa / 'preview.png')
if __name__ == '__main__':
    verify()
    draw()
