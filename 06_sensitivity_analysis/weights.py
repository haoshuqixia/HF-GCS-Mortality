"""Evaluate facility coverage and the original two-stage selection procedure."""

from model import *
from sklearn.model_selection import StratifiedKFold
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
f = frame('e')
x = f[f.land].copy()
x['complete'] = x[main].notna().all(axis=1)
x['miss'] = x[main].isna().mean(axis=1)
s = x.groupby('site').agg(candidate=('age', 'size'), qualifying=('eligible', 'sum'), complete=('cc', 'sum'), events=('death', 'sum'), missing_fraction=('miss', 'mean'), any_GCS=('Nraw', 'count'))
s['coverage'] = s.qualifying / s.candidate
s['missing_eligible'] = 1 - s.complete / s.qualifying.replace(0, np.nan)
s['eligible_deaths'] = x[x.eligible].groupby('site').death.sum().reindex(s.index, fill_value=0)
s['cc_deaths'] = x[x.cc].groupby('site').death.sum().reindex(s.index, fill_value=0)
for k in main:
    s[k + '_missing'] = x[k].isna().groupby(x.site).mean()
save(s.reset_index(drop=True).rename_axis('Site_sequence').reset_index(), 'Hospitals')
aa = []
for m in [1, 20]:
    for h in [0, 50, 70, 80, 90]:
        t = s[(s.candidate >= m) & (s.coverage >= h / 100)]
        q = x[x.cc & x.site.isin(t.index)]
        tag = 'Coverage ' + str(h) + ' min ' + str(m)
        z = calc(q, 'e', tag, force=True)
        r = dict(minimum=m, threshold=h, sites=len(t), analyzable=q.site.nunique(), candidate=t.candidate.sum(), qualifying=t.qualifying.sum(), CC=len(q), events=q.death.sum(), effective_sites=len(q) ** 2 / (q.site.value_counts() ** 2).sum(), mode=z[1]['mode'], unstable=z[1]['sparse'])
        for j in range(4):
            r['n' + 'ABCD'[j]] = (q.grp == j).sum()
            r['d' + 'ABCD'[j]] = q[q.grp == j].death.sum()
        aa.append(r)
save(aa, 'Coverage')
diagw = []
bal = []
dist = []
models2 = []

def summary(y, k, label):
    q = np.asarray(y)
    diagw.append(dict(stage=k, kind=label, n=len(q), avg=q.mean(), sd=q.std(), minimum=q.min(), maximum=q.max(), **dict(zip('P1 P5 P50 P95 P99'.split(), np.percentile(q, [1, 5, 50, 95, 99]))), over5=(q > 5).mean(), over10=(q > 10).mean(), below005=(q < 0.05).mean(), ESS=q.sum() ** 2 / (q @ q) if 'p(' not in label else None))

def estimate(y, response, stage):
    a = y[fixed].copy()
    p = pd.Series(index=y.index, dtype=float)
    for f, (i, j) in enumerate(StratifiedKFold(5, shuffle=True, random_state=20261223).split(a, y[response])):
        b = y.iloc[i]
        r = b.groupby('site')[response].agg(['sum', 'count'])
        rate = b[response].mean()
        u = a.copy()
        u['site_rate'] = (y.site.map(r['sum']).fillna(0) + 5 * rate) / (y.site.map(r['count']).fillna(0) + 5)
        u.loc[b.index, 'site_rate'] = (b.site.map(r['sum']) - b[response].astype(int) + 5 * rate) / (b.site.map(r['count']) - 1 + 5)
        pipe = make_pipeline(SimpleImputer(strategy='median', add_indicator=True), StandardScaler(), LogisticRegression(C=0.1, max_iter=1000, tol=1e-08))
        pipe.fit(u.iloc[i], b[response])
        p.iloc[j] = pipe.predict_proba(u.iloc[j])[:, 1]
        models2.append(dict(stage=stage, fold=f + 1, train=len(i), test=len(j), iterations=pipe[-1].n_iter_[0]))
    for tag, z in [('all', p), ('in', p[y[response]]), ('out', p[~y[response]])]:
        summary(z, stage, 'p(' + tag + ')')
    return y[response].mean() / p
for key in ['sed', 'pressor', 'venttime']:
    x['early_' + key] = (x[key] < 6).astype(int)
for j, k in [(0, 'creat'), (1, 'bun'), (6, 'hgb'), (8, 'wbc')]:
    a = pd.read_csv(old / 'elab.gz', names=['i', 't', 'tag', 'val'])
    a = a[(a.tag == j) & (a.t < 21600) & (a.val > 0)]
    x['early_' + k] = a.sort_values('t').groupby('i').val.first()
x = pd.concat([x, pd.get_dummies(x[['unit', 'origin', 'hospfrom', 'size', 'teaching', 'region']], dtype=float)], axis=1)
fixed = basic + ['ed', 'postop'] + ['early_' + k for k in vitals + ['sed', 'pressor', 'venttime', 'creat', 'bun', 'hgb', 'wbc']] + [k for k in x if k.startswith(('unit_', 'origin_', 'hospfrom_', 'size_', 'teaching_', 'region_'))]
t1 = x[x.site.isin(s[s.qualifying > 0].index)]
a = t1[t1.eligible]
t2 = a[a.site.isin(s[s.complete > 0].index)]
t12 = t1[t1.site.isin(t2.site)]
c = t2[t2.cc]
w1 = estimate(t1, 'eligible', 'S1')
w2 = estimate(t2, 'cc', 'S2')
for label, target, y, w in [('S1', t1, med(a), w1), ('S1 CC', t12, c, w1), ('S2', t2, c, w2), ('Joint', t12, c, w1 * w2)]:
    w = w.loc[y.index].to_numpy()
    assert np.isfinite(w).all()
    Z = target[fixed].copy()
    Z = pd.concat([Z, Z.loc[:, Z.isna().any()].isna().add_suffix('_missing').astype(float)], axis=1)
    Z = Z.fillna(Z.median()).fillna(0)
    for typ, z in [('Unweighted', np.ones(len(y))), ('Raw', w), ('1%', np.clip(w, *np.quantile(w, [0.01, 0.99]))), ('2.5%', np.clip(w, *np.quantile(w, [0.025, 0.975])))]:
        summary(z, label, typ)
        calc(y, 'e', label + ' ' + typ, w=z)
        smds = (np.average(Z.loc[y.index], axis=0, weights=z) - Z.mean()) / Z.std().replace(0, np.nan)
        for k, v in smds.items():
            bal.append(dict(stage=label, weight=typ, variable=k, SMD=v))
        nums, ed = np.histogram(z, bins=np.r_[np.arange(0, 5.01, 0.1), 10, 20, 50, 100, 1000])
        for b, n in zip(ed, nums):
            dist.append(dict(stage=label, weight=typ, lower=b, n=n))
save(diagw, 'Weights')
save(bal, 'Balance')
save(dist, 'Weight_hist')
save(models2, 'Selection_fits')
finish('Weighted')
print(s[['candidate', 'qualifying', 'complete']].sum(), len(s), sum(s.qualifying == 0), sum(s.any_GCS == 0), sum(s.complete == 0), len(t1), len(t2), len(t12))
print(pd.DataFrame(rows).query('grp==2')[['analysis', 'total', 'clusters', 'OR', 'lo', 'hi', 'rd']].to_string(index=False))
