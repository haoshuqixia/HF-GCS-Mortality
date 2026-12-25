"""Cross-fit selection probabilities and resample hospitals with model refitting."""

from base import *
from scipy.special import expit
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.exceptions import ConvergenceWarning
import warnings
warnings.simplefilter('error', ConvergenceWarning)
api = oldmod()
main = api.main
basic = api.basic

def design(d):
    x = xdata(d).query('land').copy()
    for key in ['sed', 'pressor', 'venttime']:
        x['early_' + key] = (x[key] < 6).astype(int)
    a = pd.read_csv(src / ('V1/code/.work/' + d + 'lab.gz'), names=['i', 't', 'tag', 'val'])
    for j, k in [(0, 'creat'), (1, 'bun'), (6, 'hgb'), (8, 'wbc')]:
        b = a[(a.tag == j) & (a.t < 21600) & (a.val > 0)]
        x['early_' + k] = b.sort_values('t').groupby('i').val.first()
    keys = ['unit', 'origin', 'hospfrom', 'size', 'teaching', 'region'] if d == 'e' else ['unit']
    x = pd.concat([x, pd.get_dummies(x[keys], dtype=float)], axis=1)
    cols = basic + ['ed', 'postop'] + ['early_' + k for k in api.vitals + ['sed', 'pressor', 'venttime', 'creat', 'bun', 'hgb', 'wbc']] + [k for k in x if k.startswith(tuple((j + '_' for j in keys)))]
    if d == 'm':
        for k in api.binary[2:]:
            x['hist_' + k] = pd.read_pickle(src / 'past.pkl')[k]
            cols += ['hist_' + k]
    return (x, cols)

def prepare(label):
    d = 'e' if label in ['Legacy', 'Aligned'] else 'm'
    x, keys = design(d)
    if d == 'e':
        x = x[x.site.isin(x[x.eligible if label == 'Legacy' else x.cc].site)].copy()
    elif label == 'B':
        x = x[x.origelig].copy()
    e = x[x.eligible & x.site.isin(x[x.cc].site)].copy()
    c = x[x.cc].copy()
    idx = pd.Series(pd.factorize(x.site)[0], index=x.index) if d == 'e' else pd.Series(np.arange(len(x)), index=x.index)

    def ar(y, k):
        return (y[keys].to_numpy(float), y[k].to_numpy(int), idx.loc[y.index].to_numpy(), list(StratifiedKFold(5, shuffle=True, random_state=20261223).split(y, y[k])))
    Z = c[main].to_numpy(float)
    G = np.column_stack([(c.grp == j).astype(int) for j in [1, 2, 3]])
    return dict(label=label, d=d, keys=keys, x=x, e=e, c=c, ix1=x.index.get_indexer(c.index), ix2=e.index.get_indexer(c.index), idx=idx.loc[c.index].values, ncl=idx.nunique(), X=np.column_stack([np.ones(len(c)), G, (Z - Z.mean(0)) / Z.std(0)]), G=G, y=c.death.to_numpy(), s1=ar(x, 'eligible'), s2=ar(e, 'cc'))

def stage(o, k, cnt=None, log=None):
    X, out, site, fold = o[k]
    ncl = o['ncl']
    w = np.ones(len(out), int) if cnt is None else cnt[site]
    prob = np.zeros(len(w))
    foldid = np.full(len(w), -1)
    for l, (i, j) in enumerate(fold):
        assert (foldid[j] == -1).all()
        foldid[j] = l
        i = i[w[i] > 0]
        tr = np.repeat(i, w[i])
        assert not np.intersect1d(i, j).size
        z = X
        if o['d'] == 'e':
            N = np.bincount(site[i], weights=w[i], minlength=ncl)
            s = np.bincount(site[i], weights=out[i] * w[i], minlength=ncl)
            rate = s.sum() / N.sum()
            r = (s[site] + rate * 5) / (N[site] + 5)
            r[i] = (s[site[i]] - out[i] * w[i] + rate * 5) / (N[site[i]] - w[i] + 5)
            z = np.column_stack([X, r])
        imp = SimpleImputer(strategy='median', add_indicator=True)
        U = imp.fit_transform(z[tr])
        V = imp.transform(z[j])
        sc = StandardScaler().fit(U)
        if o['label'] != 'Legacy':
            sc.scale_[sc.scale_ < 0.5] = 1.0
        model = LogisticRegression(C=0.1, max_iter=700, tol=1e-08 if cnt is None else 1e-06).fit(sc.transform(U), out[tr])
        prob[j] = model.predict_proba(sc.transform(V))[:, 1]
        if log is not None:
            log.append(dict(model=o['label'], stage=k, fold=l + 1, train=len(tr), test=len(j), overlap=0, iter=model.n_iter_[0], OOF_site_rate_min=r[j].min() if o['d'] == 'e' else None, OOF_site_rate_max=r[j].max() if o['d'] == 'e' else None))
    assert (foldid >= 0).all() and (prob > 0).all()
    return (prob, np.average(out, weights=w) / prob)

def fit_fast(C, G, y, w):
    b = np.zeros(C.shape[1])
    b[0] = -2
    for it in range(40):
        u = expit(C @ b)
        F = C.T @ ((w * u * (1 - u))[:, None] * C)
        diff = np.linalg.solve(F, C.T @ (w * (y - u)))
        b += diff
        if abs(diff).max() < 1e-07:
            break
    if it == 39 or max(abs(b)) > 18:
        raise ValueError('nonconvergence')
    a = C @ b - G @ b[1:4]
    return (b[2], np.average(expit(a + b[2]) - expit(a), weights=w))

def init(label):
    global data
    data = prepare(label)

def once(j):
    o = data
    rng = np.random.default_rng(901300 + j)
    cnt = rng.multinomial(o['ncl'], np.full(o['ncl'], 1 / o['ncl']))
    try:
        wt = stage(o, 's1', cnt)[1][o['ix1']] * stage(o, 's2', cnt)[1][o['ix2']]
        W = cnt[o['idx']]
        a = []
        for q in [0, 0.01, 0.025]:
            w = wt if not q else wt.clip(*np.quantile(np.repeat(wt, W), [q, 1 - q]))
            v, r = fit_fast(o['X'], o['G'], o['y'], W * w)
            a.extend([np.exp(v), r])
        return a
    except (ValueError, np.linalg.LinAlgError, ConvergenceWarning) as e:
        return type(e).__name__

def boot(label):
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=4, initializer=init, initargs=(label,)) as pool:
        path = D / ('draws_' + label + '.json')
        values, fail, j = json.loads(path.read_text()) if path.exists() else ([], [], 0)
        while len(values) < 2000 and j < 2200:
            for a in pool.map(once, range(j, j + 2000 - len(values)), chunksize=5):
                j += 1
                if isinstance(a, str):
                    fail.append(a)
                else:
                    values.append(a)
                if j % 50 == 0 or len(values) == 2000:
                    tmp = path.with_suffix('.tmp')
                    tmp.write_text(json.dumps([values, fail, j]))
                    tmp.replace(path)
                    print(label, j, len(values), flush=True)
        ci = np.quantile(values, [0.025, 0.975], axis=0)
        save([dict(model=label, scheme=k, attempts=j, success=len(values), failed=len(fail), OR_lo=ci[0, 2 * i], OR_hi=ci[1, 2 * i], RD_lo=ci[0, 2 * i + 1], RD_hi=ci[1, 2 * i + 1]) for i, k in enumerate(['Raw', '1%', '2.5%'])], label + '_bootstrap')
        print('Failures', fail[:5])
if __name__ == '__main__':
    gate()
    boot(sys.argv[1])
