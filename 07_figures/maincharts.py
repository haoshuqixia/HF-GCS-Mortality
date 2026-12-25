"""Draw the selection diagram, initial-score risk strata and sensitivity forest."""

from plots import *
from selection import sections, expanded
from matplotlib.patches import Polygon

def emit(f, n):
    f.canvas.draw()
    for ext in ['png', 'pdf', 'svg']:
        f.savefig(F / (n + '.' + ext), dpi=600, facecolor='white')
    im = Image.open(F / (n + '.png')).convert('RGB')
    im.save(F / (n + '.png'), dpi=(600, 600))
    im.save(F / (n + '.tiff'), compression='tiff_lzw', dpi=(600, 600))
    plt.close(f)

def one():
    """Draw the two selection branches from consecutive cohort counts."""
    u = R['Flow'].copy()
    u['Cohort'] = u.pop('db').map(names)
    u = u[['Cohort', 'stage', 'step', 'n', 'removed', 'deaths']]
    save(u, 'F1_Selection', I)
    f = plt.figure(figsize=(WIDTH, WIDTH * 0.971))
    ax = f.add_axes([0, 0, 1, 1])
    ax.set(xlim=(0, 1000), ylim=(971, 0))
    ax.axis('off')

    def text(x, y, value, pt=18, bold=False, ha='left'):
        ax.text(x + offset, y, value, fontsize=max(8.1, pt * 0.51), fontweight='bold' if bold else 'normal', ha=ha, va='baseline', color='k')

    def line(x, y, x1, y1):
        ax.plot([x + offset, x1 + offset], [y, y1], lw=2, color='k', solid_capstyle='butt')

    def arrow(points):
        ax.add_patch(Polygon([(x + offset, y) for x, y in points], fc='k', ec='k', lw=0.7))
    for j, d in enumerate('me'):
        offset = j * 510
        z = u[u.Cohort == names[d]].sort_values('stage')
        n = z.n.astype(int).to_list()
        drop = z.removed.astype(int).to_list()
        assert len(n) == 9 and drop[1:] == [a - b for a, b in zip(n, n[1:])]
        text(10, 29, 'AB'[j], 23, True)
        text(43, 29, names[d], 22, True)
        ax.add_patch(Rectangle((offset+10,45),470,97,lw=2,ec='k',fc='white'))
        for start,end,mid,height in [(142,348,248.5,175),(427,548,491,94),(627,740,687,67)]:
            line(45,start,45,end)
            arrow([(40.3,end-4),(49.7,end-4),(45,end+6.5)])
            line(45,mid,86,mid)
            arrow([(82,mid-4.7),(82,mid+4.7),(92.5,mid)])
            ax.add_patch(Rectangle((offset+93,mid-height/2),387,height,lw=2,ec='k',fc='white'))
            ax.add_patch(Rectangle((offset+10,end+7),470,72,lw=2,ec='k',fc='white'))
        for y, label in [(73, 'First ICU stay per hospitalization'), (98, 'with documented heart failure'), (383, 'Patients at the 24-hour landmark'), (583, 'Descriptive cohort with eligible GCS data'), (775, 'Complete cases for primary analysis')]:
            text(245, y, label, 20, False, 'center')
        for y, i in [(125, 0), (410, 5), (610, 7), (802, 8)]:
            text(245, y, f'(n = {n[i]:,})', 19, False, 'center')
        for y, i, labels in [(187, 1, ['Age <18 years or unknown', 'Missing outcome or identifiers', 'Death or ICU discharge by 24 h', 'Additional eligible ICU stays', 'Landmark criteria not met']), (470, 6, ['Valid GCS in <3 hourly bins', 'First-to-last bin difference <12'])]:
            text(107, y, f'Excluded (n = {sum(drop[i:i + len(labels)]):,})', 18.5, True)
            for k, label in enumerate(labels):
                text(107, y + 27 * (k + 1), label)
                text(465, y + 27 * (k + 1), f'{drop[i + k]:,}', ha='right')
        text(107, 680.5, 'Excluded for missing covariate data')
        text(107, 704.5, f'(n = {drop[8]:,})')
    offset = 0
    text(10, 866, 'C', 23, True)
    text(43, 866, 'Study timeline', 22, True)
    text(205, 866, '(not to scale)')
    text(224, 908, 'GCS assessment [0, 24 h)', 19, ha='center')
    text(679, 908, 'In-hospital death (24 h, day 28]', 19, ha='center')
    line(65, 925, 950, 925)
    for x in [65, 391, 950]:
        line(x, 917, x, 933)
    text(10, 956, 'ICU admission')
    text(391, 956, '24-hour landmark', ha='center')
    text(990, 956, 'Day 28', ha='right')
    emit(f, 'F1_BW_Timeline')

def five():
    f = plt.figure(figsize=(WIDTH, 4.62))
    ax = f.add_axes([0.104, 0.238, 0.88, 0.657])
    ax.set(xlim=(-0.5, 3.5), ylim=(0, 33))
    ax.set_yticks(range(0, 31, 5))
    ax.set_ylabel('Standardized 28-day in-hospital mortality (%)', fontsize=9)
    ax.grid(axis='y', lw=0.6, color=grey)
    ax.set_axisbelow(True)
    ax.spines[['left', 'bottom']].set_linewidth(2)
    for j, d in enumerate('me'):
        q = get('Risk15', d)
        x = q.grp + (j - 0.5) * 0.387
        v = q.risk * 100
        ax.bar(x, v, width=0.343, color=dc[j], label=names[d], zorder=3)
        for a, b, r in zip(x, v, q.itertuples()):
            ax.vlines(a, r.low * 100, r.high * 100, color=ink, lw=2, zorder=4)
            for y in [r.low, r.high]:
                ax.hlines(y * 100, a - 0.055, a + 0.055, color=ink, lw=2, zorder=5)
            ax.text(a, r.high * 100 + 1, f'{b:.2f}%', ha='center', fontsize=8.8, color=dc[j], weight='bold')
            ax.text(a, 0.92, f'n = {r.n:,}', color='white', ha='center', fontsize=8.2)
    ax.set_xticks(range(4), ['G1\nAll hourly scores 15', 'G2\nInterim decline,\nlast score 15', 'G3\nLast score >13\nand <15', 'G4\nLast score ≤13'])
    ax.tick_params(labelsize=9)
    ax.tick_params(axis='x', length=0, pad=8)
    ax.legend(loc='lower center', bbox_to_anchor=(0.5, 1.018), ncol=2, fontsize=9.5)
    save(R['Risk15'], 'F5_initial15', I)
    emit(f, 'F5_Initial15')

def six():
    f = plt.figure(figsize=(WIDTH, 6.38))
    z = expanded(R)
    save(z, 'F6_Sensitivity', I)

    def lab(x, y, t, sz=8.55, b=False, ha='left', color=ink):
        f.text(x, y, t, fontsize=sz, ha=ha, va='center', color=color, weight='bold' if b else 'normal')
    y = 0.902
    pos = {}
    heads = []
    for sec, items in sections:
        heads.append(y)
        lab(0.008, y, sec, 9.15, True)
        y -= 0.041
        for k, name in items:
            pos[name] = y
            lab(0.022, y, name, 8.55, k == 'M2')
            y -= 0.04
        y -= 0.004
    lab(0.008, 0.965, 'Analysis', 10, True)
    for j, d in enumerate('me'):
        x = 0.328 + 0.337 * j
        w = 0.165
        num = x + 0.18
        lab(x + 0.16, 0.967, '(' + 'AB'[j] + ')   ' + names[d], 10.3, True, 'center', dc[j])
        ax = f.add_axes([x, 0.061, w, 0.87])
        ax.set_xscale('log')
        ax.set(xlim=(0.73, 4.45), ylim=(0.061, 0.931))
        ax.set_xticks([1, 2, 4], ['1', '2', '4'])
        ax.xaxis.set_minor_locator(NullLocator())
        ax.tick_params(axis='x', labelsize=8.6, pad=3)
        ax.set_yticks([])
        ax.spines['left'].set_visible(False)
        ax.spines['bottom'].set_linewidth(2)
        ax.axvline(1, ls=(0, (3, 2.5)), color='#a4b4c0', lw=2, zorder=1)
        lab(x + w / 2, 0.012, 'Odds ratio', 8.55, False, 'center')
        lab(num + 0.069, 0.907, 'OR (95% CI)', 8.55, True, 'center')
        for r in z[z.db == d].itertuples():
            yp = pos[r.label]
            if pd.isna(r.OR):
                lab(num + 0.069, yp, 'Not applicable', 8.15, False, 'center', muted)
                continue
            assert 0.73 < r.lo <= r.OR <= r.hi < 4.45
            ax.plot([r.lo, r.hi], [yp, yp], lw=2, color=dc[j], solid_capstyle='round')
            ax.plot(r.OR, yp, 'os'[j], ms=5.6 if r.analysis == 'M2' else 4.8, color=dc[j])
            lab(num + 0.069, yp, f'{r.OR:.2f} ({r.lo:.2f}–{r.hi:.2f})', 8.35, r.analysis == 'M2', 'center')
    for yp in heads:
        f.add_artist(Line2D([0.008, 0.988], [yp + 0.021, yp + 0.021], transform=f.transFigure, color=grey, lw=1.2, zorder=3))
    emit(f, 'F6_Sensitivity')
if __name__ == '__main__':
    one()
    five()
    six()
