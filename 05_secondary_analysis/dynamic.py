"""Reconstruct the observed profiles and bootstrap each interval separately."""

from base import *
from zipfile import ZipFile
import gzip
api = oldmod()
from stream import select, source

def run():
    gate()
    result = []
    status = []
    flow = []
    idcheck = []
    for d in 'me':
        x = xdata(d)
        A = xdata(d + 'A')
        s = select(d)
        assert len(s) == len(x)
        keys = np.array(list(s))
        stay = {u: j for j, u in enumerate(s)}
        ids = {}
        adm = {}
        with source(d, 'icu/icustays' if d == 'm' else 'patient') as handle:
            import io
            rdr = csv.reader(io.TextIOWrapper(handle))
            next(rdr)
            for r in rdr:
                u = int(r[2] if d == 'm' else r[0])
                if u not in stay:
                    continue
                i = stay[u]
                ids[i] = r[0] if d == 'm' else r[28]
                adm[i] = r[1]
                if d == 'e':
                    assert x.origin.at[i] == r[19]
                assert np.isclose(x.out.at[i], x.icu.at[i] * 24)
        assert len(set(ids.values())) == len(set(adm.values())) == len(stay) == len(ids)
        idcheck.append(dict(db=d, patients=len(set(ids.values())), stays=len(stay), admissions=len(set(adm.values())), common=(A.cc & x.cc).sum(), covariates_match=A.loc[x.cc, api.main + ['event', 'time']].equals(x.loc[x.cc, api.main + ['event', 'time']]), admit_errors=(x.land & (x.admit >= 24)).sum()))
        rows = pd.read_csv(src / ('chart.csv.gz' if d == 'm' else 'nurse.csv.gz'), names=('i t st tag txt v warn' if d == 'm' else 'i t st tag txt').split(), keep_default_na=False, dtype={'txt': str})
        a = rows[rows.t.between(0, 86399) & rows.st.between(0, 86399)].copy()
        if d == 'm':
            ranges = {220739: 4, 223900: 5, 223901: 6}
            a = a[(a.warn != 1) & a.tag.isin(ranges)].copy()
            a['v'] = pd.to_numeric(a.v, errors='coerce')
            a = a[a.v.between(1, a.tag.map(ranges)) & a.v.mod(1).eq(0)]
            a['nt'] = a.txt.str.contains('ET/|trach|intubat|endotracheal|ett|unable|not testable|1T', case=False)
            q = a.groupby(['i', 't', 'tag']).v.agg(['min', 'max'])
            q = q[q['min'] == q['max']]['min'].unstack().dropna()
            z = pd.DataFrame({'gcs': q.sum(axis=1), 'valid': ~a.groupby(['i', 't']).nt.max().reindex(q.index), 'entry': a.groupby(['i', 't']).st.max().reindex(q.index)}).reset_index()
        else:
            a = a[a.tag == 'GCS Total'].copy()
            a['v'] = pd.to_numeric(a.txt, errors='coerce')
            a = a[a.v.between(3, 15) & a.v.mod(1).eq(0)]
            z = a.groupby(['i', 't']).agg(gcs=('v', 'min'), maximum=('v', 'max'), entry=('st', 'max')).reset_index()
            z['valid'] = z.gcs == z.maximum
        z = z[z.valid & z.i.isin(x.index[x.eligible])].copy()
        z['db'] = d
        z['stay'] = keys[z.i]
        z['person'] = z.i.map(ids)
        z['admission'] = z.i.map(adm)
        z['hour'] = z.t / 3600
        for k in ['grp', 'four', 'venttimebin', 'airwaybin', 'sedbin', 'cc']:
            z[k] = z.i.map(x[k])
        z.loc[~z.grp.isin([0, 2]), 'four'] = -1
        assert z.groupby('i').gcs.size().eq(x.loc[x.eligible, 'Nraw']).all()
        for width in [1, 2, 4]:
            z['bin' + str(width)] = z.t // (width * 3600)
            a = z.groupby(['i', 'bin' + str(width)]).gcs.median().rename('score').reset_index()
            a['grp'] = a.i.map(x.grp)
            if width == 1:
                y = a.groupby('i').score
                for f, h in [('first', y.first()), ('last', y.last()), ('minimum', y.min()), ('hours', y.size())]:
                    assert np.array_equal(x.loc[h.index, f], h)
            for j in range(4):
                count = (x.eligible & (x.grp == j)).sum()
                for t in range(24 // width):
                    h = a[(a.grp == j) & (a['bin' + str(width)] == t)].score.to_numpy()
                    n = len(h)
                    assert n <= count
                    r = dict(db=d, width=width, grp=j, start=t * width, mid=(t + 0.5) * width, total=count, n=n, coverage=n / count, missing=count - n)
                    if n:
                        rng = np.random.default_rng(12000 + 1000 * (d == 'e') + width * 100 + j * 24 + t)
                        scores, numbers = np.unique(h, return_counts=True)
                        boots = rng.multinomial(n, numbers / n, 2000) @ scores / n
                        lo, hi = np.quantile(boots, [0.025, 0.975])
                        q = np.quantile(h, [0.25, 0.5, 0.75])
                        r.update(mean=h.mean(), sd=h.std(ddof=1), p25=q[0], median=q[1], p75=q[2], lt15=(h < 15).mean(), le13=(h <= 13).mean(), le8=(h <= 8).mean(), lo=lo, hi=hi, normal=(h == 15).mean(), mild=((h > 13) & (h < 15)).mean(), moderate=((h > 8) & (h <= 13)).mean(), severe=(h <= 8).mean())
                    result.append(r)
        z.to_pickle(D / (d + '_long.pkl'))
        status.append(dict(db=d, records=len(z), patients=z.i.nunique(), valid=z.valid.sum(), min_hour=z.hour.min(), max_hour=z.hour.max(), late=(z.entry >= 86400).sum(), duplicates=z.duplicated(['i', 't']).sum(), invalid=(~z.gcs.between(3, 15)).sum()))
    save(result, 'Dynamic')
    save(status, 'Dynamic_QA')
    save(idcheck, 'Identifiers_QA')
    r = pd.DataFrame(result)
    q = r.groupby(['db', 'width', 'grp']).agg(min_n=('n', 'min'), median_n=('n', 'median'), min_coverage=('coverage', 'min'), max_coverage=('coverage', 'max'), median_at_ceiling=('median', lambda s: sum(s == 15)), max_CI_width=('hi', lambda s: (s - r.loc[s.index, 'lo']).max())).reset_index()
    save(q, 'Bin_support')
    print(q[q.width == 2].to_string(index=False), flush=True)
if __name__ == '__main__':
    run()
