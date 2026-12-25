"""Quantify balance, overlap, effective sample size and weighted associations."""

from prob import *
from collections import Counter
import re

def process():
    gate()
    balance = []
    diagn = []
    ps = []
    hist = []
    modelinfo = []
    targets = []
    origin = []
    extreme = []
    loo = []
    rv = []
    keychecks = []
    figs = []

    def summary(z):
        v = np.array(z)
        return dict(n=len(z), avg=v.mean(), sd=v.std(), minimum=v.min(), maximum=v.max(), **dict(zip(['p01', 'p05', 'p50', 'p95', 'p99'], np.quantile(v, [0.01, 0.05, 0.5, 0.95, 0.99]))), above5=np.mean(v > 5), above10=np.mean(v > 10), below005=np.mean(v < 0.05))
    for label in ['Legacy', 'Aligned', 'A', 'B']:
        o = prepare(label)
        x, e, c = (o['x'], o['e'], o['c'])
        d = o['d']
        keys = o['keys']
        p1, w1 = stage(o, 's1', log=modelinfo)
        p2, w2 = stage(o, 's2', log=modelinfo)
        for j, t, u, k in [('S1', x, p1, 'eligible'), ('S2', e, p2, 'cc')]:
            incl = t[k].to_numpy()
            start = max(u[incl].min(), u[~incl].min())
            end = min(u[incl].max(), u[~incl].max())
            targets.append(dict(model=label, stage=j, target=len(t), selected=incl.sum(), hospitals=t.site.nunique() if d == 'e' else None, numerator=incl.mean(), support_min=start, support_max=end, in_support=((u >= start) & (u <= end)).sum(), selected_outside=((u < start) | (u > end))[incl].sum()))
            for tit, g in [('Included', u[incl]), ('Excluded', u[~incl])]:
                ps.append(dict(model=label, stage=j, subset=tit, **summary(g)))
                a, edges = np.histogram(g, np.linspace(0, 1, 21))
                for l, n in zip(edges, a):
                    hist.append(dict(model=label, variable=j, scheme=tit, lower=l, n=n, proportion=n / len(g)))
        t = x[x.site.isin(c.site)] if d == 'e' else x
        joint = w1[o['ix1']] * w2[o['ix2']]
        pr = p1[o['ix1']] * p2[o['ix2']]
        assert np.allclose(joint * pr, x.eligible.mean() * e.cc.mean())
        save(pd.DataFrame(dict(i=c.index, pr=pr, weight=joint, p1=p1[o['ix1']], p2=p2[o['ix2']])), 'weights_' + label, D)
        if d == 'e':
            allx = xdata('e').query('land').copy()
            allx['origin'] = allx.origin.replace('', 'Missing')
            allx['p1'] = pd.Series(p1, index=x.index)
            allx['p2'] = pd.Series(p2, index=e.index)
            allx['joint'] = pd.Series(pr, index=c.index)
            allx['w'] = pd.Series(joint, index=c.index)
            for val, g in allx.groupby('origin'):
                z = g[g.w.notna()]
                origin.append(dict(model=label, source=val, candidates=len(g), hospitals=g.site.nunique(), eligible=g.eligible.sum(), complete=g.cc.sum(), events=g.death.sum(), target=g.index.isin(t.index).sum(), p1_mean=g.p1.mean(), p2_mean=g.p2.mean(), joint_mean_cc=z.joint.mean(), weight_mean=z.w.mean(), weight_median=z.w.median(), weight_max=z.w.max(), weight_p95=z.w.quantile(0.95), over5=(z.w > 5).sum(), over10=(z.w > 10).sum()))
            for name, flag in [('All', joint > 0), ('Top percentile', joint >= np.quantile(joint, 0.99)), ('Over five', joint > 5), ('Over ten', joint > 10)]:
                z = c[flag]
                if not len(z):
                    continue
                for key in ['origin', 'unit', 'hospfrom', 'region', 'teaching', 'size', 'site', 'early_missing']:
                    y = z[key] if key not in ['early_missing'] else z[[k for k in keys if k.startswith('early_')]].isna().sum(axis=1)
                    r = y.value_counts()
                    extreme.append(dict(model=label, subset=name, variable=key, n=len(z), categories=len(r), largest_share=r.iloc[0] / len(z), modal='Masked' if key == 'site' or len(z) < 5 else str(r.index[0]), rare_origin=(z.origin == 'Other').sum(), rare_lt20=z.origin.isin(x.origin.value_counts().loc[lambda y: y < 20].index).sum(), early_missing_avg=z[[k for k in keys if k.startswith('early_')]].isna().sum(axis=1).mean()))
            for stageid, t0, k in [('s1', x, 'eligible'), ('s2', e, 'cc')]:
                for i, (train, test) in enumerate(o[stageid][-1]):
                    l = t0.iloc[train]
                    s = l.groupby('site')[k].agg(['sum', 'size'])
                    r = l[k].mean()
                    vec = (l.site.map(s['sum']) - l[k].astype(int) + 5 * r) / (l.site.map(s['size']) - 1 + 5)
                    ii = l.index[::67]
                    err = max((abs(vec.at[n] - (l.loc[(l.site == l.site.at[n]) & (l.index != n), k].sum() + 5 * r) / ((l.site == l.site.at[n]).sum() - 1 + 5)) for n in ii))
                    loo.append(dict(model=label, stage=stageid, fold=i + 1, checked=len(ii), maximum_error=err, unseen_hospital=(~t0.iloc[test].site.isin(s.index)).sum(), fold_overlap=len(set(train) & set(test))))
        variants = [('Joint', t, c, joint)]
        if d == 'm':
            variants += [('S1', x, api.med(e), w1[x.index.get_indexer(e.index)]), ('S2', e, c, w2[o['ix2']])]
            mask = (p1[o['ix1']] >= 0.05) & (p1[o['ix1']] <= 0.95)
            variants.append(('Overlap', x[(p1 >= 0.05) & (p1 <= 0.95)], c[mask], joint[mask]))
        for nm, target, y, wt in variants:
            Z = target[keys].copy()
            Z = pd.concat([Z, Z.loc[:, Z.isna().any()].isna().add_suffix('_missing').astype(float)], axis=1)
            Z = Z.fillna(Z.median()).fillna(0)
            for typ, z in [('Unweighted', np.ones(len(y))), ('Raw', wt), ('1%', wt.clip(*np.percentile(wt, [1, 99]))), ('2.5%', wt.clip(*np.percentile(wt, [2.5, 97.5])))]:
                tag = label + ' ' + nm + ' ' + typ
                row = api.calc(y, d, tag, w=z)[1]
                sm = (np.average(Z.loc[y.index], axis=0, weights=z) - Z.mean()) / Z.std().replace(0, np.nan)
                for k, r in sm.items():
                    balance.append(dict(model=label, stage=nm, scheme=typ, feature=k, SMD=r, target_mean=Z[k].mean(), weighted_mean=np.average(Z.loc[y.index, k], weights=z)))
                diagn.append(dict(model=label, stage=nm, scheme=typ, target_n=len(target), **summary(z), ESS=z.sum() ** 2 / (z @ z), max_smd=sm.abs().max(), mean_smd=sm.abs().mean(), over01=(sm.abs() > 0.1).sum(), over02=(sm.abs() > 0.2).sum(), largest=sm.abs().idxmax(), constant=sm.isna().sum(), origin_other=sm.get('origin_Other'), **{k: row[k] for k in ['OR', 'lo', 'hi', 'risk', 'risk0', 'rd', 'rd_lo', 'rd_hi']}))
                if nm == 'Joint':
                    nums, edges = np.histogram(np.log2(z), np.linspace(-4, 12, 81))
                    assert nums.sum() == len(z), z.max()
                    for l, n in zip(edges, nums):
                        hist.append(dict(model=label, variable='Weight', scheme=typ, lower=l, n=n, proportion=n / len(y)))
                    if typ != 'Unweighted':
                        f = y[['grp', 'death', 'site'] + main].copy()
                        f['site'] = pd.factorize(y.site)[0]
                        f['weight'] = z
                        f.to_csv(D / f'Rwt{len(rv)}.csv', index=False)
                        rv.append(dict(db=d, tag=tag))
                    if label == 'Legacy':
                        a = api.read('Weighted', api.T)
                        b = a[(a.analysis == 'Joint ' + typ) & (a.grp == 2)].iloc[0]
                        osmd = api.read('Balance', api.T)
                        s0 = osmd[(osmd.stage == 'Joint') & (osmd.weight == typ)].set_index('variable').SMD
                        keychecks.append(dict(scheme=typ, OR_error=abs(row['OR'] - b.OR), RD_error=abs(row['rd'] - b.rd), balance_error=(sm - s0).abs().max()))
    save(rv, 'Rwt_list', D)
    for n, z in dict(Weight_effects=api.rows, Weight_fits=api.diag, Selection_folds=modelinfo, Selection_targets=targets, Propensities=ps, Diagnostics=diagn, Weight_balance=balance, Weight_hist21=hist, Origins=origin, Extreme=extreme, LOO=loo, Legacy_check=keychecks).items():
        save(z, n)
    print(pd.DataFrame(diagn).query("stage=='Joint'")[['model', 'scheme', 'target_n', 'ESS', 'maximum', 'max_smd', 'largest', 'over01', 'OR', 'lo', 'hi', 'rd']].round(4).to_string(index=False))
if __name__ == '__main__':
    process()
