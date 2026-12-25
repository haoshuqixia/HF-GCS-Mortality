"""Verify estimates with Fisher scoring, empirical margins and independent pooling."""

from base import *
from scipy.special import expit
from scipy.stats import norm, t as student
m2 = 'age male ed postop af htn dm ckd cad stroke copd dementia hr map rr spo creat bun na k hgb plt wbc glu'.split()

def stats(x, d, cols, group):
    y = x.death.values.astype(float)
    n = len(y)
    a = x[cols].to_numpy(float)
    a = (a - a.mean(0)) / a.std(0)
    X = np.column_stack([np.ones(n), pd.get_dummies(x[group]).iloc[:, 1:].to_numpy(float), a])
    p = X.shape[1]
    beta = np.zeros(p)
    for _ in range(35):
        pr = expit(X @ beta)
        w = pr * (1 - pr)
        bread = X.T * w @ X
        step = np.linalg.solve(bread, X.T @ (y - pr))
        beta += step
        if abs(step).max() < 1e-11:
            break
    assert abs(step).max() < 1e-10
    score = X.T * (y - pr)
    B = np.linalg.solve(bread, score)
    r = []
    IF = []
    for k in range(4):
        z = X.copy()
        z[:, 1:4] = 0
        if k:
            z[:, k] = 1
        pi = expit(z @ beta)
        r.append(pi.mean())
        IF.append((pi - pi.mean() + pi * (1 - pi) @ z @ B) / n)
    infl = np.vstack([B[1:4], IF, np.array(IF[1:]) - IF[0]])
    fac = 1
    if d == 'e':
        infl = pd.DataFrame(infl.T).groupby(x.site.to_numpy()).sum().to_numpy().T
        g = infl.shape[1]
        fac = (n - 1) / (n - p) * g / (g - 1)
    return (np.r_[beta[1:4], r, np.array(r[1:]) - r[0]], fac * (infl @ infl.T))

def audit(R, ck, same):
    from prob import prepare
    log = []
    profiles = []
    pool = []
    for d in 'me':
        x = xdata(d)
        c = x[x.cc]
        e = x[x.eligible]
        pref = names[d] + ' '
        valid = True
        for r in R['Baseline'].query('db==@d').itertuples():
            k = r.variable
            for g in [-1, 0, 1, 2, 3]:
                z = e if g < 0 else e[e.grp == g]
                v = z[k].dropna()
                key = 'Overall' if g < 0 else 'ABCD'[g]
                if g < 0:
                    valid &= r.Missing == len(e) - len(v) and same(r.Percent_missing, 100 * (1 - len(v) / len(e)))
                else:
                    valid &= getattr(r, 'Available_' + key) == len(v)
                text = '—'
                if len(v):
                    if k in 'ed postop af htn dm ckd cad stroke copd dementia male venttimebin sedbin pressorbin rrt death'.split():
                        text = f'{v.sum():,.0f} ({100 * v.mean():.1f}%)'
                    else:
                        q1, m, q3 = v.quantile([0.25, 0.5, 0.75])
                        text = f'{m:.1f} ({q1:.1f}–{q3:.1f})'
                valid &= text == getattr(r, key)
        ck(pref + 'complete baseline data and all valid denominators', valid, len(R['Baseline'].query('db==@d')) * 5, '43 variables × five columns')
        for tag, cols in [('Crude', []), ('M1', m2[:2]), ('M2', m2), ('M3', m2 + ['venttimebin', 'sedbin', 'pressorbin', 'rrt', 'hours', 'span', 'lh']), ('Initial15 M2', m2)]:
            init = tag.startswith('Initial')
            y = c[c['first'] == 15] if init else c
            group = 'four' if init else 'grp'
            a, cov = stats(y, d, cols, group)
            for r in R['Associations'].query('db==@d and analysis==@tag').itertuples():
                j, k = (r.grp, r.ref)
                L = np.zeros((4, len(a)))
                L[0, j - 1] = 1
                if k:
                    L[0, k - 1] = -1
                L[1, 3 + j] = 1
                L[2, 3 + k] = 1
                L[3] = L[1] - L[2]
                est = L @ a
                se = np.sqrt((L @ cov @ L.T).diagonal())
                u = est + norm.ppf(0.975) * se
                l = est - norm.ppf(0.975) * se
                vals = np.r_[est[0], se[0], np.exp([est[0], l[0], u[0]]), norm.sf(abs(est[0] / se[0])) * 2, est[1:], l[1:], u[1:]]
                old = np.array([r.beta, r.se, r.OR, r.lo, r.hi, r.p, r.risk, r.risk0, r.rd, r.risk_lo, r.risk0_lo, r.rd_lo, r.risk_hi, r.risk0_hi, r.rd_hi])
                if tag == 'Crude':
                    assert same(r.OR, r.events / (r.n - r.events) * (r.n0 - r.d0) / r.d0)
                log.append(dict(db=d, model=tag, grp=j, ref=k, max_error=max(abs(vals - old)), match=same(vals, old)))
        tmp = pd.DataFrame(log).query('db==@d')
        ck(pref + 'independent regression, influence functions and crude odds', tmp.match.all(), tmp.max_error.max(), 'coefficients, SE, P, OR, risks, RD and confidence limits')
        vals = []
        vv = []
        obs = True
        for rep in range(50):
            z = pd.read_pickle(src / f'chain_{d}_{rep}.pkl')
            obs &= z.index.equals(e.index) and z.notna().all().all() and same(z.where(e[m2].notna()), e[m2])
            a, beta = stats(e[['grp', 'death', 'site']].join(z), d, m2, 'grp')
            vals.append(a)
            vv.append(beta.diagonal())
        a = np.mean(vals, axis=0)
        between = np.var(vals, axis=0, ddof=1) * 1.02
        var = np.mean(vv, axis=0) + between
        df = 49 * (var / between) ** 2
        delta = student.isf(0.025, df) * np.sqrt(var)
        l = a - delta
        u = a + delta
        for r in R['MI50'].query('db==@d').itertuples():
            i = r.grp - 1
            j = i + 4
            k = i + 7
            aa = np.r_[np.exp([a[i], l[i], u[i]]), 2 * student.sf(abs(a[i]) / np.sqrt(var[i]), df[i]), a[j], l[j], u[j], a[3], a[k], l[k], u[k]]
            bb = [r.OR, r.lo, r.hi, r.p, r.risk, r.risk_lo, r.risk_hi, r.risk0, r.rd, r.rd_lo, r.rd_hi]
            pool.append(dict(db=d, grp=r.grp, error=max(abs(aa - bb)), match=same(aa, bb)))
        ck(pref + '50 independently refitted imputed sets and Rubin intervals', obs and all((r['match'] for r in pool if r['db'] == d)), max((r['error'] for r in pool)), 'unchanged observed cells and combined inference')
        z = pd.read_pickle(D / (d + '_long.pkl'))
        for r in R['Exposure96'].query('db==@d').itertuples():
            y = z[(z.grp == r.grp) & (z.hour >= r.start) & (z.hour < r.start + 2)].groupby('i').gcs.median()
            n = len(y)
            q = y.value_counts().sort_index()
            rng = np.random.default_rng(12200 + 1000 * (d == 'e') + 24 * r.grp + r.start // 2)
            sims = (rng.multinomial(n, q.to_numpy() / n, 2000) * q.index.to_numpy()).sum(1) / n
            vals = np.r_[n, (e.grp == r.grp).sum(), n / r.total, y.mean(), np.percentile(y, [25, 50, 75]), np.percentile(sims, [2.5, 97.5])]
            profiles.append(dict(db=d, grp=r.grp, start=r.start, n=n, match=same(vals, [r.n, r.total, r.coverage, r.mean, r.p25, r.median, r.p75, r.lo, r.hi]) and r.total - n == r.missing))
        bs = np.load(src / (d + '_prediction_draws.npz'))
        ok = True
        for r in R['Prediction_delta'].query('db==@d').itertuples():
            ci = np.percentile(bs[r.new] - bs[r.base], [2.5, 97.5], axis=0)
            ok &= same(ci.T.ravel(), [r.lo, r.hi, r.Brier_lo, r.Brier_hi]) and len(bs[r.new]) == r.replicates
        ck(pref + 'prediction bootstrap percentile intervals', ok, len(bs.files), 'all paired AUC and Brier contrasts')
        q = R['Timing_summary'].query('db==@d').set_index('set')
        drop = c.los.isna() | (c.out - np.where(c.expired == 1, c.dead, c.dis) > 1 + 1e-07)
        t = R['Timing_intersections'].query("db==@d and set=='Excluded'")
        ck(pref + 'timing exclusions and overlap', q.at['Excluded', 'n'] == drop.sum() == t.n.sum() and q.at['Excluded', 'events'] == c.death[drop].sum() == t.events.sum(), f'{sum(drop)} / {c.death[drop].sum()}', 'excluded / events')
        ok = True
        for j, g in [(0, [0, 1]), (2, [2, 3])]:
            h = c[c.grp == j]
            y = c[(c['first'] == 15) & c.four.isin(g)]
            ok &= h.index.equals(y.index) and h.death.sum() == y.death.sum()
        ck(pref + 'G1+G2=A and G3+G4=C', ok, len(c), 'identical membership and deaths')
    save(profiles, 'Bins96_QA', Q)
    save(log, 'Independent_models', Q)
    save(pool, 'Independent_MI', Q)
    ck('Profiles from timed records and pointwise resampling', len(profiles) == 96 and all((r['match'] for r in profiles)), len(profiles), '96 bins, 2000 draws per bin')
    for r in R['ABCD_agreement'].itertuples():
        mat = R['ABCD_matrix']
        a = mat[mat.cohort == r.cohort].pivot(index='original', columns='valid', values='n').values
        p = a.trace() / a.sum()
        exp = a.sum(0) @ a.sum(1) / a.sum() ** 2
        ck('Independent kappa ' + r.cohort, same([r.agreement, r.kappa], [p, (p - exp) / (1 - exp)]), r.kappa, 'matrix marginals')
    for label in ['Legacy', 'Aligned', 'A', 'B']:
        o = prepare(label)
        target = o['x']
        w = read('weights_' + label, D).set_index('i').weight
        if o['d'] == 'e':
            target = target[target.site.isin(o['c'].site)]
        q = R['Weight_balance'].query("model==@label and stage=='Joint'")
        ok = True
        for r in q.itertuples():
            f = r.feature
            z = target[f[:-8]].isna().astype(float) if f.endswith('_missing') else target[f].fillna(target[f].median()).fillna(0)
            k = {'Unweighted': 0, 'Raw': 0, '1%': 1, '2.5%': 2.5}[r.scheme]
            ww = w * 0 + 1 if r.scheme == 'Unweighted' else w.clip(*np.percentile(w, [k, 100 - k]))
            val = ((ww / ww.sum()).dot(z.loc[ww.index]) - z.mean()) / z.std() if z.std() > 0 else np.nan
            ok &= same(val, r.SMD)
        ck('Joint balance ' + label, ok, len(q), 'all features and truncation schemes')
        if label in ['Legacy', 'Aligned', 'A']:
            key = label + '_bootstrap' if label != 'A' else 'IPSW_bootstrap'
            draws = json.loads((D / f'draws_{label}.json').read_text())[0] if label != 'A' else np.load(src / 'legacy500.npy')
            ci = np.percentile(draws, [2.5, 97.5], axis=0).T.reshape(3, 4)
            ck('Hospital bootstrap ' + key, same(ci, R[key][['OR_lo', 'OR_hi', 'RD_lo', 'RD_hi']]), len(draws), 'all OR and RD percentiles')
    q = json.loads((D / 'paired.json').read_text())[0]
    ck('Paired bootstrap', same(np.percentile(q, [2.5, 97.5], axis=0).T, R['Paired_bootstrap'][['lo', 'hi']]), len(q), 'both percentile intervals')
    for db in ('m', 'e'):
        totals = R['Timing_summary'].query('db == @db').set_index('set')
        for field in ('n', 'events'):
            count = totals.loc['Retained', field] + totals.loc['Excluded', field]
            ck(names[db] + ' timing restriction ' + field, count == totals.loc['All', field],
               int(count), int(totals.loc['All', field]))
        eligible = xdata(db).query('eligible')
        grouped = eligible.groupby('grp').death.sum().sort_index()
        reported = R['Outcomes'].query("db == @db and cohort == 'Eligible'").sort_values('grp')
        ck(names[db] + ' descriptive deaths by pattern',
           np.array_equal(grouped.to_numpy(), reported.death.to_numpy()),
           int(grouped.sum()), int(reported.death.sum()))
