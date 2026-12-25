"""Reconstruct five non-neurological SOFA domains for the MIMIC-IV analyses."""

from common import *

def add(x):
    a = pd.read_csv(D / 'lab.csv.gz', names='i t st tag spec txt'.split(), dtype={'txt': str})
    a = a[a.t.between(0, 86399) & a.st.between(0, 86399)].copy()
    a['v'] = pd.to_numeric(a.txt, errors='coerce')
    z = pd.DataFrame(index=x.index)
    for j, k, l, h, agg in [(50912, 'Cr', 0.1, 40, 'max'), (50885, 'Bili', 0, 100, 'max'), (51265, 'Platelets', 1, 2000, 'min')]:
        z[k] = a[(a.tag == j) & a.v.between(l, h)].groupby('i').v.agg(agg)
    r = read('urine', D)
    z['Urine'] = r[r.val.abs() <= 5000].groupby('i').val.sum(min_count=1)
    z['Urine'] = z.Urine.where(z.Urine.between(0, 30000))
    v = pd.read_csv(old / 'mchart.gz', names='i t tag val nt'.split())
    z['MAP'] = v[v.tag.isin([220052, 220181]) & v.val.between(25, 200)].groupby('i').val.min()
    b = a[(a.tag == 50821) & a.v.between(10, 800) & a.spec.isin(a[(a.tag == 52033) & (a.txt == 'ART.')].spec)][['i', 't', 'spec', 'v']].copy()
    fi = a[a.tag == 50816].set_index('spec').v
    fi = fi.where(fi > 1, fi * 100)
    b['lab'] = b.spec.map(fi[fi.between(21, 100)].groupby(level=0).median())
    c = pd.read_pickle(D / 'resp.pkl')
    f = c[c.tag == 223835][['i', 't', 'val']].copy()
    f['val'] = f.val.where(f.val > 1, f.val * 100)
    f = f[f.val.between(21, 100)].groupby(['i', 't']).val.median().reset_index()
    b = pd.merge_asof(b.sort_values('t'), f.sort_values('t'), by='i', on='t', direction='backward', tolerance=14400)
    b['pf'] = 100 * b.v / b.lab.fillna(b.val)
    proc = read('ventproc', D)
    p = b.reset_index().merge(proc.rename(columns={'t': 'start'}), on='i')
    b['vent'] = b.index.isin(p.loc[(p.t >= p.start) & (p.t < p.end), 'index'])
    b['score'] = np.select([(b.pf < 100) & b.vent, (b.pf < 200) & b.vent, b.pf < 300, b.pf < 400], [4, 3, 2, 1], 0)
    z['Resp'] = b[b.pf.notna()].groupby('i').score.max()
    z['Coag'] = np.select([z.Platelets < t for t in [20, 50, 100, 150]], [4, 3, 2, 1], 0)
    z['Liver'] = np.select([z.Bili >= t for t in [12, 6, 2, 1.2]], [4, 3, 2, 1], 0)
    z['Renal'] = np.select([(z.Cr >= 5) | (z.Urine < 200), (z.Cr >= 3.5) | (z.Urine < 500), z.Cr >= 2, z.Cr >= 1.2], [4, 3, 2, 1], 0)
    cat = x[['epi', 'norepi']].max(axis=1)
    z['CV'] = np.select([(cat > 0.1) | (x.dop > 15), (cat > 0) | (x.dop > 5), (x.dop > 0) | (x.dob > 0), z.MAP < 70], [4, 3, 2, 1], 0)
    z.loc[z.MAP.isna() & z.CV.eq(0), 'CV'] = np.nan
    z.loc[z.Cr.isna() & z.Urine.isna(), 'Renal'] = np.nan
    z.loc[z.Platelets.isna(), 'Coag'] = np.nan
    z.loc[z.Bili.isna(), 'Liver'] = np.nan
    items = ['Resp', 'Coag', 'Liver', 'Renal', 'CV']
    z['sofa'] = z[items].fillna(0).sum(axis=1)
    z['measured'] = z[items].count(axis=1)
    assert z.sofa.between(0, 20).all() and z[items].fillna(0).stack().between(0, 4).all()
    z.to_pickle(D / 'severity.pkl')
    save(z[x.cc].describe().T.assign(missing=z[x.cc].isna().sum()).rename_axis('component').reset_index(), 'SOFA_summary')
    save(z.loc[x.cc, items].fillna(-1).apply(lambda a: a.value_counts()).rename_axis('score').reset_index(), 'SOFA_counts')
    print('Blood gases', len(b), b.lab.count(), b.pf.count(), b.vent.sum())
    print(z[x.cc].describe().round(2))
if __name__ == '__main__':
    add(frame('m'))
