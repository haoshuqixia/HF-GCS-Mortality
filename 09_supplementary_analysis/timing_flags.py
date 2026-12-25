"""Classify discrepancies in outcome timing and index the aggregate estimates."""

from base import *

def supplement(R):
    summary = []
    cross = []
    vints = []
    assoc = R['Associations']
    for d in 'me':
        x = xdata(d).query('cc').copy()
        flags = pd.DataFrame({'Late vs death': x.out > x.dead + 1 + 1e-07, 'Late vs live discharge': (x.expired == 0) & (x.out > x.dis + 1 + 1e-07), 'LOS missing': x.los.isna(), 'Late vs discharge': x.out > x.dis + 1 + 1e-07, 'Death and discharge differ >1 h': (x.dead - x.dis).abs() > 1, 'ICU before hospital admission': x.admit > 0, 'Score before hospital admission': x.firstt < x.admit})
        lose = (x.out > x.time * 24 + 1 + 1e-07) | x.los.isna()
        assert (flags.iloc[:, :3].any(axis=1) == lose).all()
        for lbl, mask in [('All', x.cc), ('Retained', ~lose), ('Excluded', lose)]:
            y = x[mask]
            k = 'M2' if lbl == 'All' else 'V2 tolerance 1'
            e = assoc.query('db==@d and analysis==@k and grp==2').iloc[0]
            if lbl != 'Excluded':
                assert len(y) == e.total and y.death.sum() == e.deaths
            summary.append(dict(db=d, set=lbl, n=len(y), events=y.death.sum(), rate=y.death.mean(), **{k: e[k] for k in ['OR', 'lo', 'hi', 'risk0', 'risk', 'rd', 'rd_lo', 'rd_hi']} if lbl != 'Excluded' else {}))
            z = flags.loc[mask]
            for key in z:
                f = z[key]
                g = z.sum(axis=1) == 1
                cross.append(dict(db=d, set=lbl, flag=key, n=f.sum(), events=y.death[f].sum(), alone=(f & g).sum(), events_alone=y.death[f & g].sum()))
            for vs, a in z.groupby(list(z), dropna=False):
                vints.append(dict(db=d, set=lbl, flags=' + '.join((k for k, t in zip(z, vs) if t)) or 'None', n=len(a), events=y.loc[a.index, 'death'].sum()))
    for k, a in [('Timing_summary', summary), ('Timing_intersections', vints), ('Timing_flags', cross)]:
        R[k] = pd.DataFrame(a)
        save(a, k, T)
    R['Exposure96'] = R['Dynamic'].query('width==2')
    R['InitialFull'] = R['Four'].query("analysis=='Initial15 M2'")
    save(R['Exposure96'], 'Observed96', T)
    items = []

    def put(r, key, method, pop, contr, ref, measure, value, unit, script, low=None, high=None, p=None, adj=None, n=None, events=None, mod=None):
        if pd.isna(value):
            return
        items.append(dict(result_id='HF22-' + str(len(items) + 1).zfill(6), database=names.get(r.get('db'), r.get('model', 'Both')), population=pop, analysis=method, model=mod or method, exposure=contr, reference=ref, estimand=measure, adjustment=r.get('mode', 'As specified'), n=n if n is not None else r.get('total', r.get('n')), events=events if events is not None else r.get('deaths', r.get('events')), estimate=value, lower_ci=low, upper_ci=high, p_value=p, adjusted_p=adj, unit=unit, source_file='results.json#' + key, source_script=script))
    for key, script in [('Associations', '04_primary_analysis/analysis.py'), ('Weight_effects', 'weight_analysis.py'), ('ABCD_models', 'pair.py'), ('Weighted', '06_sensitivity_analysis/weights.py'), ('MI50', '09_supplementary_analysis/mi.py')]:
        for r in R[key].to_dict('records'):
            an = r['analysis']
            initial = an.startswith('Initial15')
            g = lambda j: 'G' + str(j + 1) if initial else str(j)
            pop = 'Initial 15 complete cases' if initial else 'Complete cases' if an in ['M1', 'M2', 'M3', 'Crude'] else 'Eligible, imputed' if key == 'MI50' else key + ' / ' + an
            for k, l, h, u in [('OR', 'lo', 'hi', 'odds ratio'), ('rd', 'rd_lo', 'rd_hi', 'proportion difference'), ('risk', 'risk_lo', 'risk_hi', 'probability'), ('risk0', 'risk0_lo', 'risk0_hi', 'probability'), ('rate', None, None, 'proportion')]:
                put(r, key, an, pop, g(r['grp']), g(r['ref']), k, r.get(k), u, script, r.get(l), r.get(h), r.get('p') if k == 'OR' else None, r.get('holm') if k == 'OR' else None)
    for r in R['Exposure96'].to_dict('records'):
        for k in ['mean', 'coverage', 'median', 'n']:
            put(r, 'Exposure96', f"{r['start']}–{r['start'] + 2} h", 'Eligible', 'ABCD'[r['grp']], '—', k, r[k], {'coverage': 'proportion', 'n': 'patients'}.get(k, 'GCS'), 'dynamic.py', r['lo'] if k == 'mean' else None, r['hi'] if k == 'mean' else None, n=r['n'])
    for k in ['Risk', 'Risk15', 'Outcomes', 'Prediction', 'Subgroups', 'Prediction_delta', 'Flow']:
        for r in R[k].to_dict('records'):
            for col, l, h in [('risk', 'low', 'high'), ('rate', '', ''), ('OR', 'lo', 'hi'), ('n', '', ''), ('AUC', '', ''), ('Brier', '', ''), ('delta_auc', 'lo', 'hi'), ('delta_Brier', 'Brier_lo', 'Brier_hi')]:
                if col not in r:
                    continue
                put(r, k, r.get('model', r.get('step', k)), r.get('cohort', k), str(r.get('grp', r.get('variable', r.get('new', '—')))) + ' ' + str(r.get('level', '')), r.get('base', '—'), col, r[col], {'risk': 'probability', 'rate': 'proportion', 'n': 'people'}.get(col, col), '05_secondary_analysis/prediction.py' if k.startswith('Prediction') else '04_primary_analysis/analysis.py', r.get(l), r.get(h), r.get('p') if col == 'OR' else None, r.get('holm') if col == 'OR' else None, events=r.get('death', r.get('events', r.get('deaths'))))
    R['Registry'] = pd.DataFrame(items)
    save(R['Registry'], 'Result_registry', P)
