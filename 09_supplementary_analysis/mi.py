"""Apply predictive mean matching and pool estimates by Rubin's rules."""

from model import *
trace = []

def imputed(q, d, m=50, burn=8):
    rng = np.random.default_rng(20261223 + int(d == 'e'))
    base = q[main + extra + ['death']].copy()
    for j in range(1, 4):
        base['G' + str(j)] = (q.grp == j).astype(int)
    if d == 'e':
        for k in ['size', 'region', 'teaching', 'unit']:
            base = pd.concat([base, pd.get_dummies(q[k], prefix=k, dtype=float, drop_first=True)], axis=1)
        base['facility_size'] = np.log1p(q.groupby('site').age.transform('size'))
        for k in ['age', 'death', 'venttimebin', 'hours', 'hr', 'rr', 'creat']:
            base['site_' + k] = q.groupby('site')[k].transform('mean').fillna(q[k].mean())
    X = base.to_numpy(dtype=float)
    mu = np.nanmean(X, 0)
    sd = np.nanstd(X, 0)
    sd[sd == 0] = 1
    X = (X - mu) / sd
    X = np.column_stack([X, np.ones(len(X))])
    targets = np.flatnonzero(np.isnan(X).any(0))
    info = {}
    for j in targets:
        missing = np.flatnonzero(np.isnan(X[:, j]))
        obs = np.flatnonzero(np.isfinite(X[:, j]))
        info[j] = (obs, missing, np.delete(np.arange(X.shape[1]), j))
    diagnostic = []
    for rep in range(m):
        cp = D / f'state_{d}_{rep}.pkl'
        if cp.exists():
            state, entries, diagn = pd.read_pickle(cp)
            rng.bit_generator.state = state
            trace[:] = entries
            diagnostic[:] = diagn
            q0 = q.copy()
            q0[main] = pd.read_pickle(D / f'chain_{d}_{rep}.pkl')
            yield q0
            continue
        A = X.copy()
        for j, (obs, mis, col) in info.items():
            A[mis, j] = rng.choice(X[obs, j], len(mis))
        for step in range(burn):
            for j in rng.permutation(targets):
                obs, mis, col = info[j]
                a = A[:, col]
                b = a[obs]
                y = A[obs, j]
                cov = np.linalg.inv(b.T @ b + 1e-06 * np.eye(len(col)))
                bet = cov @ (b.T @ y)
                fit0 = b @ bet
                scale = np.sum((y - fit0) ** 2) / rng.chisquare(len(y) - len(col))
                beta = bet + np.linalg.cholesky(cov * scale) @ rng.normal(size=len(col))
                pred = a[mis] @ beta
                ind = np.argsort(fit0)
                t = fit0[ind]
                ix = np.searchsorted(t, pred)
                loc = np.clip(ix[:, None] + np.arange(-5, 5), 0, len(t) - 1)
                dist = np.abs(t[loc] - pred[:, None])
                dist[(ix[:, None] + np.arange(-5, 5) < 0) | (ix[:, None] + np.arange(-5, 5) >= len(t))] = np.inf
                donors = np.argpartition(dist, 4, axis=1)[:, :5]
                sel = donors[np.arange(len(mis)), rng.integers(0, 5, len(mis))]
                A[mis, j] = y[ind[loc[np.arange(len(mis)), sel]]]
                a = A[mis, j] * sd[j] + mu[j]
                trace.append(dict(db=d, chain=rep + 1, step=step + 1, variable=base.columns[j], avg=a.mean(), sd=a.std(), minimum=a.min(), maximum=a.max()))
        r = q.copy()
        for j in targets:
            k = base.columns[j]
            obs, mis, col = info[j]
            a = A[:, j] * sd[j] + mu[j]
            r[k] = a
            diagnostic.append(dict(db=d, rep=rep + 1, covariate=k, missing=len(mis), imputed_mean=a[mis].mean(), observed_mean=a[obs].mean(), observed_sd=a[obs].std(), imputed_sd=a[mis].std(), observed_min=a[obs].min(), observed_max=a[obs].max(), imputed_min=a[mis].min(), imputed_max=a[mis].max()))
        r[main].to_pickle(D / f'chain_{d}_{rep}.pkl')
        pd.to_pickle((rng.bit_generator.state, trace, diagnostic), cp.with_suffix('.tmp'))
        cp.with_suffix('.tmp').replace(cp)
        yield r
    save(diagnostic, d + '_MI_distribution')
    save(trace, d + '_MI_trace')

def pool(q, u):
    m = len(q)
    b = np.var(q, axis=0, ddof=1)
    v = np.mean(u, axis=0) + b * (1 + 1 / m)
    df = (m - 1) * (v / np.maximum(1e-30, b * (1 + 1 / m))) ** 2
    est = np.mean(q, axis=0)
    se = np.sqrt(v)
    ci = tdist.ppf(0.975, df) * se
    return (est, est - ci, est + ci, tdist.sf(abs(est / se), df) * 2, se, df)

def run(d):
    x = frame(d)
    a = x[x.eligible]
    arr = []
    var = []
    checks = []
    print(d, a[main].isna().sum(), flush=True)
    assert not a[['male', 'death', 'grp']].isna().any().any()
    for rep, s in enumerate(imputed(a, d)):
        b, v, r, R, h, keys = engine(s, d, [0, 1, 2, 3])
        checks.append(dict(db=d, chain=rep + 1, **h))
        arr.append(np.r_[b[1:4], r, r[1:] - r[0]])
        var.append(np.r_[np.diag(v)[1:4], np.diag(R), R[0, 0] + np.diag(R)[1:] - 2 * R[1:, 0]])
        np.savez(D / f'pool_{d}.npz', arr=arr, var=var)
        if rep % 10 == 0:
            print(d, rep + 1, np.exp(b[2]), flush=True)
    q, l, u, p, se, df = pool(arr, var)
    rs = []
    for j in range(1, 4):
        i = j - 1
        k = 3 + j
        t = 6 + j
        rs.append(dict(db=d, analysis='MI50', grp=j, ref=0, total=len(a), deaths=a.death.sum(), n=(a.grp == j).sum(), events=a[a.grp == j].death.sum(), OR=np.exp(q[i]), lo=np.exp(l[i]), hi=np.exp(u[i]), p=p[i], risk=q[k], risk_lo=l[k], risk_hi=u[k], risk0=q[3], risk0_lo=l[3], risk0_hi=u[3], rd=q[t], rd_lo=l[t], rd_hi=u[t], df=df[i], se=se[i]))
    save(rs, d + '_MI')
    save(checks, d + '_MI_fits')
if __name__ == '__main__':
    run(sys.argv[1])
