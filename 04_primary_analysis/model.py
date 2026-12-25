"""Fit logistic models, calculate empirical margins and apply planned adjustments."""

from common import *
from estimate import basic, binary, vitals, labs, main, extra, med, fit
from scipy.stats import norm, chi2, t as tdist
from scipy.special import expit
from scipy.linalg import qr
from statsmodels.stats.multitest import multipletests
import statsmodels.api as sm
diag = []
coef = []
verify = []
rows = []
models = {'Crude': [], 'M1': basic, 'M2': main, 'M3': main + extra}

def engine(x, d, levels, cols=main, w=None):
    n = len(x)
    y = x.death.to_numpy(float)
    w = np.ones(n) if w is None else np.asarray(w, float)
    w = w / w.mean()
    k = len(levels) - 1
    C = x[cols].to_numpy(float)
    assert np.isfinite(C).all()
    if cols:
        C = (C - C.mean(0)) / np.maximum(C.std(0), 1e-09)
        _, r, p = qr(C, mode='economic', pivoting=True)
        keep = np.sort(p[abs(np.diag(r)) > 1e-07])
        C = C[:, keep]
        keys = [cols[i] for i in keep]
    else:
        keys = []
    X = np.column_stack([np.ones(n)] + [(x.grp == j).astype(float) for j in levels[1:]] + [C])
    G = np.unique(x.site, return_inverse=True)[1]
    m = G.max() + 1
    p = X.shape[1]
    L = sm.GLM(y, X, family=sm.families.Binomial(), freq_weights=w).fit(maxiter=70, tol=1e-10)
    b = L.params
    u = expit(X @ b)
    H = X.T @ ((w * u * (1 - u))[:, None] * X)
    cond = np.linalg.cond(H)
    if not L.converged or cond > 10000000000.0 or max(abs(b)) > 18:
        raise ValueError('ill-conditioned')
    F = (w * (y - u))[:, None] * X @ np.linalg.inv(H)

    def cov(f):
        if d == 'm':
            return f.T @ f
        A = np.zeros((m, f.shape[1]))
        np.add.at(A, G, f)
        return A.T @ A * m / (m - 1) * (n - 1) / (n - p)
    V = cov(F)
    r = []
    IF = []
    for j in range(k + 1):
        Z = X.copy()
        Z[:, 1:k + 1] = 0
        if j:
            Z[:, j] = 1
        v = expit(Z @ b)
        r.append(np.average(v, weights=w))
        IF.append((F @ (v * (1 - v) * w @ Z) + w * (v - r[-1])) / w.sum())
    R = cov(np.array(IF).T)
    vif = np.linalg.inv(np.corrcoef(X[:, 1:], rowvar=False)).diagonal().max() if p > 2 else 1.0
    return (b, V, np.array(r), R, dict(parameters=p, cond=cond, VIF=vif, max_beta=max(abs(b)), converged=L.converged, epv=sum(y) / p, dropped=', '.join(sorted(set(cols) - set(keys))), iterations=L.fit_history['iteration']), ['Intercept'] + ['group' + str(j) for j in levels[1:]] + keys)

def calc(x, d, tag, cols=main, levels=(0, 1, 2, 3), pairs=None, w=None, check=False, keep=False, force=False):
    if pairs is None:
        pairs = [(v, levels[0]) for v in levels[1:]]
    assert x.grp.isin(levels).all() and x[cols].notna().all().all(), tag
    n = len(x)
    events = x.death.sum()
    g = x.groupby('grp').death.agg(['size', 'sum']).reindex(levels, fill_value=0)
    count = min(g['sum'].min(), (g['size'] - g['sum']).min())
    cl = x.site.nunique() if d == 'e' else None
    taginfo = dict(db=d, analysis=tag, total=n, deaths=events, clusters=cl)
    sparse = count < 10 or min(events, n - events) < 5 * (len(cols) + len(levels)) or (d == 'e' and cl < 25)
    desc = count < 5 or min(events, n - events) < 20 or (d == 'e' and cl < 10)
    adj = cols
    if sparse and (not force) and (len(cols) > 2):
        adj = basic
    reason = 'sparse' if desc else ''
    if not desc:
        try:
            b, V, r, R, h, keys = engine(x, d, levels, adj, w)
        except (ValueError, np.linalg.LinAlgError):
            reason = 'unstable fit'
            if len(adj) <= 2:
                desc = True
            else:
                adj = basic
                try:
                    b, V, r, R, h, keys = engine(x, d, levels, adj, w)
                except (ValueError, np.linalg.LinAlgError):
                    desc = True
    mode = 'Descriptive' if desc else 'Age/sex only' if adj != cols else 'Requested'
    if desc:
        diag.append(dict(**taginfo, mode=mode, reason=reason))
    else:
        k = len(levels) - 1
        B = b[1:1 + k]
        W = V[1:1 + k, 1:1 + k]
        overall = chi2.sf(B @ np.linalg.solve(W, B), k)
        diag.append(dict(**taginfo, mode=mode, reason=reason, **h, sparse=sparse, min_cell=count))
        if keep:
            for j, key in enumerate(keys):
                coef.append(dict(**taginfo, term=key, beta=b[j], se=V[j, j] ** 0.5, p=2 * norm.sf(abs(b[j] / V[j, j] ** 0.5))))
        if check:
            X = x[['grp', 'death', 'site'] + adj].copy()
            X['site'] = pd.factorize(X.site)[0]
            X.to_csv(D / ('verify' + str(len(verify)) + '.csv'), index=False)
            verify.append(dict(db=d, tag=tag, predictors=keys[len(levels):], b=b.tolist(), se=np.sqrt(np.diag(V)).tolist(), risk=r.tolist(), rd=(r - r[0]).tolist()))
    out = []
    for j, a in pairs:
        i, t = (levels.index(j), levels.index(a))
        nj, ej = g.loc[j]
        na, ea = g.loc[a]
        row = dict(**taginfo, grp=j, ref=a, n=nj, events=ej, rate=ej / nj if nj else None, n0=na, d0=ea, rate0=ea / na if na else None, mode=mode, sparse=sparse)
        if not desc:
            c = np.eye(k + 1)[i] - np.eye(k + 1)[t]
            c[0] = 0
            v = c @ b[:k + 1]
            se = np.sqrt(c @ V[:k + 1, :k + 1] @ c)
            ds = np.sqrt(max(R[i, i] + R[t, t] - 2 * R[i, t], 0))
            z = norm.ppf(0.975)
            rd = r[i] - r[t]
            row.update(beta=v, se=se, OR=np.exp(v), lo=np.exp(v - z * se), hi=np.exp(v + z * se), p=2 * norm.sf(abs(v / se)), overall=overall, risk=r[i], risk_lo=max(0, r[i] - z * np.sqrt(R[i, i])), risk_hi=min(1, r[i] + z * np.sqrt(R[i, i])), risk0=r[t], risk0_lo=max(0, r[t] - z * np.sqrt(R[t, t])), risk0_hi=min(1, r[t] + z * np.sqrt(R[t, t])), rd=rd, rd_lo=rd - z * ds, rd_hi=rd + z * ds)
        out.append(row)
    if not desc:
        for a, p in zip(out, multipletests([r['p'] for r in out], method='holm')[1]):
            a['holm'] = p
    rows.extend(out)
    return out

def finish(s):
    save(diag, s + '_diagnostics')
    save(rows, s)
    if coef:
        save(coef, s + '_coefficients')
    if verify:
        (D / 'verify.json').write_text(json.dumps(verify))
