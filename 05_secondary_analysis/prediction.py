"""Evaluate out-of-fold predictions and transport the fitted models to eICU."""

from model import *
from sklearn.metrics import roc_auc_score, brier_score_loss
from sklearn.model_selection import StratifiedKFold
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from scipy.stats import rankdata
from scipy.special import logit
import warnings
from sklearn.exceptions import ConvergenceWarning
warnings.simplefilter('error', ConvergenceWarning)
m, e = [frame(d).query('cc').copy() for d in 'me']
for x in [m, e]:
    for j in range(1, 4):
        x['g' + str(j)] = (x.grp == j).astype(float)
    knots = []
    for k in ['first', 'last', 'minimum']:
        for j in range(4, 15):
            name = k + str(j)
            x[name] = (x[k] - j).clip(lower=0)
            knots.append(name)
G = ['g1', 'g2', 'g3']
P0 = main + ['hours', 'span', 'lh']
P1 = P0 + ['first']
P2 = P1 + ['minimum']
P3 = P2 + ['last']
cols = [P0, P1, P2, P3, P2 + G, P3 + G, P3 + knots, P3 + knots + G]
pred = {'m': {}, 'e': {}}
perf = []
cal = []
dif = []
ck = []
fits = []
betas = []

def train(x, k, features):
    y = x.death.to_numpy()
    p = np.empty(len(y))
    folds = StratifiedKFold(5, shuffle=True, random_state=20261223)
    for j, (i, a) in enumerate(list(folds.split(x, y)) + [(np.arange(len(y)), None)]):
        model = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, tol=1e-09, max_iter=1000))
        model.fit(x.iloc[i][features], y[i])
        fits.append(dict(model=k, fold=j + 1, training_n=len(i), iterations=model[-1].n_iter_[0]))
        if a is None:
            pred['e'][k] = model.predict_proba(e[features])[:, 1]
            for f, mu, sd, b in zip(features, model[0].mean_, model[0].scale_, model[-1].coef_[0]):
                betas.append(dict(model=k, term=f, mean=mu, scale=sd, coef=b, intercept=model[-1].intercept_[0]))
        else:
            p[a] = model.predict_proba(x.iloc[a][features])[:, 1]
    pred['m'][k] = p
h = m.copy()
h[binary[2:]] = pd.read_pickle(D / 'past.pkl').loc[h.index, binary[2:]]
for j, features in enumerate(cols):
    train(h, 'P' + str(j), features)
for j in [2, 3, 4, 5, 6, 7]:
    train(m, 'V' + str(j), main + ['first', 'minimum', 'hours', 'span', 'lh'] + [k for k in cols[j] if k not in P2])
for d, x in [('m', m), ('e', e)]:
    y = x.death.to_numpy()
    n = len(x)
    idx = np.arange(n) if d == 'm' else pd.factorize(x.site)[0]
    B = 2000
    size = idx.max() + 1
    rng = np.random.default_rng(20261223)
    bs = {}
    au = {}
    br = {}
    for k, p in pred[d].items():
        au[k] = roc_auc_score(y, p)
        br[k] = brier_score_loss(y, p)
        r = rankdata(p)
        n1 = y.sum()
        model = sm.GLM(y, sm.add_constant(logit(p)), family=sm.families.Binomial()).fit()
        cil = sm.GLM(y, np.ones(n), offset=logit(p), family=sm.families.Binomial()).fit()
        assert model.converged and cil.converged
        perf.append(dict(db=d, model=k, n=n, events=n1, AUC=au[k], Brier=br[k], intercept=model.params[0], slope=model.params[1], offset_intercept=cil.params[0]))
        ck.append(dict(db=d, model=k, auc_error=abs(au[k] - (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * (n - n1))), brier_error=abs(br[k] - np.mean((p - y) ** 2))))
        for j in range(10):
            a = np.array_split(np.argsort(p), 10)[j]
            cal.append(dict(db=d, model=k, decile=j + 1, n=len(a), predicted=p[a].mean(), observed=y[a].mean()))
        bs[k] = []
    order = {k: np.argsort(p) for k, p in pred[d].items()}
    for step in range(0, B, 50):
        w = rng.multinomial(size, np.ones(size) / size, size=50)[:, idx]
        for k, p in pred[d].items():
            ix = order[k]
            a = w[:, ix]
            starts = np.r_[0, np.flatnonzero(np.diff(p[ix])) + 1]
            pos = np.add.reduceat(a * y[ix], starts, axis=1)
            neg = np.add.reduceat(a * (1 - y[ix]), starts, axis=1)
            u = (pos * (np.cumsum(neg, axis=1) - neg / 2)).sum(1) / (pos.sum(1) * neg.sum(1))
            v = w @ (p - y) ** 2 / w.sum(1)
            if step == 0:
                assert abs(u[0] - roc_auc_score(y, p, sample_weight=w[0])) < 1e-10
            bs[k].append(np.c_[u, v])
    for k in bs:
        bs[k] = np.concatenate(bs[k])
    np.savez(D / (d + '_prediction_draws.npz'), **bs)
    for fam, comp in [('P', [(0, 1), (1, 2), (2, 3), (0, 4), (2, 4), (3, 5), (3, 4), (3, 6), (6, 7)]), ('V', [(2, 4), (2, 3), (3, 5), (3, 4), (6, 7)])]:
        for l, r in comp:
            i = fam + str(l)
            j = fam + str(r)
            ci = np.quantile(bs[j] - bs[i], [0.025, 0.975], axis=0)
            dif.append(dict(db=d, base=i, new=j, delta_auc=au[j] - au[i], lo=ci[0, 0], hi=ci[1, 0], delta_Brier=br[j] - br[i], Brier_lo=ci[0, 1], Brier_hi=ci[1, 1], replicates=B))
    print(d, 'complete', flush=True)
save(perf, 'Prediction')
save(dif, 'Prediction_delta')
save(cal, 'Calibration')
save(ck, 'Prediction_check', Q)
save(fits, 'Prediction_fits')
save(betas, 'Frozen_parameters')
