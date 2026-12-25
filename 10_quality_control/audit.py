"""Check independent SQL counts, model fits, imputation and numerical precision."""

from model import *
from describe import fields
import sqlite3, ast, platform, importlib.metadata as im
checks = []
coh = []
oldvs = []
mis = []
flow = []
v1coef = []
origs = []
tim = []
mix = []
mainrows = []

def ck(test, want, got, ok=True, action='—', state=None):
    checks.append(dict(Check=test, Expected=str(want), Observed=str(got), Status=state or ('PASS' if ok else 'FAIL'), Action=action))
assoc = read('Associations')
s = read('Weighted')
rr = read('R_check', Q)
gray = read('Gray_check', Q)
for d in 'me':

    def test(k, w, g, cond=True):
        ck(names[d] + ' ' + k, w, g, cond)
    x = frame(d)
    a = x[x.eligible]
    c = x[x.cc]
    o = raw(d)
    o = o[o.eligible].dropna(subset=main)
    S = select(d)
    test('unique stays and admissions', 'one per person', len(x), len(x) == len(S) == len({j['h'] for j in S.values()}) and x.index.is_unique)
    if d == 'm':
        nunique = len({r[0] for r in mimic('icu/icustays') if int(r[2]) in S})
    else:
        nunique = len({r[28] for r in eicu('patient') if int(r[0]) in S})
    test('patient IDs', len(x), nunique, nunique == len(x))
    test('age', '18 to 90', f'{int(x.age.min())} to {int(x.age.max())}', x.age.between(18, 90).all())
    con = sqlite3.connect(':memory:')
    x[['first', 'last', 'expired', 'dis', 'dead', 'hours', 'span', 'admit', 'out', 'cc', 'grp', 'event']].to_sql('candidate', con, index=False)
    sql = pd.read_sql_query(Path(__file__).with_name('check.sql').read_text(), con)
    sql['db'] = d
    coh.append(sql)
    con.close()
    test('independent SQL counts and events', 'No differences', sql.disagreements.sum(), sql.disagreements.sum() == 0 and sql.cc.sum() == len(c) and (sql.cc_deaths.sum() == c.death.sum()) and (sql.n.sum() == len(a)) and (sql.deaths.sum() == a.death.sum()))
    flow1 = read('Flow').query('db==@d')
    test('balanced flow', 'No losses unaccounted', flow1.removed.sum(), flow1.n.iloc[0] - flow1.removed.sum() == len(c) and (flow1.n.diff().fillna(0) == -flow1.removed).all())
    test('Landmark and exposure', 'No violations', sum((a.dis <= 24) | (a.out <= 24) | (a.dead <= 24) | (a.admit >= 24)), (a.land & (a.lastt < 24) & (a.firstt >= 0) & (a.hours >= 3) & (a.span >= 12) & (a.firstt <= a.mint) & (a.lastt >= a.mint)).all())
    test('GCS domain and ordering', '3 to 15, nadir valid', len(a), (a.minimum.between(3, 15) & (a.minimum <= a['first']) & (a.minimum <= a['last']) & (a.maximum <= 15) & (a.rmin <= a.rfirst) & (a.rmin <= a.rlast)).all())
    test('events after day 28', 'No target deaths', int(a.loc[a.time > 28, 'death'].sum()), (a.exitday <= 28).all() and (a.time > 1).all() and (not a.loc[a.time > 28, 'death'].any()) and ((a.event == 1) == (a.death == 1)).all())
    test('competing outcomes', 'Mutually exclusive', len(a), sql[['deaths', 'discharge', 'inpatient']].sum().sum() == len(a))
    test('group transitions', len(x), int(read('Transitions').query('db==@d and comparison=="A to B"').n.sum()), read('Transitions').query('db==@d and comparison=="A to B"').n.sum() == len(x))
    h = assoc[(assoc.db == d) & assoc.analysis.isin(models)]
    test('fixed analysis set', 'Four models', h.analysis.nunique(), (h.total == len(c)).all() and (h.deaths == c.death.sum()).all() and (len(h) == 12))
    g = gray.query('db==@d').iloc[0]
    test('AJ endpoint and Gray vs R', 'Error <1e-6', f'{g.endpoint_error:.2g} / {g.delta:.2g}', max(g.delta, g.endpoint_error) < 1e-06)
    r = rr[rr.db == d].select_dtypes('number').max().max()
    test('R coefficients, OR, CI, P, risk and RD', 'Max error <1e-5', f'{r:.3g}', r < 1e-05)
    vv = read(d + '_MI_distribution')
    tr = read(d + '_MI_trace')
    test('PMM donors', '50 chains, 8 cycles, values in range', tr.chain.nunique(), tr.chain.nunique() == 50 and tr.step.nunique() == 8 and (vv.imputed_min >= vv.observed_min - 1e-06).all() and (vv.imputed_max <= vv.observed_max + 1e-06).all() and read(d + '_MI_fits').converged.all())
    v = read('Prediction_check', Q).query('db==@d')
    test('AUC and Brier independent calculations', '<1e-10', v.auc_error.max(), max(v.auc_error.max(), v.brier_error.max()) < 1e-10)
    test('support timing', 'No prior record in restricted group', c.pre.sum(), not (c.pre & (c[['venttime', 'sed', 'sed2', 'nttime', 'procstart']].min(axis=1) <= c.drop_time.fillna(c.lastt))).any())
    for label, y in [('Candidates', x), ('V1 CC', x[x.origcc]), ('V2 CC', c)]:
        for reason, mask in [('Out > death + 1 h', y.out > y.dead + 1), ('Admission at or after 24 h', y.admit >= 24), ('Discharge at or before 24 h', y.dis <= 24), ('ICU out > live discharge + 1 h', (y.out > y.dis + 1) & (y.expired == 0)), ('Hospital duration <24 h', y.dis - y.admit < 24), ('Death vs discharge >1 h', (y.dead - y.dis).abs() > 1), ('GCS before hospital admission', y.firstt < y.admit), ('Death on day 28 boundary', y.dead == 672), ('Death at landmark', y.dead == 24)]:
            t = y[mask]
            tim.append(dict(db=d, set=label, reason=reason, n=len(t), events=t.death.sum(), median_exit_lag_h=(t.out - t.time * 24).median()))
    for grp, z in a.groupby('grp'):
        for key in main + ['lact', 'alb', 'bmi', 'temp', 'mg', 'phos', 'cl', 'bicarb']:
            mis.append(dict(db=d, grp=grp, variable=key, n=len(z), missing=z[key].isna().sum(), pct=z[key].isna().mean() * 100))
    patterns = a[main].isna().apply(lambda row: ', '.join(row.index[row]) or 'Complete', axis=1)
    for pat, n in patterns.value_counts().items():
        mix.append(dict(db=d, pattern=pat, n=n))
save(mis, 'Missing_by_group')
save(mix, 'Missing_patterns')
save(pd.concat(coh), 'cohort_counts_v2_0')
save(tim, 'Time_causes')
for key in ['Associations', 'Weighted']:
    t = read(key + '_diagnostics')
    u = t[t['mode'] != 'Descriptive']
    v = read(key).dropna(subset=['OR'])
    ck(key + ' fits', 'Convergence, finite coefficients and condition number', len(u), u.converged.astype(bool).all() and u.max_beta.max() < 18 and (u.cond.max() < 10000000000.0))
    ck(key + ' inference', 'P/CI and OR/RD consistent', len(v), ((v.lo > 1) | (v.hi < 1) == (v.p < 0.05)).all() and ((v.OR - 1) * v.rd > 0).all() and v.risk.between(0, 1).all())
ck('Prediction and selection iterations', 'Below maxima', read('Prediction_fits').iterations.max(), read('Prediction_fits').iterations.max() < 1000 and read('Selection_fits').iterations.max() < 1000)
ck('Resampling', '500 refits, 2000 prediction draws', str([read('IPSW_bootstrap').replicates.min(), read('Prediction_delta').replicates.min()]), read('IPSW_bootstrap').replicates.min() == 500 and read('Prediction_delta').replicates.min() == 2000)
ck('SOFA domain limits', '0 to 20', pd.read_pickle(D / 'severity.pkl').sofa.max(), pd.read_pickle(D / 'severity.pkl').sofa.between(0, 20).all())
ck('Raw numeric extractions', 'No parser errors', ','.join((Path('17_Logs/extract2_' + j + '.log').read_text().strip().split()[-1] for j in ['chart', 'nurse', 'lab'])), all((Path('17_Logs/extract2_' + j + '.log').read_text().strip().endswith(' 0') for j in ['chart', 'nurse', 'lab'])))
save(checks, 'QA', Q)
if any((c['Status'] != 'PASS' for c in checks)):
    raise RuntimeError('Review failed tests in cohort/05_QA/QA.csv')
