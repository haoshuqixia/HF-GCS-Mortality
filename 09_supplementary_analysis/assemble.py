"""Combine derived tables and compute the display-specific projections."""

from base import *
import shutil

def save_master(R):
    z = {k: a.astype(object).where(pd.notna(a), None).to_dict('records') for k, a in R.items()}
    (P / 'results.json').write_text(json.dumps(z, ensure_ascii=False, allow_nan=False))

def generate():
    gate()
    for p in (b / '14_Tables').glob('*.csv'):
        if not p.stem.startswith(('Table_', 'Notes')):
            shutil.copyfile(p, T / p.name)
    for n in ['R_check', 'Gray_check', 'Prediction_check', 'QA']:
        shutil.copyfile(b / '05_QA' / (n + '.csv'), T / ('V20_' + n + '.csv'))
    R = {p.stem: read(p.stem) for p in T.glob('*.csv')}
    a = R['Associations']
    o = R['Outcomes']
    R['Primary'] = a[a.analysis.isin(['Crude', 'M1', 'M2', 'M3'])]
    R['Four'] = a[a.analysis.str.startswith('Initial15 ')]
    R['MI50'] = pd.concat([R['m_MI'], R['e_MI']])
    for key, tag in [('Risk', 'M2'), ('Risk15', 'Initial15 M2')]:
        rs = []
        for d in 'me':
            g = a[(a.db == d) & (a.analysis == tag) & (a.ref == 0)]
            for j in range(4):
                t = g[g.grp == max(1, j)].iloc[0]
                k = 'risk' if j else 'risk0'
                n = t.n if j else t.n0
                ev = t.events if j else t.d0
                rs.append(dict(db=d, grp=j, n=n, events=ev, rate=ev / n, risk=t[k], low=t[k + '_lo'], high=t[k + '_hi'], OR=t.OR if j else 1.0, lo=t.lo if j else None, hi=t.hi if j else None, p=t.p if j else None, holm=t.holm if j else None, rd=t.rd if j else 0, rd_lo=t.rd_lo if j else None, rd_hi=t.rd_hi if j else None))
        R[key] = pd.DataFrame(rs)
    R['Fig2'] = R['Risk'].copy()
    R['Fig2']['first'] = np.where(R['Fig2'].grp % 2 == 0, '15', '<15')
    R['Fig2']['last'] = np.where(R['Fig2'].grp < 2, '15', '<15')
    for k in ['first', 'last']:
        R['Fig2'][k + '_n'] = R['Fig2'].groupby(['db', k]).n.transform('sum')
    rec = R['ABCD_matrix']
    rec = rec[(rec.cohort == 'Landmark') & (rec.original >= 0)]
    rs = []
    for k, z in rec.groupby('original'):
        rs.append(dict(grp=k, n=z.n.sum(), same=z[z.valid == k].n.sum(), changed=z[(z.valid >= 0) & (z.valid != k)].n.sum(), lost=z[z.valid == -1].n.sum()))
    R['Reclass'] = pd.DataFrame(rs)
    ks = ['M2', 'MI50', 'Strict windows', 'Raw integer', 'No brain or arrest', 'No postoperative', 'No ventilation or sedation', 'No prior support', 'SOFA S2', 'IPSW', 'V2 tolerance 1']
    rows = []
    for d in 'me':
        for j, k in enumerate(ks):
            if k == 'IPSW':
                k = ('A' if d == 'm' else 'Aligned') + ' Joint 1%'
                s = R['Weight_effects']
            elif k == 'MI50':
                s = R['MI50']
            else:
                s = a
            y = s[(s.db == d) & (s.grp == 2) & (s.analysis == k)]
            t = dict(db=d, order=j, analysis=k)
            if len(y):
                t.update(y.iloc[0][['total', 'deaths', 'OR', 'lo', 'hi', 'p', 'rd', 'rd_lo', 'rd_hi']].to_dict())
            else:
                assert d == 'e' and k == 'SOFA S2'
            rows.append(t)
    R['Fig6'] = pd.DataFrame(rows)
    for key, k in [('Components', '^(?:A |B |Linked )'), ('Recovery', '^Recovery '), ('SOFA', '^SOFA '), ('HF', 'HF|elective|shock|arrest|cardiac|neurologic|surgical|postoperative|Vasopressors|Early MAP|CKD|brain|Medical ICU|Primary diagnosis|Historical')]:
        R[key] = a[a.analysis.str.contains(k)]
    R['Time_models'] = a[a.analysis.str.contains('tolerance') & (a.grp == 2)]
    R['Missing'] = pd.concat([R['missing_' + d] for d in 'me'])
    R['Diagnostics_show'] = R['Diagnostics'].query("stage=='Joint'")
    u = R['Weight_balance'].query("stage=='Joint'").copy()
    u['peak'] = u.groupby(['model', 'feature']).SMD.transform(lambda s: s.abs().max())
    pick = []
    for label, g in u.groupby('model'):
        top = g.drop_duplicates('feature').nlargest(17, 'peak').feature.tolist()
        if label in ['Legacy', 'Aligned'] and 'origin_Other' not in top:
            top.append('origin_Other')
        pick.append(g[g.feature.isin(top)])
    R['Love'] = pd.concat(pick)
    for k, t in [('M', 'm'), ('E', 'e')]:
        x = xdata(t).query('eligible')
        z = R['Baseline']
        z = z[z.db == t].copy()

        def des(s):
            q = s.quantile([0.25, 0.5, 0.75])
            return f'{q[0.5]:.1f} ({q[0.25]:.1f}–{q[0.75]:.1f})'
        for name, key in [('Time span, hour bins', 'span'), ('Valid assessments', 'Nraw')]:
            row = dict(db=t, variable=key, Characteristic=name, Overall=des(x[key]), Missing=0, Percent_missing=0)
            for i, s in x.groupby('grp'):
                row['ABCD'[i]] = des(s[key])
                row['Available_' + 'ABCD'[i]] = len(s)
            z = pd.concat([z, pd.DataFrame([row])])
        R['Table1' + k] = z[z.variable.isin('age male ed postop af htn dm ckd cad stroke copd dementia hr map rr spo creat bun na k hgb plt wbc glu venttimebin sedbin pressorbin Nraw hours span'.split())]
    for k, n in {'Flow': 'cohort_flow', 'Outcomes': 'cohort_summary', 'Fig2': 'exposure_groups', 'Primary': 'main_models', 'Risk': 'standardized_risks', 'Four': 'initial15_models', 'Dynamic': 'dynamic_gcs', 'Weight_effects': 'selection_weighting', 'Associations': 'sensitivity_results'}.items():
        save(R[k], n + '_v2_2', P)
    from timing_flags import supplement
    supplement(R)
    save_master(R)
if __name__ == '__main__':
    generate()
