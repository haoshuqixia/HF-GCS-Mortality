"""Define the shared covariates and sandwich estimator used for interaction contrasts."""

from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import norm, chi2, t as tdist
from scipy.special import expit
from threadpoolctl import threadpool_limits
from scipy.linalg import qr
lim = threadpool_limits(1)
W = Path('.work')
T = Path('../tables')
basic = ['age', 'male']
binary = 'ed postop af htn dm ckd cad stroke copd dementia'.split()
vitals = 'hr map rr spo'.split()
labs = 'creat bun na k hgb plt wbc glu'.split()
main = basic + binary + vitals + labs
extra = 'venttimebin sedbin pressorbin rrt hours span lh'.split()
group_names = ['15 to 15', '<15 to 15', '15 to <15', '<15 to <15']

def fit(x, d, cols=main, level=(1, 2, 3), inter=None, risk=False):
    c = x[cols].to_numpy(float).copy()
    assert np.isfinite(c).all()
    if c.shape[1]:
        c = (c - c.mean(0)) / np.maximum(c.std(0), 1e-10)
        _, r, p = qr(c, mode='economic', pivoting=True)
        c = c[:, np.sort(p[abs(r.diagonal()) > 1e-07])]
    z = np.column_stack([x.grp.values == j for j in level]).astype(float)
    n = len(x)
    y = x.death.to_numpy(float)
    k = len(level)
    X = np.column_stack([np.ones(n), z, c])
    if inter:
        v = x[inter].values
        X = np.column_stack([X, v * z[:, 0]]) if inter in cols else np.column_stack([X, v, v * z[:, 0]])
    b = np.zeros(X.shape[1])
    b[0] = np.log(y.mean() / (1 - y.mean()))
    for it in range(60):
        eta = X @ b
        u = expit(eta)
        w = u * (1 - u)
        hh = X.T @ (w[:, None] * X)
        score = X.T @ (y - u)
        if np.max(abs(score)) / n < 1e-10:
            break
        step = np.linalg.solve(hh, score)
        obj = (np.logaddexp(0, eta) - y * eta).sum()
        for k1 in range(30):
            ee = X @ (b + step)
            if (np.logaddexp(0, ee) - y * ee).sum() <= obj + 1e-09:
                break
            step *= 0.5
        b += step
    else:
        raise ValueError('convergence')
    assert np.linalg.cond(hh) < 10000000000.0, (cols, n, b)
    weights = X * (y - u)[:, None] @ np.linalg.inv(hh)

    def sandwich(ifs):
        if d == 'm':
            return ifs.T @ ifs
        arr = x.site.to_numpy()
        sites, codes = np.unique(arr, return_inverse=True)
        total = np.zeros((len(sites), ifs.shape[1]))
        np.add.at(total, codes, ifs)
        return total.T @ total * len(sites) / (len(sites) - 1) * (n - 1) / (n - X.shape[1])
    V = sandwich(weights)
    riskrows = []
    if risk:
        probs = []
        infs = []
        for j in range(k + 1):
            Z = X.copy()
            Z[:, 1:k + 1] = 0
            if j:
                Z[:, j] = 1
            q = expit(Z @ b)
            probs.append(q.mean())
            infs.append(weights @ (q * (1 - q) @ Z / n) + (q - q.mean()) / n)
        var = sandwich(np.column_stack(infs))
        for j, p0 in enumerate(probs):
            se = np.sqrt(var[j, j])
            diff = p0 - probs[0]
            sd = np.sqrt(max(0, var[0, 0] + var[j, j] - 2 * var[0, j]))
            riskrows.append(dict(db=d, grp=j, n=n, risk=p0, risk_lo=p0 - 1.96 * se, risk_hi=p0 + 1.96 * se, rd=diff, rd_lo=diff - 1.96 * sd, rd_hi=diff + 1.96 * sd))
    return (b, V, riskrows)

def med(x, cols=main):
    a = x.copy()
    a[cols] = a[cols].fillna(a[cols].median())
    return a
