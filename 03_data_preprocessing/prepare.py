"""Construct first-pass measurements before documentation-time and validity checks."""

from stream import *
import pandas as pd, numpy as np, json

def table(d, k, names):
    return pd.read_csv(W / (d + k + '.gz'), names=names.split(), header=None)

def features(d):
    x = pd.read_csv(W / (d + 'base.csv'))
    a = table(d, 'lab', 'i t tag val')
    names = 'creat bun na cl bicarb hgb rdw plt wbc glu alb k mg phos lact'.split()
    for j, (l, u) in enumerate([(0.1, 40), (1, 350), (95, 200), (55, 165), (2, 60), (3, 24), (8, 40), (1, 2000), (0.1, 250), (10, 1400), (0.5, 7), (1.5, 10), (0.3, 10), (0.1, 20), (0.1, 40)]):
        z = a[(a.tag == j) & a.val.between(l, u)]
        x[names[j]] = z[z.t == z.groupby('i').t.transform('min')].groupby('i').val.median()

    def stats(frame, k, l, u):
        z = frame[frame[k].between(l, u)].copy()
        z['hrbin'] = z.t // 3600
        x[k] = z.groupby(['i', 'hrbin'])[k].median().groupby(level=0).median()
        x['early_' + k] = z[z.t < 21600].groupby('i')[k].median()

    def timeflag(df, key):
        v = df.groupby('i').t.min() / 3600
        x[key] = pd.concat([x[key], v], axis=1).min(axis=1)
    if d == 'm':
        c = table(d, 'chart', 'i t tag val nt')
        for j, k, l, u in [(220045, 'hr', 20, 250), (220210, 'rr', 4, 80), (220277, 'spo', 50, 100), (220052, 'art', 25, 200)]:
            stats(c[c.tag == j].rename(columns={'val': k}), k, l, u)
        cuff = c[c.tag.between(220179, 220181)].groupby(['i', 't', 'tag']).val.agg(['min', 'max'])
        bp = cuff[cuff['min'] == cuff['max']]['min'].unstack().dropna().reset_index()
        bp.columns = ['i', 't', 'sbp', 'dbp', 'map']
        temp = c[c.tag.isin([223761, 223762])].copy()
        temp['temp'] = np.where(temp.tag == 223761, (temp.val - 32) / 1.8, temp.val)
        stats(temp, 'temp', 28, 44)
        for j, k, l, u, fac in [(226512, 'weight', 25, 300, 1), (226531, 'weight2', 25, 300, 0.45359237), (226730, 'height', 120, 225, 1), (226707, 'height2', 120, 225, 2.54)]:
            z = c[(c.tag == j) & (c.val * fac).between(l, u)]
            x[k] = z.sort_values('t').groupby('i').val.first() * fac
        x['bmi'] = x.weight.fillna(x.weight2) / (x.height.fillna(x.height2) / 100) ** 2
        timeflag(c[(c.tag == 226732) & (c.nt == 1)], 'airway')
        timeflag(c[c.tag.isin([223849, 229314]) & (c.nt == 1) | c.tag.isin([224684, 224688, 220339]) & (c.val > 0)], 'vent')
        g = c[c.tag.isin([220739, 223900, 223901])].copy()
        v = g[g.val.between(1, g.tag.map({220739: 4, 223900: 5, 223901: 6})) & (g.val % 1 == 0)]
        z = v.groupby(['i', 't', 'tag']).val.agg(['min', 'max'])
        gs = z[z['min'] == z['max']]['min'].unstack().dropna()
        gcs = gs.sum(axis=1).rename('val').to_frame()
        gcs['nt'] = g[g.tag == 223900].groupby(['i', 't']).nt.max()
        gcs = gcs.reset_index()
        del c
    else:
        v = table(d, 'vital', 'i t hr rr spo art temp')
        for name, l, u in [('hr', 20, 250), ('rr', 4, 80), ('spo', 50, 100), ('art', 25, 200), ('temp', 28, 44)]:
            stats(v, name, l, u)
        bp = table(d, 'bp', 'i t sbp dbp map').dropna().drop_duplicates().drop_duplicates(['i', 't'], keep=False)
        g = table(d, 'nurse', 'i t tag val nt')
        gcs = g[g.tag == 1].copy()
        gcs['nt'] = gcs.set_index(['i', 't']).index.isin(g[g.tag == 2].set_index(['i', 't']).index).astype(int)
        del v
    bp = bp[bp.sbp.between(40, 270) & bp.dbp.between(15, 160) & bp['map'].between(25, 200) & (bp.dbp < bp.sbp) & bp['map'].between(bp.dbp, bp.sbp)]
    for k in ['map', 'sbp']:
        stats(bp, k, 25, 270)
    x['map'] = x['map'].fillna(x.art)
    x['early_map'] = x.early_map.fillna(x.early_art)
    x['los'] = x.los.where(x.los >= 1)
    x['bmi'] = x.bmi.where(x.bmi.between(10, 90))
    x['venttime'] = x[['airway', 'vent']].min(axis=1)
    for k in ['sed', 'pressor', 'venttime', 'airway']:
        x[k + 'bin'] = x[k].notna().astype(int)
    x['ntflag'] = gcs.groupby('i').nt.max().reindex(x.index).fillna(0)
    print(d, 'records', len(gcs), 'NT', gcs.nt.sum(), 'NT stays', x.ntflag.sum(), flush=True)

    def feat(g, p):
        g = g.copy()
        g['h'] = g.t // 3600
        a = g.groupby(['i', 'h']).val.median().reset_index()
        z = a.groupby('i')
        for j, w in [('first', z.val.first()), ('last', z.val.last()), ('minimum', z.val.min()), ('maximum', z.val.max()), ('fh', z.h.min()), ('lh', z.h.max()), ('hours', z.h.size())]:
            x[p + j] = w
        x[p + 'span'] = x[p + 'lh'] - x[p + 'fh']
        x[p + 'eligible'] = (x[p + 'hours'] >= 3) & (x[p + 'span'] >= 12)
        x[p + 'grp'] = ((x[p + 'first'] < 15).astype(int) + 2 * (x[p + 'last'] < 15).astype(int)).where(x[p + 'eligible'], -1)
    feat(gcs, '')
    feat(gcs[gcs.nt == 0], 'valid_')
    x['drop_time'] = gcs[gcs.val < 15].groupby('i').t.min() / 3600
    x['last_time'] = gcs.groupby('i').t.max() / 3600
    x['hours'] = x.hours.fillna(0)
    x['clean'] = x.brain + x.arrest == 0
    x['airfree'] = x.venttimebin + x.sedbin + x.ntflag == 0
    x['window'] = (x.fh < 6) & (x.lh >= 18)
    x['old'] = (x.age >= 65).astype(int)
    x['event'] = np.where(x.time > 28, 0, np.where(x.expired, 1, 2))
    x['exitday'] = x.time.clip(upper=28)
    assert (x.death == (x.event == 1)).all()
    a = x[x.eligible].copy()
    print(d, x.shape, a.groupby('grp').death.agg(['size', 'sum']), flush=True)
    print(a[['map', 'hr', 'rr', 'spo', 'bmi', 'creat', 'bun', 'na', 'k', 'hgb', 'plt', 'wbc', 'glu', 'lact', 'alb', 'male']].isna().mean().round(3).to_dict(), flush=True)
    print(a[['htn', 'dm', 'af', 'ckd', 'cad', 'stroke', 'copd', 'postop', 'cardiac', 'hfprior', 'venttimebin', 'sedbin', 'ntflag']].mean().round(3).to_dict())
    x.to_csv(W / (d + 'ready.csv.gz'), index=False)
if __name__ == '__main__':
    features(sys.argv[1])
