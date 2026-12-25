"""Finalize sensitivity panels, assessment timing and the variable dictionary."""

def revise(ns):
    from selection import expanded
    meta, main, R, df, register, names, B, pd, odds, rd, pv = [ns[k] for k in ('meta', 'main', 'R', 'df', 'register', 'names', 'B', 'pd', 'odds', 'rd', 'pv')]
    for k in list(meta):
        a = meta[k]
        a['note'] = a['note'].replace('Table S16', 'Table S17')
        if k in ('1A', '1B'):
            a['note'] = 'Values are medians (interquartile ranges) or n (% of available observations). Glasgow Coma Scale (GCS) patterns were defined by the first and last hourly median scores during the first 24 h of intensive care unit (ICU) admission, irrespective of intermediate values. Tables S1 and S2 provide denominators and missing counts.'
        if k == '2A':
            a['note'] = 'All models used the same complete cases within each cohort. Model 1 adjusted for age and sex. Model 2 added admission characteristics, comorbidities, vital signs and laboratory measurements. Model 3 added organ support and GCS assessment characteristics. GCS, Glasgow Coma Scale. OR, odds ratio. CI, confidence interval.'
        if k == '2B':
            a['note'] = 'Model 2 predictions were averaged over each complete-case cohort. Risk differences subtract the standardized risk for group A. Standard errors were robust in MIMIC-IV and clustered by hospital in eICU-CRD. CI, confidence interval.'
        if k == '3B':
            a['note'] = a['note'].split('. One four-level')[0] + '. Estimates were derived from Model 2, with G1 as the reference. Holm adjustment covered five comparisons within each cohort (Table S12). Confidence intervals are pointwise. GCS, Glasgow Coma Scale. OR, odds ratio. CI, confidence interval. pp, percentage points.'
    z = expanded(R)
    for k, d in zip(['S12a', 'S12b'], 'me'):
        rows = []
        for r in z[z.db == d].itertuples():
            rows.append([r.label, f'{int(r.deaths):,}/{int(r.total):,}' if pd.notna(r.OR) else '—', odds(r) if pd.notna(r.OR) else 'Not applicable', pv(r.p), rd(r)])
        main[k] = df('Analysis|Deaths/N|OR (95% CI)|P value|RD, pp (95% CI)', rows)
        meta[k].update(source='Fig6 Associations MI50 Weight_effects', width=[32, 14, 19, 10, 25], note='Figure 6 compares C with A. The index assessment is the first low score or, otherwise, the last score. The 1-h restriction concerns ICU exit after death or discharge. OR, odds ratio. CI, confidence interval. RD, risk difference. pp, percentage points. SOFA, Sequential Organ Failure Assessment.' + (' A comparable SOFA model was unavailable in eICU-CRD.' if d == 'e' else ''))
    hist = []
    for k in list(meta):
        if k.startswith('S16'):
            a = meta.pop(k)
            a['title'] = a['title'].replace('S16', 'S17')
            hist.append((k.replace('S16', 'S17'), a, main.pop(k)))
    rows = []
    for r in pd.read_csv(B / 'S16_timestamps.csv', float_precision='round_trip').to_dict('records'):
        fmt = lambda x: f"{r[x + '_median']:.2f} ({r[x + '_q1']:.2f}–{r[x + '_q3']:.2f})"
        rows.append([names[r['db']], {'Complete': 'Complete cases', 'Eligible': 'Descriptive'}[r['cohort']], r['group'], f"{r['N']:,}", *[fmt(x) for x in ['first', 'gap', 'span']], *[f"{r['n' + x]:,} ({r['pct' + x]:.1f})" for x in '246']])
    register('S16', 'Table S16. Timing of valid Glasgow Coma Scale assessments in the first 24 h by cohort and pattern', df('Database|Population|Pattern|N|Admission to\\nfirst score, h|Last score to\\nlandmark, h|First to last\\nscore, h|Final 2 h\\nn (%)|Final 4 h\\nn (%)|Final 6 h\\nn (%)'.replace('\\n', '\n'), rows), 'Times are medians (interquartile ranges) from actual assessment timestamps, independent of hourly aggregation. The landmark was 24 h after intensive care admission. Each patient counted once per window [22, 24), [20, 24) or [18, 24) h. Percentages use row N. Complete cases are a subset of the descriptive cohort. Patterns follow Table 1.', 'S16_timestamps', [10, 11, 7, 6, 13, 13, 13, 9, 9, 9])
    for k, a, t in hist:
        meta[k] = a
        main[k] = t
    for k, src, ww in [('S5a', 'Timing_summary', [13, 13, 9, 9, 11, 19, 26]), ('S11b', 'Diagnostics_show', [11, 11, 9, 9, 10, 12, 16, 22])]:
        t = main[k]
        t['OR'] = [odds(r) for r in R[src].itertuples()]
        t.rename(columns={'OR': 'OR (95% CI)'}, inplace=True)
        meta[k]['width'] = ww
    for col, field in [('OR lower', 'OR_lo'), ('OR upper', 'OR_hi')]:
        main['S11c'][col] = [f'{v:.2f}' for data in ['Legacy_bootstrap', 'Aligned_bootstrap'] for v in R[data][field]]
    meta['S5b']['note'] = 'Only the first three flags define exclusion. Isolated flags occur without any other listed flag. All excluded patients also had a late exit relative to discharge. Deaths refer to hospital deaths by day 28. LOS, length of stay. ICU, intensive care unit.'
