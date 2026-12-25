"""Validate component triples and total scores, then classify hourly medians."""

from common import *
from estimate import main

def gcs(x, g):
    y = x.copy()
    g = g.sort_values(['i', 't']).copy()
    assert g.val.between(3, 15).all() and (g.val % 1 == 0).all()
    g['h'] = g.t // 3600
    a = g.groupby(['i', 'h']).val.median().reset_index()
    z = a.groupby('i')
    u = g.groupby('i')
    for k, w in [('first', z.val.first()), ('last', z.val.last()), ('minimum', z.val.min()), ('maximum', z.val.max()), ('fh', z.h.min()), ('lh', z.h.max()), ('hours', z.h.size()), ('rfirst', u.val.first()), ('rlast', u.val.last()), ('rmin', u.val.min()), ('Nraw', u.size()), ('firstt', u.t.min() / 3600), ('lastt', u.t.max() / 3600), ('mint', g[g.val == u.val.transform('min')].groupby('i').t.min() / 3600), ('drop_time', g[g.val < 15].groupby('i').t.min() / 3600), ('half', a[a.val % 1 != 0].groupby('i').size())]:
        y[k] = w
    for k in ['eye', 'verbal', 'motor']:
        if k in g:
            y[k + '0'] = u[k].first()
            y[k + '1'] = u[k].last()
    y['span'] = y.lh - y.fh
    y['rspan'] = y.lastt - y.firstt
    y['opp'] = y.lastt - y.mint
    y['qual'] = (y.hours >= 3) & (y.span >= 12)
    y['eligible'] = y.qual & y.land
    y['grp'] = ((y['first'] < 15).astype(int) + 2 * (y['last'] < 15).astype(int)).where(y.eligible, -1)
    y['rgrp'] = ((y.rfirst < 15).astype(int) + 2 * (y.rlast < 15).astype(int)).where(y.eligible, -1)
    y['window'] = (y.fh < 6) & (y.lh >= 18)
    y['cc'] = y.eligible & y[main].notna().all(axis=1)
    y['nosup'] = y.airfree & (y.nmb == 0) & y.sed2.isna() & (y.ventproc == 0)
    y['pre'] = ~(y[['venttime', 'sed', 'sed2', 'nttime', 'procstart']].min(axis=1) <= y.drop_time.fillna(y.lastt))
    y['four'] = np.select([y.minimum == 15, y['last'] == 15, y['last'] > 13], [0, 1, 2], 3)
    return y

def build(d):
    x = raw(d).join(pd.read_pickle(D / (d + 'meta.pkl'))).copy()
    x['land'] = (x.admit < 24) & (x.dis > 24) & (x.out > 24) & (x.dead.isna() | (x.dead > 24)) & ((x.expired == 1) == x.dead.notna())
    x['procstart'] = np.nan
    x['nttime'] = np.nan
    if d == 'e':
        x['sed2'] = x.sed
    x['origcc'] = x.eligible & x[main].notna().all(axis=1)
    x['origgrp'] = x.grp
    x['origelig'] = x.eligible
    for col in ['rr', 'bmi', 'temp']:
        x['old_' + col] = x[col]
    c = pd.read_csv(D / ('chart.csv.gz' if d == 'm' else 'nurse.csv.gz'), names=('i t st tag txt val warn' if d == 'm' else 'i t st tag txt').split(), dtype={'txt': str}, keep_default_na=False, low_memory=False)
    c['val'] = pd.to_numeric(c.val if d == 'm' else c.txt, errors='coerce')
    ok = c.t.between(0, 86399) & c.st.between(0, 86399)
    if d == 'm':
        ok &= c.warn != 1
    a = c[ok].copy()
    tags = {220739: 4, 223900: 5, 223901: 6} if d == 'm' else {'Eyes': 4, 'Verbal': 5, 'Motor': 6}
    g = a[a.tag.isin(tags)].copy()
    g['nt'] = g.txt.str.contains('ET/|trach|intubat|endotracheal|ett|unable|not testable|1T', case=False)
    if d == 'm':
        save(g.groupby(['tag', 'txt', 'val', 'nt'], dropna=False).agg(Rows=('i', 'size'), Patients=('i', 'nunique')).reset_index(), 'M_GCS_codes')
    z = g[g.val.between(1, g.tag.map(tags)) & (g.val % 1 == 0)]
    v = z.groupby(['i', 't', 'tag']).val.agg(['min', 'max', 'size'])
    vs = v[v['min'] == v['max']]['min'].unstack().reindex(columns=list(tags)).dropna()
    vs.columns = ['eye', 'verbal', 'motor']
    vs['val'] = vs.sum(axis=1)
    vs['nt'] = g.groupby(['i', 't']).nt.max()
    vs = vs.reset_index()
    u = c[c.tag.isin(list(tags) if d == 'm' else ['GCS Total'])]
    delay = (u.st - u.t) / 60
    qa = dict(db=d, at0=(u.t == 0).sum(), at24=(u.t == 86400).sum(), stored_late=((u.st >= 86400) & u.t.between(0, 86399)).sum(), entry_before_chart=(delay < 0).sum(), median_delay_min=delay[u.st >= 0].median(), p95_delay_min=delay[u.st >= 0].quantile(0.95), component_duplicates=(v['size'] - 1).sum(), component_conflicts=(v['min'] != v['max']).sum(), component_times=len(g[['i', 't']].drop_duplicates()), triples=len(vs), NT_rows=g.nt.sum(), invalid_component_numeric=len(g) - len(z))
    if d == 'm':
        more = read('other', D)
        ht = more[more.tag == 'ht'].sort_values('t').groupby('i').val.last()
        x.loc[more[more.tag == 'nmb'].i.unique(), 'nmb'] = 1
        x['sed2'] = pd.concat([x.sed2, more[more.tag == 'sed2'].groupby('i').t.min() / 3600], axis=1).min(axis=1)
        x['procstart'] = read('ventproc', D).groupby('i').t.min() / 3600
        htwt = []
        for j, scale, l, h in [(226730, 1, 120, 225), (226707, 2.54, 120, 225), (226512, 1, 25, 300), (226531, 0.45359237, 25, 300), (224639, 1, 25, 300)]:
            b = c[(c.tag == j) & (c.warn != 1) & (c.t >= (-60 if j != 224639 else 0)) & (c.t < 86400) & c.st.between(0, 86399) & (c.val * scale).between(l, h)]
            htwt.append(dict(Item=j, Patients=b.i.nunique(), Before_ICU=b[b.t < 0].i.nunique(), Within_window=b[b.t >= 0].i.nunique()))
            x['a' + str(j)] = b.sort_values(['t', 'st']).groupby('i').val.first() * scale
        save(htwt, 'M_height_weight')
        height = x.a226730.fillna(x.a226707).fillna(x.htprior).fillna(ht)
        wt = x.a226512.fillna(x.a226531).fillna(x.a224639)
        x['bmi'] = wt / (height / 100) ** 2
        x['bmi'] = x.bmi.where(x.bmi.between(10, 90))
        x['nttime'] = g[g.nt].groupby('i').t.min() / 3600
        ga = vs
        gb = vs[~vs.nt]
        qa.update(NT_sets=int(vs.nt.sum()), NT_patients=vs[vs.nt].i.nunique())
        a[a.tag.isin([223835, 223849, 229314, 226732])].to_pickle(D / 'resp.pkl')
    else:
        for k, tags2, l, h in [('rr', ['Respiratory Rate'], 4, 80), ('temp', ['Temperature (C)', 'Temperature (F)'], 28, 44)]:
            b = a[a.tag.isin(tags2)].copy()
            b.loc[b.tag == 'Temperature (F)', 'val'] = (b.val - 32) / 1.8
            b = b[b.val.between(l, h)].groupby(['i', 't']).val.median().reset_index()
            x[k] = x[k].fillna(b.groupby(['i', b.t // 3600]).val.median().groupby(level=0).median())
            x['early_' + k] = x['early_' + k].fillna(b[b.t < 21600].groupby('i').val.median())
        b = a[a.tag == 'GCS Total']
        ga = b[b.val.between(3, 15) & (b.val % 1 == 0)].copy()
        t = ga.groupby(['i', 't']).val.agg(['min', 'max', 'size'])
        gb = t[t['min'] == t['max']]['min'].rename('val').reset_index()
        mm = gb.merge(vs, on=['i', 't'], validate='1:1')
        qa.update(total_conflicts=(t['min'] != t['max']).sum(), total_duplicates=(t['size'] - 1).sum(), medication=b.txt.str.contains('medication', case=False).sum(), matched=len(mm), agree=(mm.val_x == mm.val_y).sum())
        link = gcs(x, mm[mm.val_x == mm.val_y].rename(columns={'val_x': 'val'}))
        link.to_pickle(D / 'eL.pkl')
        x['linked'] = link.eligible
        x['tripqual'] = gcs(x, vs).eligible
    A = gcs(x, ga)
    B = gcs(x, gb)
    print(d, qa, flush=True)
    for y in [A, B]:
        print(y[y.eligible].groupby('grp').death.agg(['size', 'sum']), y.cc.sum(), y[y.cc].death.sum(), flush=True)
    print('diff', sum(A.qual != x.eligible), sum((A.grp != x.grp) & x.land), flush=True)
    assert (A.qual == x.eligible).all() and ((A.grp == x.grp) | ~x.land).all()
    if d == 'm':
        assert (B.qual == x.valid_eligible).all() and ((B.grp == x.valid_grp) | ~x.land).all()
    qa.update(records_A=len(ga), records_B=len(gb), eligible_A=A.qual.sum(), eligible_B=B.qual.sum(), V1_flagged=x[x.eligible].ntflag.sum(), lost=sum(A.qual & ~B.qual), changed=sum(A.qual & B.qual & ((A['first'] < 15) != (B['first'] < 15)) | A.qual & B.qual & ((A['last'] < 15) != (B['last'] < 15))), linked_eligible=x.linked.sum() if d == 'e' else None)
    save([qa], d + '_record_audit')
    for nm, y in [('A', A), ('', B)]:
        y.to_pickle(D / (d + nm + '.pkl'))
    save([dict(db=d, var=k, cohort=label, n=len(s), missing=s[k].isna().sum(), pct=100 * s[k].isna().mean()) for label, s in [('V1', raw(d).query('eligible')), ('Refill on V1', x[x.eligible]), ('V2', B[B.eligible])] for k in main + ['temp', 'bmi', 'lact', 'alb', 'phos', 'mg', 'bicarb', 'rdw', 'cl']], 'missing_' + d)
if __name__ == '__main__':
    build(sys.argv[1])
