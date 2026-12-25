"""Reproduce the prespecified auxiliary hospital bootstrap for selection weights."""

from model import *
from sklearn.model_selection import StratifiedKFold
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
import warnings
from sklearn.exceptions import ConvergenceWarning
warnings.simplefilter('error', ConvergenceWarning)

def boot(seed):
    y1, y2, ix1, ix2, idx, ncl, C, G, flags = data
    rng = np.random.default_rng(901300 + seed)
    cnt = rng.multinomial(ncl, np.full(ncl, 1 / ncl))

    def stage(arr):
        X, out, site, fold = arr
        w = cnt[site]
        prob = np.zeros(len(w))
        for i, j in fold:
            i = i[w[i] > 0]
            N = np.bincount(site[i], weights=w[i], minlength=ncl)
            S = np.bincount(site[i], weights=out[i] * w[i], minlength=ncl)
            rate = S.sum() / N.sum()
            r = (S[site] + rate * 5) / (N[site] + 5)
            r[i] = (S[site[i]] - out[i] * w[i] + rate * 5) / (N[site[i]] - w[i] + 5)
            z = np.column_stack([X, r])
            pipe = make_pipeline(SimpleImputer(strategy='median', add_indicator=True), StandardScaler(), LogisticRegression(C=0.1, max_iter=500, tol=1e-06))
            pipe.fit(z[i], out[i], standardscaler__sample_weight=w[i], logisticregression__sample_weight=w[i])
            prob[j] = pipe.predict_proba(z[j])[:, 1]
        return np.average(out, weights=w) / prob
    pr = stage(y1)[ix1] * stage(y2)[ix2]
    W = cnt[idx]
    draws = []
    for q in [0, 0.01, 0.025]:
        wt = pr if q == 0 else pr.clip(*np.quantile(np.repeat(pr, W), [q, 1 - q]))
        w = W * wt
        b = np.zeros(C.shape[1])
        for it in range(60):
            u = expit(C @ b)
            F = C.T @ ((w * u * (1 - u))[:, None] * C)
            diff = np.linalg.solve(F, C.T @ (w * (flags - u)))
            b += diff
            if abs(diff).max() < 1e-07:
                break
        if it == 59 or max(abs(b)) > 18:
            raise ValueError('bootstrap convergence')
        offset = C @ b - G @ b[1:4]
        draws.extend([np.exp(b[2]), np.average(expit(offset + b[2]) - expit(offset), weights=w)])
    return draws

def prepare():
    global data
    x = frame('e').query('land').copy()
    for key in ['sed', 'pressor', 'venttime']:
        x['early_' + key] = (x[key] < 6).astype(int)
    a = pd.read_csv(old / 'elab.gz', names=['i', 't', 'tag', 'val'])
    for j, k in [(0, 'creat'), (1, 'bun'), (6, 'hgb'), (8, 'wbc')]:
        b = a[(a.tag == j) & (a.t < 21600) & (a.val > 0)]
        x['early_' + k] = b.sort_values('t').groupby('i').val.first()
    x = pd.concat([x, pd.get_dummies(x[['unit', 'origin', 'hospfrom', 'size', 'teaching', 'region']], dtype=float)], axis=1)
    cols = basic + ['ed', 'postop'] + ['early_' + k for k in vitals + ['sed', 'pressor', 'venttime', 'creat', 'bun', 'hgb', 'wbc']] + [k for k in x if k.startswith(('unit_', 'origin_', 'hospfrom_', 'size_', 'teaching_', 'region_'))]
    t = x[x.site.isin(x[x.eligible].site)].copy()
    t.site = pd.factorize(t.site)[0]
    a = t[t.eligible & t.site.isin(t[t.cc].site)]
    c = t[t.cc]

    def ar(q, v):
        return (q[cols].to_numpy(float), q[v].to_numpy(int), q.site.to_numpy(), list(StratifiedKFold(5, shuffle=True, random_state=20261223).split(q, q[v])))
    Z = c[main].to_numpy(float)
    G = np.column_stack([(c.grp == j).astype(int) for j in [1, 2, 3]])
    data = (ar(t, 'eligible'), ar(a, 'cc'), t.index.get_indexer(c.index), a.index.get_indexer(c.index), c.site.to_numpy(), t.site.nunique(), np.column_stack([np.ones(len(c)), G, (Z - Z.mean(0)) / Z.std(0)]), G, c.death.to_numpy())
if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    import multiprocessing as mp
    with ProcessPoolExecutor(max_workers=3, mp_context=mp.get_context('spawn'), initializer=prepare) as pool:
        path = D / 'legacy500.npy'
        values = np.load(path).tolist() if path.exists() else []
        for i, r in enumerate(pool.map(boot, range(len(values), 500), chunksize=2), len(values)):
            values.append(r)
            if (i + 1) % 50 == 0:
                np.save(path, values)
                print(i + 1, flush=True)
    b = np.quantile(values, [0.025, 0.975], axis=0)
    r = []
    for i, k in enumerate(['Raw', '1%', '2.5%']):
        r.append(dict(trim=k, replicates=len(values), OR_lo=b[0, i * 2], OR_hi=b[1, i * 2], RD_lo=b[0, i * 2 + 1], RD_hi=b[1, i * 2 + 1]))
    save(r, 'IPSW_bootstrap')
    print(r)
