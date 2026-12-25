"""Estimate the primary and restricted models, recovery, subgroups and competing risks."""

from model import *
from sklearn.metrics import cohen_kappa_score
from describe import fields, smd, desc, gray
flows = []
tables = []
selections = []
cifs = []
grays = []
status = []
times = []
mat = []
opps = []
match = []
sub = []
balance = []
detail = []
probs = []
support = []
linear = []

def descs(d, x):
    a = x[x.eligible]
    c = x[x.cc]
    counts = json.loads((old / (d + 'flow.json')).read_text())
    labels = ['First ICU per HF hospitalization', 'Adult with age available', 'Outcome and identifiers available', 'Alive and still in ICU after 24 h', 'One eligible stay per patient']
    assert len(counts) == len(labels) and counts[-1] == len(x)
    steps = pd.DataFrame([dict(label=label, n=n, removed=counts[i - 1] - n if i else 0) for i, (label, n) in enumerate(zip(labels, counts))])
    for i, r in steps.iterrows():
        flows.append(dict(db=d, stage=i, step=r.label, n=r.n, removed=r.removed))
    prev = len(x)
    for i, (label, s) in enumerate([('Landmark verified', x[x.land]), ('At least three hours with GCS', x[x.land & (x.hours >= 3)]), ('Span at least 12 hour bins', a), ('Complete covariates', c)], 5):
        flows.append(dict(db=d, stage=i, step=label, n=len(s), removed=prev - len(s), deaths=s.death.sum()))
        prev = len(s)
    for k, l in fields.items():
        r = dict(db=d, variable=k, Characteristic=l, Overall=desc(a, k), Missing=a[k].isna().sum(), Percent_missing=100 * a[k].isna().mean())
        for j, s in a.groupby('grp'):
            r['ABCD'[j]] = desc(s, k)
            r['Available_' + 'ABCD'[j]] = s[k].count()
        tables.append(r)
        for name, q, b in [('Eligibility', a, x[x.land & ~x.eligible]), ('Completeness', c, a[~a.cc])]:
            selections.append(dict(db=d, stage=name, variable=k, selected=desc(q, k), other=desc(b, k), n1=q[k].count(), n0=b[k].count(), smd=smd(q, b, k)))
    for cohort, y in [('Eligible', a), ('Complete', c)]:
        for j, s in y.groupby('grp'):
            status.append(dict(db=d, cohort=cohort, grp=j, n=len(s), death=s.death.sum(), discharge=(s.event == 2).sum(), inpatient=(s.event == 0).sum(), rate=s.death.mean(), late_deaths=((s.expired == 1) & (s.time > 28)).sum()))
            stop = s.drop_time.fillna(s.lastt)
            support.append(dict(db=d, cohort=cohort, grp=j, n=len(s), vent_by_stop=(s.venttime <= stop).sum(), sed_by_stop=(s.sed <= stop).sum(), any_by_stop=(~s.pre).sum(), no_support=s.nosup.sum(), prior_NT=s.ntflag.sum(), dip=(s.minimum < 15).sum(), interim_normal=(s.maximum == 15).sum()))
        if cohort == 'Complete':
            continue
        try:
            grays.append(dict(db=d, **gray(y)))
        except AssertionError:
            grays.append(dict(db=d, chi2=np.nan))
        y[['exitday', 'event', 'grp']].to_csv(D / (d + 'cif.csv'), index=False)
        for j, s in y.groupby('grp'):
            t = np.sort(s.exitday.unique())
            risk = len(s)
            surv = 1
            f = 0.0
            live = 0.0
            tab = pd.crosstab(s.exitday, s.event).reindex(columns=[0, 1, 2], fill_value=0)
            for day in np.unique(np.r_[1, 4, 7, 10, 14, 18, 21, 24, 28, t]):
                dd, ee, aa = tab.loc[day, [1, 2, 0]] if day in tab.index else (0, 0, 0)
                f += surv * dd / risk
                live += surv * ee / risk
                surv *= 1 - (dd + ee) / risk
                cifs.append(dict(db=d, grp=j, day=day, at_risk=risk, death=f, discharge=live, surv=surv))
                risk -= dd + ee + aa
            assert abs(f - s.death.mean()) < 1e-10 and risk == 0
    for k, b in [('A to B', frame(d + 'A').grp), ('Raw to hourly', x.rgrp)]:
        for i in range(-1, 4):
            for j in range(-1, 4):
                mat.append(dict(db=d, comparison=k, source=i, target=j, n=((b == i) & (x.grp == j)).sum()))
    for k, h in [('All', a), ('CC', c), ('Actual span', c[c.rspan >= 12]), ('Windows', c[c.window]), ('4 hours', c[c.hours >= 4]), ('5 hours', c[c.hours >= 5])]:
        match.append(dict(db=d, cohort=k, n=len(h), events=h.death.sum(), agreement=(h.grp == h.rgrp).mean(), kappa=cohen_kappa_score(h.grp, h.rgrp), changed=(h.grp != h.rgrp).sum(), fractional=(h.half > 0).sum(), fractional_first=(h['first'] % 1 > 0).sum(), fractional_last=(h['last'] % 1 > 0).sum(), raw_span_lt12=(h.rspan < 12).sum()))
    for nm, y in [('A', frame(d + 'A')), ('B', x)]:
        for j, s in y[y.eligible].groupby('grp'):
            detail.append(dict(db=d, definition=nm, grp=j, n=len(s), events=s.death.sum(), rate=s.death.mean(), CC=s.cc.sum(), records=s.Nraw.sum(), hours=s.hours.median(), span=s.span.median(), first_median=s['first'].median(), last_median=s['last'].median(), min_median=s.minimum.median()))

def timeaudit(d, x):
    o = raw(d)
    o = o.join(pd.read_pickle(D / (d + 'meta.pkl')))
    o['land'] = x.land
    ab = {'A': o.admit, 'B': o.out - o.dis, 'C': o.out - o.dead, 'D': 24 - (o.dis - o.admit), 'E': 24 - o.dead, 'F': o.last_time - o.dead, 'G': np.maximum(-o.out, o.admit - o.dis), 'H': ((o.expired == 1) != o.dead.notna()).astype(int), 'I': (o.dead - o.dis).abs(), 'J': np.maximum(24 - o.dis, o.admit - 24)}
    flags = pd.DataFrame({k: v >= 0 if k in ['E', 'J'] else v > 1e-08 for k, v in ab.items()})
    flags['J'] |= (o.icuexp == 1) & (o.expired == 0)
    no = ~flags.any(axis=1)
    ok = (o.icu <= o.time + 1 / 24) & o.los.notna()
    for pop, mask in [('V1 CC', x.origcc), ('Candidates', o.age > 0), ('V2 CC', x.cc)]:
        s = o[mask] if pop != 'V2 CC' else x[mask]
        normal = s[no.loc[s.index]]
        for label, fs in [('Multiple', flags), ('Exclusive', flags & flags.cumsum(axis=1).eq(1)), ('Reference', pd.DataFrame({'No anomaly': no, 'V1 excluded': ~ok, 'V1 retained': ok, 'Landmark conflict': ~x.land, 'Death after discharge': o.dead > o.dis, 'Death after discharge under 24 h': (o.dead > o.dis) & (o.dead - o.dis < 24), 'ICU death proxy': o.icuexp == 1}))]:
            for k, w in fs.items():
                y = s[w.loc[s.index]]
                v = (ab[k] if k in ab else o.out - o.time * 24).loc[y.index]
                r = dict(db=d, population=pop, type=label, flag=k, n=len(y), percent=100 * len(y) / len(s), deaths=y.death.sum(), rate=y.death.mean(), LM_conflict=(~y.land).sum(), cutoff_discordant=(((y.dead <= 672) != (y.dis <= 672)) & (y.expired == 1)).sum(), post_death_GCS=(y.last_time > y.dead).sum(), p25=v.quantile(0.25), median=v.median(), p75=v.quantile(0.75), minimum=v.min(), maximum=v.max())
                for j in range(-1, 4):
                    q = y[y.grp == j]
                    r['ABCDU'[j]] = len(q)
                    r['death_' + 'ABCDU'[j]] = q.death.sum()
                times.append(r)
                if len(y) and pop != 'Candidates':
                    for key in main + ['venttimebin', 'sedbin', 'hours', 'death']:
                        balance.append(dict(db=d, pop=pop, type=label, flag=k, variable=key, flagged=desc(y, key), unflagged=desc(normal, key), smd=smd(y, normal, key)))
    for nm, s in [('V1', o[x.origcc]), ('V2', x[x.cc])]:
        for tol in [0, 1, 3, 6, 12, 24]:
            q = s[(s.out - s.time * 24 <= tol + 1e-07) & s.los.notna()]
            calc(q, d, nm + ' tolerance ' + str(tol), check=tol == 1)

def components(d, x, tag):
    for label, f in [('All', x.cc), ('Unsupported', x.cc & x.nosup)]:
        a = x[f & (x.rfirst == 15)].copy()
        e = a.eye1 < 4
        v = a.verbal1 < 5
        m = a.motor1 < 6
        count = e.astype(int) + v + m
        assert (count > 0).equals(a.rlast < 15)
        for title, mask in [('Eye', e), ('Verbal', v), ('Motor', m), ('Eye or motor', e | m), ('Verbal alone', v & ~e & ~m), ('Multiple', count >= 2), ('Any dip', a.rmin < 15)]:
            calc(a.assign(grp=mask.astype(int)), d, tag + ' ' + label + ' ' + title, levels=(0, 1))
        f = np.select([count == 0, count >= 2, e, v], [0, 4, 1, 2], 3)
        calc(a.assign(grp=f), d, tag + ' ' + label + ' mutually exclusive', levels=(0, 1, 2, 3, 4))
        for j, n in enumerate(['Eye only', 'Verbal only', 'Motor only', 'Several'], 1):
            s = a.assign(grp=f)
            calc(s[s.grp.isin([0, j])], d, tag + ' ' + label + ' ' + n + ' vs intact', levels=(0, j))
        calc(a[~(v & ~e & ~m)].assign(grp=(e | m).astype(int)), d, tag + ' ' + label + ' Exclude verbal only', levels=(0, 1))

def recovery(d, x):
    a = x[x.cc & (x.rfirst == 15) & (x.rmin < 15)].copy()
    a.grp = (a.rlast < 15).astype(int)
    a['dip2'] = (15 - a.rmin) ** 2
    a['dip3'] = np.maximum(12 - a.rmin, 0)
    cov = main + ['rmin', 'dip2', 'dip3', 'Nraw', 'rspan', 'mint', 'opp']
    for name, flag in [('All', a.opp >= 0), ('Later', a.opp > 0), ('2h', a.opp >= 2), ('4h', a.opp >= 4)]:
        q = a[flag]
        for label, b in [('Overall', q), ('14', q[q.rmin == 14]), ('13', q[q.rmin == 13]), ('12', q[q.rmin == 12]), ('11 or less', q[q.rmin <= 11])]:
            z = a if label == 'Overall' else a[a.rmin <= 11] if label == '11 or less' else a[a.rmin == int(label)]
            opps.append(dict(db=d, restriction=name, nadir=label, total=len(z), events=z.death.sum(), retained=len(b), deaths=b.death.sum(), excluded=len(z) - len(b), lost_events=z.death.sum() - b.death.sum(), median_opportunity=b.opp.median()))
            calc(b, d, 'Recovery ' + name + ' ' + label, cov if label == 'Overall' else main, levels=(0, 1), keep=label == 'Overall', force=label == 'Overall' and d == 'm')
        calc(q, d, 'Recovery reduced ' + name, basic + ['rmin', 'dip2', 'Nraw', 'rspan', 'mint', 'opp'], levels=(0, 1), force=True)
        calc(q, d, 'Recovery clinical ' + name, main + ['rmin', 'dip2'], levels=(0, 1))

def run(d):
    x = frame(d)
    a = x[x.eligible]
    c = x[x.cc]
    A = frame(d + 'A')
    descs(d, x)
    timeaudit(d, x)
    for tag, cols in models.items():
        calc(c, d, tag, cols, check=True, keep=True)
        s = c[c['first'] == 15]
        calc(s.assign(grp=s.four), d, 'Initial15 ' + tag, cols, pairs=[(1, 0), (2, 0), (3, 0), (2, 1), (3, 1)], check=tag == 'M2', keep=True, force=True)
    calc(A[A.cc], d, 'Version A', check=True)
    calc(a, d, 'All crude', [])
    calc(med(a), d, 'Median')
    for tag, mask in [('Strict windows', c.window), ('Actual span', c.rspan >= 12), ('Four hours', c.hours >= 4), ('Five hours', c.hours >= 5), ('No brain injury', c.brain == 0), ('No arrest', c.arrest == 0), ('No brain or arrest', c.clean), ('No cardiac surgery ICU', c.cardiac == 0), ('Clean and no cardiac ICU', c.clean & (c.cardiac == 0)), ('No ventilation or sedation', c.airfree), ('No support', c.nosup), ('No prior support', c.pre), ('HF restriction', c.hfprior == 1 if d == 'm' else c.hfearly == 1), ('Principal HF', c.principal == 1), ('Non-elective', c.elective == 0), ('No postoperative', c.post == 0), ('Non-surgical', c.surgical == 0), ('Medical ICU', c.medical == 1), ('No neurologic admission', c.neuro == 0), ('No arrest or CPR', c.arrest + c.cpr == 0), ('No timing discrepancy', (c.out <= c.dis) & (c.admit <= 0) & (c.out <= c.time * 24 + 1e-08) & (c.dead.isna() | (c.dis == c.dead))), ('Death and discharge aligned', c.dead.isna() | (c.dead == c.dis)), ('Cardiogenic shock', c.shock == 1), ('Early MAP below 65', c.early_map < 65), ('Vasopressors', c.pressorbin == 1), ('CKD or Cr at least 1.5', (c.ckd == 1) | (c.creat >= 1.5))]:
        q = c[mask]
        r = calc(q, d, tag, check=tag in ['Strict windows', 'No brain or arrest', 'No postoperative', 'No ventilation or sedation'])
        if r[0]['mode'] != 'Requested':
            calc(q[q.grp.isin([0, 2])], d, tag + ' initial 15', levels=(0, 2))
    calc(c.assign(grp=c.rgrp), d, 'Raw integer', check=True)
    calc(c[c.rspan >= 12].assign(grp=c.rgrp), d, 'Raw 12h')
    calc(c.assign(grp=c.grp.mask((c.grp == 0) & (c.minimum < 15), 4)), d, 'Only 15 reference', levels=(0, 1, 2, 3, 4))
    calc(c[c['first'] == 15], d, 'Initial normal', levels=(0, 2))
    q = c[c['first'] < 15]
    calc(q.assign(grp=q.grp - 1), d, 'Initial low', main + ['first'], levels=(0, 2))
    b = a.copy()
    for k in vitals:
        b[k] = b['early_' + k]
    calc(b.dropna(subset=main), d, 'Six hour vitals')
    for key in ['old', 'male', 'af']:
        s = c[c['first'] == 15]
        b, V, _ = fit(s, d, main, (2,), inter=key)
        p = 2 * norm.sf(abs(b[-1]) / np.sqrt(V[-1, -1]))
        for j in [0, 1]:
            z = s[s[key] == j]
            L = np.zeros_like(b)
            L[1] = 1
            L[-1] = j
            v = L @ b
            se = np.sqrt(L @ V @ L)
            sub.append(dict(db=d, variable=key, level=j, n=len(z), deaths=z.death.sum(), nC=(z.grp == 2).sum(), deathC=z[z.grp == 2].death.sum(), OR=np.exp(v), lo=np.exp(v - 1.96 * se), hi=np.exp(v + 1.96 * se), p=2 * norm.sf(abs(v / se)), interaction=p))
    q = c.copy()
    knots = []
    for k in ['age'] + vitals + labs:
        t = np.unique(q[k].quantile([0.1, 0.5, 0.9]))
        for i, cut in enumerate(t):
            key = k + '_hinge' + str(i)
            q[key] = (q[k] - cut).clip(lower=0)
            knots.append(key)
        linear.append(dict(db=d, variable=k, knots=', '.join(map(str, t))))
    calc(q, d, 'Spline covariates', main + knots, force=True, keep=True)
    recovery(d, x)
    if d == 'm':
        components(d, A, 'A')
        components(d, x, 'B')
        for k, b in [('Acute HF code', c.acute == 1), ('Chronic only', (c.chronic == 1) & (c.acute == 0))]:
            calc(c[b], d, k)
        q = c.join(pd.read_pickle(D / 'severity.pkl'))
        s1 = basic + binary + ['sofa']
        s2 = s1 + ['hr', 'rr', 'hgb', 'na', 'k', 'glu', 'wbc']
        calc(q, d, 'SOFA S1', s1, check=True, keep=True)
        calc(q, d, 'SOFA S2', s2, check=True, keep=True)
        calc(q[q.measured >= 4], d, 'SOFA four domains', s2)
        calc(q[q.measured == 5], d, 'SOFA all measured', s2)
        calc(q, d, 'SOFA missingness', s2 + ['measured'])
        q = c.copy()
        q[binary[2:]] = pd.read_pickle(D / 'past.pkl').loc[q.index, binary[2:]]
        calc(q, d, 'Historical codes only', check=True)
    else:
        z = frame('eL')
        calc(z[z.cc], d, 'Matched triples', check=True)
        components(d, z, 'Linked')
        calc(c[c.hfprior == 1], d, 'Primary diagnosis tree')
    print(d, 'done', len(rows), flush=True)
if __name__ == '__main__':
    for d in 'me':
        run(d)
    finish('Associations')
    for k, r in dict(Flow=flows, Baseline=tables, Selection=selections, CIF=cifs, Gray=grays, Outcomes=status, Timing=times, Timing_SMD=balance, Transitions=mat, Opportunity=opps, Agreement=match, Subgroups=sub, Definitions=detail, Support=support, Nonlinearity=linear).items():
        save(r, k)
