"""Validate model contrasts, resampling, weights, figure sources and output coverage."""

from base import *
from scipy.stats import norm
from statsmodels.stats.multitest import multipletests
R = master()
A = R['Associations']
W = R['Weight_effects']
checks = []

def ck(key, ok, obs, expected='True', action='—', state=None):
    checks.append(dict(Check=key, Expected=expected, Observed=str(obs), Status=state or ('PASS' if ok else 'FAIL'), Action=action))
    if not ok:
        print('FAIL', key, obs)

def same(a, b):
    return np.allclose(a, b, rtol=1e-08, atol=1e-09, equal_nan=True)

def sub(n, d):
    t = R[n]
    return t[t.db == d].reset_index(drop=True)

def run():
    checks.extend(R['V20_QA'].to_dict('records'))
    for d in 'me':
        x = xdata(d)
        a = x[x.eligible]
        c = x[x.cc]
        s = names[d] + ' '
        f = sub('Flow', d)
        o = sub('Outcomes', d)
        u = sub('Identifiers_QA', d).iloc[0]
        ck(s + 'unique patients and consistent joins', u.patients == u.admissions == u.stays == len(x) and u.covariates_match, len(x), 'One row per patient with aligned covariates')
        land = (x.admit < 24) & (x.dis > 24) & (x.out > 24) & (x.dead.isna() | (x.dead > 24)) & (x.expired.eq(1) == x.dead.notna())
        ck(s + 'landmark and time rules', land.equals(x.land) and (x.land & x.hours.ge(3) & x.span.ge(12)).equals(x.eligible) and a.time.gt(1).all() and same(a.event, np.where(a.time > 28, 0, np.where(a.expired, 1, 2))), int(land.sum()), 'eligible risk set at 24 h')
        z = pd.read_pickle(D / (d + '_long.pkl'))
        w = z.groupby('i')
        ck(s + 'long records', z.gcs.between(3, 15).all() and (not z.duplicated(['i', 't']).any()) and z.t.between(0, 86399).all() and z.entry.between(0, 86399).all() and w.size().eq(a.Nraw).all() and (z.person.nunique() == len(a)), len(z), 'valid within window, unique')
        good = True
        for h in [1, 2, 4]:
            tmp = z.groupby(['grp', z.t // (h * 3600), 'i']).gcs.median().reset_index()
            summ = tmp.groupby(['grp', 't']).gcs.agg(['size', 'mean', 'median', 'std']).to_numpy()
            y = sub('Dynamic', d).query('width==@h').sort_values(['grp', 'start'])
            good &= same(summ, y[['n', 'mean', 'median', 'sd']]) and same(y.n / y.total, y.coverage) and (y.n <= y.total).all() and same(y[['normal', 'mild', 'moderate', 'severe']].sum(axis=1), 1)
            if h == 1:
                a1 = tmp.sort_values('t').groupby('i').gcs.agg(['first', 'last', 'min'])
                good &= same(a1, a.loc[a1.index, ['first', 'last', 'minimum']]) and same((a['first'] < 15) * 1 + 2 * (a['last'] < 15), a.grp)
        ck(s + 'F3 bin denominators and support', good, '1 / 2 / 4 h', 'recomputed from all timed assessments')
        ok = True
        for j, r in o.iterrows():
            y = a if r.cohort == 'Eligible' else c
            y = y[y.grp == r.grp]
            ok &= len(y) == r.n and sum(y.death) == r.death and (sum(y.event == 2) == r.discharge) and (sum(y.event == 0) == r.inpatient) and (sum((y.time > 28) & (y.expired == 1)) == r.late_deaths)
            if r.cohort == 'Eligible':
                t = sub('CIF', d)
                t = t[t.grp == r.grp]
                ok &= same(t.death.iloc[-1], r.rate) and same(t.discharge.iloc[-1], r.discharge / r.n)
                for k in [1, 4, 7, 10, 14, 18, 21, 24, 28]:
                    ok &= int(t[t.day == k].at_risk.iloc[0]) == sum(y.exitday >= k)
        ck(s + 'F4 events, discharge, hospitalized, late death, at risk', ok, len(o), '8 population × group totals and all plotted counts')
        k = sub('Fig2', d)
        t = sub('Risk15', d)
        ok = True
        for g in range(4):
            y = c[c.grp == g]
            r = k.iloc[g]
            q = t.iloc[g]
            v0 = c[(c['first'] == 15) & (c.four == g)]
            ok &= r.n == len(y) and r.events == y.death.sum() and (r.first_n == sum(c.grp % 2 == g % 2)) and (r.last_n == sum(c.grp // 2 == g // 2)) and (q.n == len(v0)) and (q.events == v0.death.sum())
        ck(s + 'F2 nodes and flows, F5 initial 15 groups', ok, f'{k.n.sum()} / {t.n.sum()}', 'complete cases / initial 15')
        for tag, key, tt in [('M2', 'Risk', '2B'), ('Initial15 M2', 'Risk15', '3A')]:
            t = sub(key, d)
            u = A[(A.db == d) & (A.analysis == tag)]
            g = u[u.ref == 0].sort_values('grp')
            ok = same(t.risk, np.r_[g.risk0.iloc[0], g.risk]) and same(t.low, np.r_[g.risk0_lo.iloc[0], g.risk_lo]) and same(t.high, np.r_[g.risk0_hi.iloc[0], g.risk_hi])
            if tag != 'M2':
                ok &= same(u.holm, multipletests(u.p, method='holm')[1]) and len(u) == 5
            ck(s + tag + ' risk, CI and multiplicity', ok, len(t), 'all risks and CI bounds')
        m = sub('Primary', d)
        ck(s + 'Fixed model denominator and references', len(m) == 12 and (m.total == len(c)).all() and (m.deaths == sum(c.death)).all() and (m.ref == 0).all(), len(c), 'all primary model terms')
        rr = sub('Fig6', d)
        ok = True
        for r in rr.itertuples():
            if pd.isna(r.OR):
                ok &= d == 'e' and r.analysis == 'SOFA S2'
                continue
            u = pd.concat([A, W, R['MI50']])
            u = u[(u.db == d) & (u.analysis == r.analysis) & (u.grp == 2)]
            ok &= len(u) == 1 and same(u[['OR', 'lo', 'hi']].values[0], [r.OR, r.lo, r.hi])
        ck(s + 'F6 sensitivity estimates', ok, len(rr), 'all rows')
    t = R['ABCD_matrix']
    z = t.query("cohort=='Landmark' and original>=0")
    a = xdata('mA')
    x = xdata('m')
    ck('S1 and nested sets', all((sum((a.grp == r.original) & (x.grp == r.valid) & x.land) == r.n for r in z.itertuples())) and R['Reclass'].n.sum() == a.eligible.sum() and ((x.eligible & ~a.eligible).sum() == 0) and (x.cc & a.cc).equals(x.cc), int(a.eligible.sum()), 'original eligible, no gains')
    for j, tag in enumerate(['Legacy', 'Aligned', 'A', 'B']):
        u = R['Selection_targets'].query('model==@tag')
        w = read('weights_' + tag, D)
        p = R['Diagnostics_show'].query('model==@tag')
        ok = same(w.p1 * w.p2, w.pr) and same(w.pr * w.weight, u.numerator.prod()) and ((u.selected / u.target - u.numerator).abs().max() < 1e-10) and w.pr.between(0, 1).all()
        if tag != 'Legacy':
            ok &= u.selected.iloc[0] == u.target.iloc[1] and u.target.iloc[0] == p.target_n.iloc[0]
        ck(tag + ' joint weight formula and support', ok, len(w), 'selected cases')
        z = R['Love'].query('model==@tag')
        ok = True
        for r in p.itertuples():
            a = R['Weight_balance']
            a = a[(a.model == tag) & (a.stage == 'Joint') & (a.scheme == r.scheme)]
            k = {'Unweighted': 0, 'Raw': 0, '1%': 0.01, '2.5%': 0.025}[r.scheme]
            y = np.ones(len(w)) if r.scheme == 'Unweighted' else w.weight.clip(*w.weight.quantile([k, 1 - k]))
            ok &= same(sum(y) ** 2 / sum(y * y), r.ESS) and same(max(y), r.maximum) and same(a.SMD.abs().max(), r.max_smd) and (r.largest in z.feature.values) and same(z[z.scheme == r.scheme].SMD.abs().max(), r.max_smd)
        ck('S6' + 'abcd'[j] + ' extremes, ESS and Love plot', ok and (j >= 2 or 'origin_Other' in z.feature.values), len(z.feature.unique()), 'top variables across schemes')
    t = R['Selection_folds']
    l = R['LOO']
    ck('Cross-fitting and leave-one-out checks', len(t) == 40 and t.overlap.max() == 0 and (t.iter.max() < 700) and (l.maximum_error.max() < 1e-10) and (l.fold_overlap.max() == 0), l.checked.sum(), 'training observations checked')
    ck('Legacy weight vs V2.0', R['Legacy_check'].iloc[:, 1:].max().max() < 1e-06, R['Legacy_check'].iloc[:, 1:].max().max(), '<1e-6')
    for tag in ['Legacy', 'Aligned', 'Paired']:
        q = R[tag + '_bootstrap']
        k = 'completed' if tag == 'Paired' else 'success'
        ck(tag + ' bootstrap', q[k].min() >= 2000, q[k].min(), '2,000 valid refits')
    q = read('Rwt_results', D).set_index('analysis')
    e = (q - W.query('grp==2').set_index('analysis').loc[q.index, q.columns]).abs()
    save(e.reset_index(), 'Weighted_R_errors', Q)
    ck('Weighted regression vs R', len(e) == 12 and e.notna().all().all() and (e.max().max() < 1e-05), e.max().max(), '12 fits, error <1e-5')
    m = R['Weight_fits']
    ck('Weighted convergence and conditioning', m.converged.all() and m.cond.max() < 10000000000.0 and (m.max_beta.max() < 18), len(m), 'finite fitted models')
    u = pd.concat([A, W, R['ABCD_models']]).dropna(subset=['OR'])
    ck('Odds, CI, two-sided tests, risks and differences', same(np.exp(u.beta), u.OR) and same(2 * norm.sf(abs(u.beta / u.se)), u.p) and same(u.risk - u.risk0, u.rd) and same((u.lo > 1) | (u.hi < 1), u.p < 0.05), len(u), 'estimable coefficients')
    from independent import audit
    audit(R, ck, same)
    from selection import expanded
    rows = expanded(R)
    for r in rows.itertuples():
        if pd.isna(r.OR):
            continue
        ck(names[r.db] + ' ' + r.label, r.lo <= r.OR <= r.hi and 0 <= r.p <= 1 and (r.total >= r.deaths), r.total, 'Ordered intervals and valid event counts')
    for path, pattern, expected in [(root / 'Figures/Main', '*.png', 6), (root / 'Figures/Supplement', '*.png', 12), (P / 'Displays', '*.csv', 6), (P / 'Tables', '*.csv', 58)]:
        paths = list(path.glob(pattern))
        ck('Output inventory ' + path.name, len(paths) == expected and all((k.stat().st_size > 0 for k in paths)), len(paths), expected)
    z = pd.DataFrame(checks)
    save(z, 'Audit', Q)
    print(z.Status.value_counts())
    assert 'FAIL' not in z.Status.values
if __name__ == '__main__':
    run()
