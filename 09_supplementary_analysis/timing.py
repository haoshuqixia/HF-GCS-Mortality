"""Reconstruct timestamp distributions, assess boundaries and check competing events."""

from display import *
from scipy.stats import chi2
R = master()
src = root / 'cohort/04_Derived_Data'

def scores(d):
    t = pd.read_csv(src / ('chart.csv.gz' if d == 'm' else 'nurse.csv.gz'), names=('i t st tag txt value warn' if d == 'm' else 'i t st tag txt').split(), keep_default_na=False, dtype={'txt': str}, low_memory=False)
    t = t.loc[(t.t >= 0) & (t.t < 86400) & (t.st >= 0) & (t.st < 86400)].copy()
    if d == 'm':
        caps = {220739: 4, 223900: 5, 223901: 6}
        t = t[t.tag.isin(caps) & (t.warn != 1)].copy()
        t['nt'] = t.txt.str.contains('ET/|trach|intubat|endotracheal|ett|unable|not testable|1T', case=False)
        invalid = t[t.nt].set_index(['i', 't']).index
        t['value'] = pd.to_numeric(t.value, errors='coerce')
        z = t[t.value.mod(1).eq(0) & t.value.between(1, t.tag.map(caps))]
        p = z.pivot_table(index=['i', 't'], columns='tag', values='value', aggfunc=['min', 'max']).dropna()
        p = p[~p.index.isin(invalid) & p['min'].eq(p['max']).all(axis=1)]
        s = p['min'].sum(axis=1)
    else:
        assert (t.t % 60 == 0).all()
        t = t[t.tag.eq('GCS Total')].copy()
        t['score'] = pd.to_numeric(t.txt, errors='coerce')
        z = t[t.score.isin(range(3, 16))].groupby(['i', 't']).score.agg(['min', 'max'])
        s = z.loc[z['min'] == z['max'], 'min']
    return s.rename('score').reset_index().sort_values(['i', 't'])

def run():
    rows = []
    bounds = []
    cause = []
    cif = []
    out = []
    for d in 'me':
        x = pd.read_pickle(src / (d + '.pkl'))
        rec = scores(d)
        hourly = rec.groupby(['i', rec.t // 3600]).score.median().reset_index()
        hr = hourly.groupby('i').agg(first=('score', 'first'), last=('score', 'last'), minimum=('score', 'min'), fh=('t', 'min'), lh=('t', 'max'), hours=('t', 'size')).reindex(x.index)
        a = rec.groupby('i').t.agg(['min', 'max']).reindex(x.index)
        land = (x.admit < 24) & (x.dis > 24) & (x.out > 24) & (x.dead.isna() | (x.dead > 24)) & (x.expired.eq(1) == x.dead.notna())
        valid = (hr.hours >= 3) & (hr.lh - hr.fh >= 12) & land
        cc = valid & x['age male ed postop af htn dm ckd cad stroke copd dementia hr map rr spo creat bun na k hgb plt wbc glu'.split()].notna().all(axis=1)
        grp = (hr['first'] < 15) * 1 + 2 * (hr['last'] < 15)
        assert land.eq(x.land).all() and valid.eq(x.eligible).all() and cc.eq(x.cc).all()
        assert (grp[valid] == x.grp[valid]).all()
        for k in hr:
            np.testing.assert_equal(hr.loc[valid, k].values, x.loc[valid, k].values)
        four = np.select([hr.minimum == 15, hr['last'] == 15, hr['last'] > 13], [0, 1, 2], 3)
        assert (four[valid] == x.four[valid]).all()
        for t, u in [('min', 'firstt'), ('max', 'lastt')]:
            np.testing.assert_allclose(a.loc[valid, t], x.loc[valid, u] * 3600, rtol=0, atol=1e-07)
        eventtime = x.dead.fillna(x.dis)
        death = x.dead.gt(24) & x.dead.le(672)
        assert death[land].eq(x.loc[land, 'death']).all()
        rawflow = json.loads((src / f'V1/code/.work/{d}flow.json').read_text())
        masks = [land, land & (hr.hours >= 3), valid, cc]
        flow = R['Flow'].query('db==@d')
        assert rawflow + [int(mask.sum()) for mask in masks] == flow.n.tolist()
        assert [int(death[m].sum()) for m in masks] == flow.deaths.dropna().tolist()
        for tag, mask in [('Eligible', valid), ('Complete', cc)]:
            for k in [-1, 0, 1, 2, 3]:
                sub = mask if k < 0 else mask & (grp == k)
                u = a[sub]
                n = len(u)
                g = 'Overall' if k < 0 else 'ABCD'[k]
                row = {'db': d, 'cohort': tag, 'group': g, 'N': n}
                for f, v in [('first', u['min']), ('gap', 86400 - u['max']), ('span', u['max'] - u['min'])]:
                    for suf, val in zip(['q1', 'median', 'q3'], np.quantile(v / 3600, [0.25, 0.5, 0.75], method='linear')):
                        row[f + '_' + suf] = val
                for h in [2, 4, 6]:
                    cut = 86400 - 3600 * h
                    hit = int((u['max'] >= cut).sum())
                    assert hit == rec.loc[(rec.t >= cut) & rec.i.isin(u.index), 'i'].nunique()
                    row['n' + str(h)] = hit
                    row['pct' + str(h)] = 100 * hit / n
                rows.append(row)
                bounds.append(dict(db=d, cohort=tag, group=g, N=n, at_zero=(u['min'] == 0).sum(), at22=(u['max'] == 79200).sum(), at20=(u['max'] == 72000).sum(), at18=(u['max'] == 64800).sum(), at24=(u['max'] == 86400).sum(), span_under12=(u['max'] - u['min'] < 43200).sum()))
                out.append(dict(db=d, cohort=tag, group=g, N=n, deaths=int(death[sub].sum()), rate=100 * death[sub].mean()))
                if k < 0:
                    continue
                z = R['Outcomes'].query('db==@d and cohort==@tag and grp==@k').iloc[0]
                assert z.n == n and z.death == death[sub].sum() and np.isclose(z.rate, death[sub].mean())
                if tag == 'Eligible':
                    times = x.loc[sub, 'exitday']
                    ev = x.loc[sub, 'event']
                    assert ev.eq(1).eq(death[sub]).all()
                    tab = pd.crosstab(times, ev).reindex(columns=[0, 1, 2], fill_value=0)
                    t = tab.reindex(np.unique(np.r_[tab.index, [1, 4, 7, 10, 14, 18, 21, 24, 28]]), fill_value=0)
                    risk = n - t.sum(axis=1).cumsum().shift(fill_value=0)
                    surv = (1 - t[[1, 2]].sum(axis=1) / risk).cumprod()
                    aj = (surv.shift(fill_value=1) * t[1] / risk).cumsum()
                    ref = R['CIF'].query('db==@d and grp==@k')
                    np.testing.assert_allclose(np.c_[t.index, risk, aj, surv], ref[['day', 'at_risk', 'death', 'surv']], rtol=0, atol=5.1e-11)
                    gray = R['Gray'].query('db==@d').iloc[0]
                    assert np.isclose(chi2.sf(gray.chi2, gray.df), gray.p, rtol=1e-08, atol=0)
                    cif.append(dict(db=d, group=g, rows=len(ref), N=n, deaths=z.death, AJ28=aj.iloc[-1], Gray_p=gray.p))
        lag = x.out - eventtime
        lost = cc & ((lag > 1 + 1e-07) | x.los.isna())
        assert lost.sum() == R['Timing_summary'].query("db==@d and set=='Excluded'").iloc[0].n
        for name, q in [('All excluded', lost), ('Target death', lost & death), ('Death after day 28', lost & ~death & x.expired.eq(1)), ('Live discharge', lost & x.expired.eq(0)), ('All retained', cc & ~lost)]:
            a1 = lag[q]
            cause.append(dict(db=d, category=name, N=q.sum(), events=death[q].sum(), LOS_missing=x.los[q].isna().sum(), q1=a1.quantile(0.25), median=a1.median(), q3=a1.quantile(0.75), h1to3=a1.between(1, 3, inclusive='right').sum(), h3to6=a1.between(3, 6, inclusive='right').sum(), h6to24=a1.between(6, 24, inclusive='right').sum(), above24=(a1 > 24).sum(), death_equals_discharge=(x.dead[q] == x.dis[q]).sum()))
    for z, n in [(rows, 'S16_timestamps'), (bounds, 'Boundary_audit'), (cause, 'Exclusion_causes'), (cif, 'AJ_check'), (out, 'Outcome_check')]:
        save(z, n, B)
    print(pd.DataFrame(cause).to_string(index=False))
    print(pd.DataFrame(rows).query("group=='Overall'").round(3).to_string(index=False))
if __name__ == '__main__':
    run()
