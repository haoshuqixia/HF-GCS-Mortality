"""Render transition flows, interval summaries and all supplementary figures."""

from display import *
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.ticker import FixedLocator, FixedFormatter, NullLocator, PercentFormatter
from matplotlib.lines import Line2D
from PIL import Image
from io import BytesIO
R = master()
from plot_style import *
WIDTH = 180 / 25.4
lines = ['-', (0, (4, 2)), '-', '-']
pdfpy = os.environ.get('HF_DOC_PYTHON', sys.executable)
mpl.rcParams.update({'font.family': 'Times New Roman', 'font.size': 10, 'axes.labelcolor': ink, 'text.color': ink, 'axes.edgecolor': muted, 'xtick.color': muted, 'ytick.color': ink, 'axes.spines.right': False, 'axes.spines.top': False, 'axes.linewidth': 0.7, 'svg.fonttype': 'path', 'pdf.fonttype': 42, 'axes.titleweight': 'bold', 'axes.titlesize': 11, 'legend.frameon': False, 'lines.linewidth': 1.7, 'savefig.facecolor': 'white'})
labels = ['A   15 → 15', 'B   <15 → 15', 'C   15 → <15', 'D   <15 → <15']

def get(k, d):
    t = R[k]
    return t[t.db == d].reset_index(drop=True)

def finish(f, name):
    (Y / 'Alternatives').mkdir(exist_ok=True)
    folder = F if name.startswith('F') else Y / 'Alternatives' if name.startswith('Alt') else S
    p = folder / name
    exportdata(name, folder)
    f.canvas.draw()
    box = f.get_tightbbox(f.canvas.get_renderer()).padded(0.105)
    ratio = WIDTH / box.width
    for _ in range(10):
        for t in f.findobj(mpl.text.Text):
            if t.get_text() and t.get_visible() and (t.get_fontsize() * ratio < 8.08):
                t.set_fontsize(8.08 / ratio)
        f.canvas.draw()
        box = f.get_tightbbox(f.canvas.get_renderer()).padded(0.105)
        ratio = WIDTH / box.width
    for line in f.findobj(mpl.lines.Line2D):
        if line.get_linestyle() not in ['None', 'none', '', None] and line.get_linewidth() > 0:
            if line.get_linewidth() < 1.1:
                line.set_alpha(0.53 if line.get_color() != grey else 0.36)
            line.set_linewidth(2.01 / ratio)
        if line.get_marker() in ['_', '|']:
            line.set_markeredgewidth(2.01 / ratio)
    for ax in f.axes:
        for spine in ax.spines.values():
            spine.set_linewidth(2.01 / ratio)
            spine.set_alpha(0.55)
        ax.tick_params(width=2.01 / ratio)
        for coll in ax.collections:
            if len(coll.get_linewidths()) and np.max(coll.get_linewidths()) > 0 and isinstance(coll, mpl.collections.LineCollection):
                coll.set_linewidth(2.01 / ratio)
        for patch in ax.patches:
            if patch.get_linewidth() > 0 and patch.get_edgecolor()[-1] > 0:
                patch.set_linewidth(2.01 / ratio)
    for fmt in ['svg', 'pdf']:
        f.savefig(p.with_suffix('.' + fmt), bbox_inches=box)
    subprocess.run([pdfpy, C / 'vector.py', str(p), str(WIDTH)], check=True)
    buf = BytesIO()
    f.savefig(buf, format='png', dpi=600 * ratio, bbox_inches=box)
    buf.seek(0)
    im = Image.open(buf).convert('RGB')
    im.save(p.with_suffix('.png'), dpi=(600, 600))
    im.save(p.with_suffix('.tiff'), dpi=(600, 600), compression='tiff_lzw')
    sizes = [u.get_fontsize() * ratio for u in f.findobj(mpl.text.Text) if u.get_text() and u.get_visible()]
    log = dict(figure=name, pixels=im.width, height=im.height, mm=im.width / 600 * 25.4, min_pt=min(sizes), max_pt=max(sizes), dpi=600)
    (Y / (name + '.json')).write_text(json.dumps(log))
    print(log, flush=True)
    plt.close(f)

def title(a, j, txt=''):
    a.set_title('(' + 'AB'[j] + ')    ' + names['me'[j]] + txt, loc='left', color=dc[j], pad=12)

def grid(a, axis='x'):
    a.grid(axis=axis, color=grey, lw=0.55)
    a.set_axisbelow(True)

def ci(a, y, q, l, u, c, m='o'):
    a.plot([l, u], [y, y], color=c, lw=1.6)
    a.plot(q, y, marker=m, color=c, ms=6, ls='')

def logaxis(a, limits=(0.44, 6.5), ticks=(0.5, 1, 2, 4, 6)):
    a.set_xscale('log')
    a.set_xlim(limits)
    a.xaxis.set_major_locator(FixedLocator(ticks))
    a.xaxis.set_major_formatter(FixedFormatter([str(t) for t in ticks]))
    a.xaxis.set_minor_locator(NullLocator())
    a.axvline(1, ls='--', c=muted, lw=0.9)
    a.set_xlabel('Odds ratio (95% CI)')
    a.spines['left'].set_visible(False)
    a.tick_params(axis='y', length=0, pad=9)

def forest(name, items, datasets, head, lim, ticks):
    f, axs = plt.subplots(1, 2, figsize=(9.3, 0.45 * len(items) + 1.15))
    f.subplots_adjust(wspace=0.9)
    for j, (a, tab) in enumerate(zip(axs, datasets)):
        a.set_yticks(range(len(items)), items if not j else [])
        a.set_ylim(len(items) - 0.45, -0.65)
        logaxis(a, lim, ticks)
        a.set_title('(' + 'AB'[j] + ')    ' + head[j], loc='left', pad=11, color=dc[j])
        for i, r in enumerate(tab):
            val = 'Not applicable'
            if r is not None and pd.notna(r.OR):
                assert r.lo >= lim[0] and r.hi <= lim[1], (name, r.lo, r.hi)
                ci(a, i, r.OR, r.lo, r.hi, dc[j], 's' if j else 'o')
                val = f'{r.OR:.2f} ({r.lo:.2f}–{r.hi:.2f})'
            a.text(1.05, i, val, transform=a.get_yaxis_transform(), va='center', size=9)
    finish(f, name)
from matplotlib.path import Path as Curve
from matplotlib.patches import PathPatch, Patch
from matplotlib.colors import Normalize, LinearSegmentedColormap
from matplotlib.cm import ScalarMappable
glabels = ['15 → 15', '<15 → 15', '15 → <15', '<15 → <15']
norm = Normalize(0.05, 0.21)
cm = LinearSegmentedColormap.from_list('risk', ['#e6f3fb', '#91bad4', '#457ea4', '#113f64'])

def exportdata(name, folder):
    id = name.split('_')[0]
    maps = {'F1': ['Flow'], 'F2': ['Fig2'], 'F3': ['Dynamic'], 'F4': ['CIF', 'Gray'], 'F5': ['Risk15'], 'F6': ['Fig6'], 'S1': ['Reclass'], 'S2': ['Dynamic'], 'S3': ['Components'], 'S4': ['Recovery'], 'S5': ['Hospitals', 'Weighted'], 'S7': ['Subgroups'], 'S8': ['Calibration'], 'S9': ['m_MI_trace', 'e_MI_trace'], 'AltA': ['Dynamic'], 'AltB': ['Dynamic']}
    if id.startswith('S6'):
        tag = {'S6a': 'Legacy', 'S6b': 'Aligned', 'S6c': 'A', 'S6d': 'B'}[id]
        parts = [R[q][R[q].model == tag].assign(source=q) for q in ['Love', 'Weight_hist21', 'Diagnostics_show']]
    else:
        parts = [R[q].assign(source=q) for q in maps[id]]
        if maps[id] == ['Dynamic']:
            parts = [parts[0].query('width==2')]
    for where in [I]:
        save(pd.concat(parts, ignore_index=True), name, where)

def transitions():
    fig = plt.figure(figsize=(10.4, 7.35))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.15, 1], hspace=0.52, wspace=0.28, left=0.04, right=0.96, bottom=0.15, top=0.9)
    for j, d in enumerate('me'):
        a = fig.add_subplot(gs[j, 0])
        q = get('Fig2', d)
        n = q.n.sum()
        a.set(xlim=(-0.32, 1.32), ylim=(-0.015, 1.03))
        a.axis('off')
        a.text(0, 1.21, '(' + 'AB'[j] + ')    ' + names[d] + f'   (n = {n:,})', transform=a.transAxes, fontsize=12, weight='bold', color=dc[j])
        w = 0.88 * q.n.to_numpy() / n
        starts = {}
        ends = {}
        for side, order, tot in [(0, [[0, 2], [1, 3]], starts), (1, [[0, 1], [2, 3]], ends)]:
            a.text(side, 1.075, 'First GCS' if not side else 'Last GCS', ha='center', size=10.5, weight='bold')
            y = 1
            for k, idx in enumerate(order):
                hi = y
                for i in idx:
                    tot[i] = y
                    y -= w[i]
                a.add_patch(Rectangle((side - 0.016, y), 0.032, hi - y, color=ink, lw=0, zorder=6))
                a.text(side + (0.043 if side else -0.043), (hi + y) / 2, ('15' if k == 0 else '<15') + '\n' + f'{q.n.iloc[idx].sum():,}', ha='left' if side else 'right', va='center', size=10, weight='bold')
                y -= 0.12
        for k in [0, 3, 1, 2]:
            l = starts[k]
            r = ends[k]
            h = w[k]
            verts = [(0, l), (0.41, l), (0.59, r), (1, r), (1, r - h), (0.59, r - h), (0.41, l - h), (0, l - h), (0, l)]
            a.add_patch(PathPatch(Curve(verts, [1, 4, 4, 4, 2, 4, 4, 4, 79]), facecolor=col[k], edgecolor='white', lw=0.6, alpha=1))
        a = fig.add_subplot(gs[j, 1])
        a.set_xlim(0, 2)
        a.set_ylim(2, 0)
        a.set_xticks([0.5, 1.5], ['Last GCS 15', 'Last GCS <15'], weight='bold')
        a.xaxis.tick_top()
        a.set_yticks([0.5, 1.5], ['First GCS 15', 'First GCS <15'], size=9.5)
        a.tick_params(length=0, pad=7)
        for sp in a.spines.values():
            sp.set_visible(False)
        for i, r in q.iterrows():
            x, y = (i // 2, i % 2)
            c = cm(norm(r.risk))
            tc = 'white' if np.dot([0.2126, 0.7152, 0.0722], ((np.array(c[:3]) + 0.055) / 1.055) ** 2.4) < 0.179 else 'black'
            a.add_patch(Rectangle((x, y), 1, 1, fc=c, ec='white', lw=2))
            for off, t, size, weight in [(0.28, f'{r.risk:.2%}', 14, 'bold'), (0.55, f'{r.low * 100:.2f}–{r.high * 100:.2f}%', 10, 'normal'), (0.79, f'n = {r.n:,}', 9.5, 'normal')]:
                a.text(x + 0.5, y + off, t, ha='center', va='center', color=tc, size=size, weight=weight)
    cb = fig.colorbar(ScalarMappable(norm=norm, cmap=cm), cax=fig.add_axes([0.586, 0.073, 0.34, 0.018]), orientation='horizontal', ticks=[0.05, 0.09, 0.13, 0.17, 0.21])
    cb.solids.set_rasterized(False)
    cb.ax.xaxis.set_major_formatter(PercentFormatter(1))
    cb.outline.set_visible(False)
    cb.set_label('Standardized mortality risk')
    fig.legend([Patch(fc=c) for c in col], labels, ncol=2, loc='center', bbox_to_anchor=(0.235, 0.067), handlelength=1.4, columnspacing=2.8)
    finish(fig, 'F2_Transitions')

def dynamics(mode='mean'):
    f, axs = plt.subplots(2, 2, figsize=(11, 6.75), gridspec_kw={'height_ratios': [3.3, 1.2], 'hspace': 0.34, 'wspace': 0.27})
    for j, d in enumerate('me'):
        a = axs[0, j]
        h = axs[1, j]
        t = get('Dynamic', d).query('width==2')
        title(a, j)
        grid(a, 'y')
        a.set_xlim(0, 24)
        a.set_xticks(range(0, 25, 2))
        a.tick_params(labelsize=9)
        a.set_ylabel({'mean': 'Mean observed GCS', 'median': 'Median observed GCS', 'lt15': 'Observed GCS <15 (%)'}[mode])
        if mode == 'lt15':
            a.set_ylim(0, 100)
        elif mode == 'mean':
            bottom = min(9, int(np.floor(R['Exposure96'].lo.min())))
            a.set_ylim(bottom, 15)
            a.set_yticks(range(bottom, 16))
            assert t.hi.max() <= 15
        else:
            a.set_ylim(3, 15)
            a.set_yticks(range(3, 16, 2))
        for k, z in t.groupby('grp'):
            x = z.mid.to_numpy()
            y = z[mode].to_numpy() * (100 if mode == 'lt15' else 1)
            if mode != 'lt15':
                lo, hi = ('lo', 'hi') if mode == 'mean' else ('p25', 'p75')
                a.fill_between(x, z[lo], z[hi], color=col[k], alpha=0.16, linewidth=0)
            a.plot(x, y, lw=1.75, c=col[k], marker=['o', '^', 's', 'D'][k], label=labels[k], ls=lines[k], ms=4.8, clip_on=False)
        mat = t.pivot(index='grp', columns='start', values='coverage').values
        h.pcolormesh(np.arange(0, 25, 2), np.arange(5), mat, vmin=0, vmax=1, cmap='Blues', shading='flat', linewidth=0)
        h.set(xlim=(0, 24), ylim=(4, 0))
        h.set(xticks=range(0, 25, 2), xlabel='Hours since ICU admission', yticks=np.arange(4) + 0.5, yticklabels=list('ABCD'))
        h.tick_params(length=0, labelsize=9)
        for lab, c in zip(h.get_yticklabels(), col):
            lab.set_color(c)
            lab.set_weight('bold')
        for _, r in t.iterrows():
            h.text(r.mid, r.grp + 0.5, f'{100 * r.coverage:.0f}', ha='center', va='center', size=8.7, c='white' if r.coverage > 0.65 else ink)
        h.set_title('(' + 'CD'[j] + ')    Patients with a measurement (%)', loc='left', size=10, pad=6)
    f.legend(*axs[0, 0].get_legend_handles_labels(), ncol=4, loc='upper center', bbox_to_anchor=(0.5, 1.055))
    finish(f, {'mean': 'F3_Observed', 'median': 'AltA_Median', 'lt15': 'AltB_LowScore'}[mode])

def run(jobs):
    for k, fun in jobs.items():
        if len(sys.argv) == 1 or k in sys.argv:
            fun()
if __name__ == '__main__':
    run({'F2': transitions, 'F3': dynamics})

def reclass():
    f, a = plt.subplots(figsize=(9, 3.25))
    q = R['Reclass']
    x = np.zeros(4)
    a.set_xlim(0, 1)
    a.set_ylim(3.6, -0.6)
    for k, c, lab in [('same', dc[0], 'Same group'), ('changed', col[1], 'Changed group'), ('lost', col[2], 'No longer eligible')]:
        w = q[k] / q.n
        a.barh(range(4), w, left=x, color=c, label=lab, height=0.6)
        for i, v in enumerate(w):
            if v > 0.085:
                a.text(x[i] + 0.5 * v, i, f'{v:.1%}', color='white', ha='center', va='center', weight='bold')
        x = x + w
    a.set_yticks(range(4), [f'{s}    (n = {n:,})' for s, n in zip(glabels, q.n)])
    a.xaxis.set_major_formatter(PercentFormatter(1))
    a.set_xlabel('Share of original group')
    a.tick_params(axis='y', length=0)
    a.spines['left'].set_visible(False)
    a.text(1.03, -0.59, 'Excluded, n (%)', weight='bold')
    for i, r in q.iterrows():
        a.text(1.03, i, f'{r.lost:,} ({r.lost / r.n:.1%})', va='center')
    a.legend(loc='upper center', ncol=3, bbox_to_anchor=(0.52, 1.25))
    finish(f, 'S1_Reclassification')

def distribution():
    f, axs = plt.subplots(4, 2, figsize=(10.6, 8.45), sharex=True)
    f.subplots_adjust(hspace=0.27, wspace=0.34)
    for j, d in enumerate('me'):
        for k in range(4):
            a = axs[k, j]
            q = get('Dynamic', d).query('width==2 and grp==@k')
            z = q[['normal', 'mild', 'moderate', 'severe']].to_numpy().T
            im = a.pcolormesh(np.arange(0, 25, 2), np.arange(5), z, vmin=0, vmax=1, cmap='Blues', shading='flat', linewidth=0)
            a.set(xlim=(0, 24), ylim=(4, 0))
            a.set_yticks(np.arange(4) + 0.5, ['15', '>13 to <15', '>8 to 13', '≤8'], size=8.5)
            a.set_ylabel(glabels[k], color=col[k], weight='bold', size=10)
            if not k:
                title(a, j)
            if k == 3:
                a.set_xlabel('Hours since ICU admission')
                a.set_xticks(range(0, 25, 2))
            a.tick_params(length=0)
            for r, t in np.ndindex(z.shape):
                if z[r, t] >= 0.005:
                    a.text(1 + 2 * t, r + 0.5, f'{100 * z[r, t]:.0f}', ha='center', va='center', color='white' if z[r, t] > 0.65 else ink, size=7.4)
    cb = f.colorbar(im, cax=f.add_axes([0.94, 0.24, 0.014, 0.49]))
    cb.solids.set_rasterized(False)
    cb.ax.yaxis.set_major_formatter(PercentFormatter(1))
    cb.set_label('Share of observed patients')
    finish(f, 'S2_Distribution')

def comps():
    keys = ['Eye', 'Verbal', 'Motor', 'Eye or motor', 'Verbal alone', 'Multiple', 'Exclude verbal only']
    t = get('Associations', 'm')
    forest('S3_Components', keys, [[t[t.analysis == 'B ' + k + ' ' + key].iloc[0] for key in keys] for k in ['All', 'Unsupported']], ['Valid triples', 'No support recorded'], (0.4, 8.7), [0.5, 1, 2, 4, 8])

def recover():
    f, axs = plt.subplots(1, 2, figsize=(9.6, 3.7))
    f.subplots_adjust(wspace=0.42)
    for j, d in enumerate('me'):
        a = axs[j]
        title(a, j)
        t = get('Recovery', d)
        t = t[t.analysis.str.startswith('Recovery reduced')].reset_index(drop=True)
        a.errorbar(np.arange(4), t.OR, yerr=np.array([t.OR - t.lo, t.hi - t.OR]), fmt='o', ms=6, color=dc[j], capsize=4)
        a.axhline(1, color=muted, ls='--', lw=0.9)
        a.set_yscale('log')
        a.set_xlim(-0.45, 3.45)
        a.set_ylim(0.4, 4.2)
        a.yaxis.set_minor_locator(NullLocator())
        a.set_yticks([0.5, 1, 2, 3], ['0.5', '1', '2', '3'])
        a.set_ylabel('Odds ratio (95% CI)')
        a.set_xticks(range(4), [f'{k}\nn = {n:,}' for k, n in zip(['Any', 'Later', '≥2 h', '≥4 h'], t.total)], size=9)
        a.set_xlabel('Opportunity after first nadir')
        grid(a, 'y')
        for i, r in t.iterrows():
            a.text(i, r.hi * 1.1, f'{r.OR:.2f}', ha='center', color=dc[j], weight='bold')
    finish(f, 'S4_Recovery')

def hospital():
    f, axs = plt.subplots(1, 2, figsize=(10, 4.1))
    f.subplots_adjust(wspace=0.35)
    a, b = axs
    h = R['Hospitals']
    a.scatter(h.candidate, h.coverage * 100, c=dc[1], alpha=0.55, s=22, lw=0)
    a.set_xscale('log')
    a.set(xlabel='Candidates per hospital (log scale)', ylabel='GCS coverage (%)', ylim=(-5, 105))
    a.set_title('(A)    Hospital size and coverage', loc='left')
    grid(a, 'y')
    b.set_title('(B)    Coverage restrictions', loc='left')
    logaxis(b, (0.5, 4.6), [0.5, 1, 2, 3, 4])
    b.set_yticks(range(5), ['All', '≥50%', '≥70%', '≥80%', '≥90%'])
    b.set_ylim(4.4, -0.55)
    for j, m in enumerate([1, 20]):
        s = R['Weighted']
        t = s[(s.grp == 2) & s.analysis.str.endswith('min ' + str(m))].reset_index(drop=True)
        for i, r in t.iterrows():
            ci(b, i + (j - 0.5) * 0.33, r.OR, r.lo, r.hi, dc[j], ['o', 's'][j])
    b.legend([Line2D([0], [0], color=c, marker=m) for c, m in zip(dc, ['o', 's'])], ['All sizes', '≥20 candidates'], loc='upper center', bbox_to_anchor=(0.5, -0.18), ncol=2)
    finish(f, 'S5_Hospitals')

def clinical(s):
    d = {'origin_Other': 'ICU source, other', 'hospfrom_Other': 'Hospital source, other', 'hospfrom_PACU': 'Hospital source, PACU', 'origin_ICU': 'ICU source, ICU', 'teaching_f': 'Nonteaching hospital', 'teaching_t': 'Teaching hospital', 'unit_CTICU': 'Cardiothoracic ICU', 'ed': 'Emergency department', 'postop': 'Elective / postoperative', 'early_hr': 'Heart rate', 'early_map': 'Mean arterial pressure', 'early_rr': 'Respiratory rate', 'early_spo': 'Oxygen saturation', 'early_creat': 'Creatinine', 'early_bun': 'Blood urea nitrogen', 'early_wbc': 'White blood cells', 'early_hgb': 'Hemoglobin', 'early_pressor': 'Early vasopressors', 'early_sed': 'Early sedation', 'early_venttime': 'Early airway support', 'unit_Cardiac Vascular Intensive Care Unit (CVICU)': 'Cardiovascular ICU', 'unit_Coronary Care Unit (CCU)': 'Coronary care unit'}
    if s.endswith('_missing'):
        return clinical(s[:-8]) + ' missing'
    return d.get(s, s.replace('region_', 'Region, ').replace('size_', 'Hospital beds, ').replace('>= ', '≥').replace('_', ' '))

def weightfig(tag, figid):
    f = plt.figure(figsize=(11.5, 9.7))
    a = f.add_axes([0.07, 0.66, 0.31, 0.25])
    b = f.add_axes([0.07, 0.34, 0.31, 0.215])
    c = f.add_axes([0.67, 0.19, 0.31, 0.72])
    g = f.add_axes([0.035, 0.053, 0.36, 0.187])
    h = R['Weight_hist21']
    h = h[h.model == tag]
    sch = ['Unweighted', 'Raw', '1%', '2.5%']
    colors = ['#596776', '#bc4d16', '#0072B2', '#00866c']
    marks = ['o', 's', '^', 'D']
    lab = ['Unweighted', 'Untrimmed IPSW', '1–99% IPSW', '2.5–97.5% IPSW']
    for j, k in enumerate(['Included', 'Excluded']):
        q = h[(h.variable == 'S1') & (h.scheme == k)]
        a.stairs(q.proportion * 100, np.linspace(0, 1, 21), color=[dc[0], col[2]][j], label=k, lw=1.7)
    a.set(xlabel='Out-of-fold probability of eligibility', ylabel='Patients (%)', xlim=(0, 1))
    a.set_title('(A)    First-stage overlap', loc='left')
    a.legend(fontsize=8.3, loc='upper left' if tag in ['A', 'B'] else 'upper center')
    for j, k in enumerate(sch[1:], 1):
        q = h[(h.variable == 'Weight') & (h.scheme == k)]
        mask = q.n > 0
        b.stairs(q.proportion * 100, np.r_[q.lower, q.lower.iloc[-1] + 0.2], color=colors[j], ls=['', '-', (0, (5, 3)), (0, (2, 2))][j], lw=1.5)
    lim = int(np.ceil(np.log2(R['Diagnostics_show'].query('model==@tag').maximum.max()))) + 1
    b.set(xlim=(-1.5, lim), yscale='log', ylim=(0.008, 100), ylabel='Patients (%)', xlabel='Joint weight (log scale)')
    b.set_xticks(range(-1, lim), ['0.5'] + [str(2 ** j) for j in range(lim)], fontsize=8)
    b.set_title('(B)    Weight distribution', loc='left')
    z = R['Love'].query('model==@tag').pivot(index='feature', columns='scheme', values='SMD').abs()
    z = z.loc[z.max(axis=1).sort_values().index]
    for j, k in enumerate(sch):
        c.scatter(z[k], np.arange(len(z)) + (j - 1.5) * 0.145, color=colors[j], marker=marks[j], s=22, label=lab[j], lw=0.3)
    c.set_yticks(range(len(z)), [clinical(t) for t in z.index], fontsize=9)
    c.set_ylim(-0.58, len(z) - 0.35)
    c.set_xlim(-0.012, max(0.26, z.max().max() * 1.1))
    c.axvline(0.1, c=muted, ls='--', lw=0.9)
    c.axvline(0.2, c=muted, ls=':', lw=0.8)
    c.set_xlabel('Absolute standardized mean difference')
    c.set_title('(C)    Largest imbalances across all schemes', loc='left')
    grid(c, 'y')
    c.tick_params(axis='y', length=0)
    g.axis('off')
    g.set(xlim=(0, 1), ylim=(0, 1))
    for y, lw in [(0.91, 1.6), (0.711, 1.1), (0.025, 1.6)]:
        g.axhline(y, color='black', lw=lw)
    q = R['Diagnostics_show'].query('model==@tag')
    g.set_title('(D)    Balance and weight stability', loc='left', pad=0)
    for y, txt in enumerate([['Scheme', 'Max |SMD|', 'ESS', 'Max weight']] + [[lab[i], f'{r.max_smd:.3f}', f'{r.ESS:,.0f}', f'{r.maximum:.2f}'] for i, (_, r) in enumerate(q.iterrows())]):
        for i, (p, v) in enumerate(zip([0, 0.59, 0.758, 0.998], txt)):
            g.text(p, 0.79 - y * 0.166, v, ha='right' if i else 'left', size=8.8, c='black', weight='bold' if not y else 'normal')
    f.legend(*c.get_legend_handles_labels(), loc='center', bbox_to_anchor=(0.747, 0.05), ncol=2, fontsize=9)
    finish(f, figid + '_Weighting')

def subgroup():
    t = R['Subgroups']
    f, axs = plt.subplots(1, 2, figsize=(9.4, 4.5))
    f.subplots_adjust(wspace=0.87)
    for j, d in enumerate('me'):
        a = axs[j]
        title(a, j)
        logaxis(a, (0.38, 6.2), [0.5, 1, 2, 4, 6])
        a.set_ylim(5.6, -0.7)
        a.set_yticks(range(6), ['Age <65 years', 'Age ≥65 years', 'Female', 'Male', 'No atrial fibrillation', 'Atrial fibrillation'] if not j else [])
        a.text(1.04, 1.04, 'Interaction P', transform=a.transAxes, size=9, weight='bold')
        for i, r in get('Subgroups', d).iterrows():
            ci(a, i, r.OR, r.lo, r.hi, dc[j])
            if i % 2 == 0:
                a.text(1.12, i + 0.5, f'{r.interaction:.3f}', transform=a.get_yaxis_transform(), va='center')
            if i in [1, 3]:
                a.axhline(i + 0.5, c=grey, lw=0.8)
    finish(f, 'S7_Subgroups')

def extrafig():
    f, axs = plt.subplots(1, 2, figsize=(9.5, 4))
    for j, d in enumerate('me'):
        a = axs[j]
        title(a, j)
        q = get('Calibration', d)
        a.plot([0, 0.5], [0, 0.5], ls='--', c=muted, lw=1)
        for k, c, m in zip(['P0', 'P5', 'P6'], [muted, col[2], dc[1]], ['s', '^', 'o']):
            t = q[q.model == k]
            a.plot(t.predicted, t.observed, color=c, label=k, marker=m, ms=4)
        a.set(xlim=(0, 0.51), ylim=(0, 0.51), xlabel='Mean predicted risk', ylabel='Observed mortality')
        a.legend()
    f.tight_layout()
    finish(f, 'S8_Calibration')

def imputation():
    f, axs = plt.subplots(1, 2, figsize=(10, 4))
    for j, d in enumerate('me'):
        a = axs[j]
        title(a, j)
        t = R[d + '_MI_trace']
        v = R[d + '_MI_distribution'].groupby('covariate').missing.first().nlargest(4).index
        for k, key in enumerate(v):
            g = t[t.variable == key]
            s = g.groupby('step').avg.mean()
            a.plot(s.index, (s - s.mean()) / g.avg.std(), c=col[k], marker='o', ms=4, label=key)
        a.set(xlabel='PMM cycle', ylabel='Centered chain mean (SD units)', xticks=range(1, 9), ylim=(-0.8, 0.8))
        a.legend(ncol=2, fontsize=9)
        grid(a, 'y')
    f.tight_layout()
    finish(f, 'S9_Imputation')
if __name__ == '__main__':
    run({'S1': reclass, 'S2': distribution, 'S3': comps, 'S4': recover, 'S5': hospital, **{id: lambda tag=tag, id=id: weightfig(tag, id) for id, tag in zip(['S6a', 'S6b', 'S6c', 'S6d'], ['Legacy', 'Aligned', 'A', 'B'])}, 'S7': subgroup, 'S8': extrafig, 'S9': imputation})
