"""Compare assessment rules on common support with paired patient resampling."""

from prob import *
from sklearn.metrics import cohen_kappa_score
from describe import desc, smd, bins

def bootpair():
    rng = np.random.default_rng(20261224)
    return

def initpair():
    global matrices
    matrices = []
    for d in ['mA', 'm']:
        a = xdata(d)
        x = a[xdata('m').cc]
        Z = x[main].to_numpy(float)
        G = np.column_stack([(x.grp == j).astype(int) for j in [1, 2, 3]])
        matrices.append((np.column_stack([np.ones(len(x)), G, (Z - Z.mean(0)) / Z.std(0)]), G, x.death.to_numpy()))

def repeat(j):
    n = len(matrices[0][0])
    w = np.bincount(np.random.default_rng(20261224 + j).integers(n, size=n), minlength=n)
    try:
        return np.subtract(fit_fast(*matrices[1], w), fit_fast(*matrices[0], w))
    except (ValueError, np.linalg.LinAlgError):
        return None

def run():
    from concurrent.futures import ProcessPoolExecutor
    gate()
    A = xdata('mA')
    B = xdata('m')
    assert A.index.equals(B.index)
    x, cols = design('m')
    v = x.index
    x['status'] = np.select([x.origelig & x.eligible, x.origelig, x.eligible], ['Both', 'Lost', 'Gained'], 'Neither')
    x['raw_n'] = A.Nraw.fillna(0)
    x['valid_n'] = x.Nraw.fillna(0)
    x['raw_h'] = A.hours.fillna(0)
    x['valid_h'] = x.hours.fillna(0)
    x['ntshare'] = (x.raw_n - x.valid_n) / x.raw_n.replace(0, np.nan)
    units = [k for k in cols if k.startswith('unit_')]
    bins.extend(units + ['post', 'acute', 'chronic', 'principal', 'ntflag', 'expired', 'airwaybin', 'nmb', 'ventproc'])
    ref = x[x.status == 'Both']
    sets = []
    bal = []
    for label in ['Both', 'Lost', 'Neither', 'Gained']:
        a = x[x.status == label]
        sets.append(dict(status=label, n=len(a), events=a.death.sum(), rate=a.death.mean(), hospital_deaths=a.expired.sum(), hospital_rate=a.expired.mean(), nt_assessments=(a.raw_n - a.valid_n).sum(), total_assessments=a.raw_n.sum(), nt_prop=(a.raw_n - a.valid_n).sum() / max(1, a.raw_n.sum())))
        if len(a):
            for k in main + units + 'principal acute chronic post early_hr early_map early_spo early_rr early_creat early_hgb early_bun early_wbc airwaybin venttimebin ventproc sedbin pressorbin nmb rrt ntflag raw_n valid_n raw_h valid_h ntshare death expired'.split():
                bal.append(dict(status=label, feature=k, summary=desc(a, k), available=a[k].count(), ref_summary=desc(ref, k), SMD_vs_Both=smd(a, ref, k)))
    save(sets, 'Validity_selection')
    save(bal, 'Validity_profiles')
    common = A.cc & B.cc
    assert (B.cc == common).all()
    a = A[common]
    c = B[common]
    assert a[main + ['death', 'time', 'event']].equals(c[main + ['death', 'time', 'event']])
    groups = []
    score = []
    matrix = []
    summary = []
    for n, y in zip('ABCD', [A[A.cc], a, c, B[B.cc]]):
        api.calc(y, 'm', n, check=True)
        for j, z in y.groupby('grp'):
            groups.append(dict(analysis=n, grp=j, n=len(z), events=z.death.sum(), mortality=z.death.mean(), first_mean=z['first'].mean(), last_mean=z['last'].mean(), nadir_mean=z.minimum.mean()))
    for key, x1, x2 in [('Common CC', a, c), ('Common eligible', A[B.eligible], B[B.eligible]), ('Landmark', A[B.land], B[B.land])]:
        for j in range(-1, 4):
            for k in range(-1, 4):
                z = x1[(x1.grp == j) & (x2.grp == k)]
                matrix.append(dict(cohort=key, original=j, valid=k, n=len(z), events=z.death.sum()))
        if key == 'Landmark':
            continue
        summary.append(dict(cohort=key, n=len(x1), deaths=x1.death.sum(), same=(x1.grp == x2.grp).sum(), changed=(x1.grp != x2.grp).sum(), agreement=(x1.grp == x2.grp).mean(), kappa=cohen_kappa_score(x1.grp, x2.grp)))
        for f in ['first', 'last', 'minimum']:
            d = x2[f] - x1[f]
            score.append(dict(cohort=key, score=f, original_mean=x1[f].mean(), valid_mean=x2[f].mean(), change=d.mean(), higher=(d > 0).sum(), same=(d == 0).sum(), lower=(d < 0).sum()))
    save(groups, 'ABCD_groups')
    save(api.rows, 'ABCD_models')
    save(matrix, 'ABCD_matrix')
    save(summary, 'ABCD_agreement')
    save(score, 'ABCD_scores')
    print(sets, summary, flush=True)
    path = D / 'paired.json'
    arr, tries = json.loads(path.read_text()) if path.exists() else ([], 0)
    with ProcessPoolExecutor(max_workers=3, initializer=initpair) as pool:
        while len(arr) < 2000 and tries < 2200:
            for r in pool.map(repeat, range(tries, tries + 2000 - len(arr)), chunksize=10):
                tries += 1
                if r is not None:
                    arr.append(r)
                if tries % 100 == 0 or len(arr) == 2000:
                    tmp = path.with_suffix('.tmp')
                    tmp.write_text(json.dumps([np.array(arr).tolist(), tries]))
                    tmp.replace(path)
                    print(tries, flush=True)
    ci = np.quantile(arr, [0.025, 0.975], axis=0)
    z = pd.DataFrame(api.rows).query('grp==2').set_index('analysis')
    save([dict(metric=k, delta=z.at['C', col] - z.at['B', col], lo=ci[0, j], hi=ci[1, j], attempts=tries, completed=len(arr), failures=tries - len(arr)) for j, (k, col) in enumerate([('Beta / log OR', 'beta'), ('Risk difference', 'rd')])], 'Paired_bootstrap')
if __name__ == '__main__':
    run()
