"""Build the display tables from unrounded estimates in the current run."""

from display import *
R = master()
A = R['Associations']
out = R['Outcomes']

def sel(d, k='M2', g=2, j=0, src=A):
    return src[(src.db == d) & (src.analysis == k) & (src.grp == g) & (src.ref == j)].iloc[0]

def odds(r):
    return f'{r.OR:.2f} ({r.lo:.2f}–{r.hi:.2f})' if pd.notna(r.OR) else '—'

def risk(r, s='risk'):
    return f"{r[s] * 100:.2f} ({r[s + '_lo'] * 100:.2f}–{r[s + '_hi'] * 100:.2f})" if pd.notna(r[s]) else '—'

def pv(v):
    return '—' if pd.isna(v) else '<0.001' if v < 0.001 else f'{v:.3f}'

def nr(e, n):
    return f'{int(e):,}/{int(n):,} ({100 * e / n:.1f}%)' if n else '0/0'
patterns = ['A   15 → 15', 'B   <15 → 15', 'C   15 → <15', 'D   <15 → <15']
groups = ['G1   All hourly scores 15', 'G2   Interim decline, last 15', 'G3   Last >13 and <15', 'G4   Last ≤13']
titles = ['Baseline and first-day characteristics according to Glasgow Coma Scale patterns', 'Associations of first-day Glasgow Coma Scale patterns with 28-day in-hospital mortality', 'Mortality and adjusted comparisons among patients with an initial Glasgow Coma Scale score of 15']
explain = 'GCS denotes Glasgow Coma Scale. Arrows connect the first and last observed hourly medians. Intermediate scores may differ.'
adjust = 'Model 1 included age and sex. Model 2 added emergency department and elective/postoperative indicators, atrial fibrillation, hypertension, diabetes, chronic kidney disease, coronary artery disease, cerebrovascular disease, chronic obstructive pulmonary disease, dementia, heart rate, mean arterial pressure, respiratory rate, oxygen saturation, creatinine, blood urea nitrogen, sodium, potassium, hemoglobin, platelet and white blood cell counts, and glucose. Model 3 further included ventilation or airway support, sedatives, vasopressors, renal replacement, number of observed hours, span and last observed hour index.'
foot = ['Values are medians (interquartile ranges) or counts (% of patients with available data) in the descriptive cohort. Support indicators reflect records during the first 24 hours. Support and recording frequency overlap the exposure window. Missingness and denominators appear in Tables S1 and S2. ' + explain, 'All four models used the same complete cases in each database. Group A was the reference. ' + adjust + ' Standard errors were HC0 robust in MIMIC-IV and hospital-clustered with finite-sample correction in eICU-CRD. Model 2 was primary. Risks average predictions over the complete cases in each database at each pattern. Differences subtract the risk for A. OR denotes odds ratio and CI confidence interval. ' + explain, 'One four-level Model 2 was fitted in each initial-15 cohort. G1 was the reference. The adjusted odds ratio (OR) and the difference between marginally standardized risks in percentage points (pp) have pointwise 95% confidence intervals (CIs). Holm adjustment covered five contrasts per database, including G3 and G4 versus G2 (Table S12). Hourly medians allow half points. These categories have no validated treatment thresholds. GCS denotes Glasgow Coma Scale.']
sections = {0: 'Demographic characteristics', 2: 'Admission characteristics', 4: 'Comorbidities', 10: 'Vital signs', 14: 'Laboratory measurements', 18: 'Clinical support', 21: 'GCS assessment'}
fields = 'age male ed postop af htn dm ckd cad stroke hr map rr spo creat bun na hgb venttimebin sedbin pressorbin hours'.split()
labs = 'Age, years|Male sex|Emergency department admission|Elective/postoperative indicator|Atrial fibrillation|Hypertension|Diabetes|Chronic kidney disease|Coronary artery disease|Cerebrovascular disease|Heart rate, beats/min|Mean arterial pressure, mmHg|Respiratory rate, breaths/min|Oxygen saturation, %|Creatinine, mg/dL|Blood urea nitrogen, mg/dL|Sodium, mmol/L|Hemoglobin, g/dL|Ventilation or airway support record|Sedative infusion record|Vasopressor infusion record|Hours with recorded GCS'.split('|')

def pp(v):
    return f'{100 * v:.2f}'.replace('-', '−')

def interval(a, b, c):
    return f'{pp(a)} ({pp(b)} to {pp(c)})' if pd.notna(a) else '—'

def rd(r):
    return interval(r.rd, r.rd_lo, r.rd_hi)

def marginal(r):
    return f'{r.risk * 100:.2f} ({r.low * 100:.2f}–{r.high * 100:.2f})'

def count(r):
    return f'{r.events:,}/{r.n:,}'

def subset(k, d):
    return R[k].query('db==@d').reset_index(drop=True)

def df(head, rows):
    return pd.DataFrame(rows, columns=head.split('|'))

def baseline(d):
    return pd.concat([subset('Baseline', d), R['Table1' + d.upper()].query("variable in ['span','Nraw']")]).reset_index(drop=True)

def main1(d):
    t = baseline(d).set_index('variable')
    o = out[(out.cohort == 'Eligible') & (out.db == d)].sort_values('grp')
    rows = []
    for i, k in enumerate(fields):
        if i in sections:
            rows.append([sections[i]] + [''] * 5)
        rows.append([labs[i]] + list(t.loc[k, ['Overall', 'A', 'B', 'C', 'D']]))
    return pd.DataFrame(rows, columns=['Characteristic', f'Overall\n(n = {o.n.sum():,})'] + [f'{g}\n(n = {n:,})' for g, n in zip(patterns, o.n)])
main = {}
meta = {}

def register(k, title, tab, note, source, width=None):
    assert len(tab) > 0 and len(set(tab.columns)) == len(tab.columns), k
    meta[k] = dict(title=title, note=note, source=source, width=width)
    main[k] = tab.replace('10⁹/L', 'billion/L', regex=True)

def generate():
    for i, d in enumerate('me'):
        lab = '1' + 'AB'[i]
        register(lab, 'Table 1. ' + titles[0] + '. Panel ' + 'AB'[i] + '. ' + names[d], main1(d), foot[0], 'Baseline Outcomes Table1' + d.upper(), [29, 14.2, 14.2, 14.2, 14.2, 14.2])
    a = []
    b = []
    for r in R['Risk'].itertuples():
        g = r.grp
        common = [names[r.db] if not g else '', patterns[g]]
        a.append(common + [count(r), f'{r.rate * 100:.2f}'] + [odds(sel(r.db, k, g)) if g else 'Reference' for k in ['Crude', 'M1', 'M2', 'M3']] + [pv(r.p)])
        b.append(common + [marginal(r), rd(r) if g else 'Reference'])
    register('2A', 'Table 2. ' + titles[1] + '. Panel A. Observed mortality and odds ratios', df('Cohort|GCS pattern|Deaths/N|Observed\nmortality, %|Crude OR\n(95% CI)|Model 1 OR\n(95% CI)|Model 2 OR\n(95% CI)|Model 3 OR\n(95% CI)|Model 2\nP value', a), 'See Panel B for adjustment and estimation methods.', 'Primary Risk Associations', [9, 10, 8, 9, 14.25, 14.25, 14.25, 14.25, 7])
    register('2B', 'Table 2. Panel B. Standardized mortality risks and risk differences', df('Cohort|GCS pattern|Standardized risk, % (95% CI)|Risk difference, percentage points (95% CI)', b), foot[1], 'Risk Associations', [16, 18, 30, 36])
    for i, d in enumerate('me'):
        z = []
        for r in subset('Risk15', d).itertuples():
            z.append([groups[r.grp], count(r), f'{100 * r.rate:.2f}', odds(r) if r.grp else 'Reference', rd(r) if r.grp else 'Reference', pv(r.holm)])
        p = pv(sel(d, 'Initial15 M2').overall)
        register('3' + 'AB'[i], ('Table 3. ' + titles[2] + '. ' if not i else 'Table 3. ') + 'Panel ' + 'AB'[i] + '. ' + names[d], df('GCS pattern|Deaths/N|Observed\nmortality, %|Adjusted OR\n(95% CI)|Adjusted risk difference,\npp (95% CI)|Holm-adjusted\nP value', z), 'Overall Wald P ' + (p if p.startswith('<') else '= ' + p) + '. ' + (foot[2] if i else 'See Panel B for estimation methods.'), 'Risk15 InitialFull Associations', [24, 11, 12, 17, 21, 15])
generate()

def simple(v):
    if pd.isna(v):
        return '—'
    if isinstance(v, str):
        return names.get(v, v)
    if isinstance(v, (int, np.integer)) or float(v).is_integer():
        return f'{v:,.0f}'
    return f'{v:.3f}'.replace('-', '−')

def show(u, cols, heads=None):
    cols = cols.split()
    t = u[cols].copy()
    for k in cols:
        t[k] = t[k].map((lambda v: f'{v:.6f}'.replace('-', '−')) if 'delta_auc' in cols and k not in ['base', 'new'] else pv if k in ['p', 'holm', 'interaction'] else simple)
    if heads:
        t.columns = heads.split('|')
    return t

def effects(q):
    return df('Cohort|Analysis|Deaths/N|Fit|OR (95% CI)|RD, pp (95% CI)', [[names[r.db], r.analysis, f'{r.deaths:,}/{r.total:,}', {'Requested': 'As specified', 'Descriptive': 'Counts only'}.get(r.mode, r.mode), odds(r), rd(r)] for r in q.itertuples()])

def supplement():
    ids = {}

    def add(i, title, tab, note, key, w=None):
        k = 'S' + str(i)
        n = ids.get(k, 0)
        ids[k] = n + 1
        k += chr(97 + n)
        register(k, 'Table ' + k + '. ' + title, tab, note, key, w)
    cn = 'OR denotes odds ratio, CI confidence interval and RD standardized risk difference in percentage points. Estimates compare C versus A within the indicated population. A dash indicates no estimate.'
    typ = 'Medians (interquartile ranges) or counts (% with available data). Hours refer to observed hourly bins. The time span is the difference between the last and first bin indices. The final rows also describe follow-up and outcome.'
    for d in 'me':
        z = baseline(d)
        k = 'Baseline Table1' + d.upper()
        t = z[['Characteristic', 'Overall', 'A', 'B', 'C', 'D']].copy()
        for j in [0, 23]:
            add(1, names[d] + ', descriptive cohort' + (' (continued)' if j else ''), t.iloc[j:j + 23], typ + ' ' + explain, k, [26, 14.8, 14.8, 14.8, 14.8, 14.8])
    for d in 'me':
        z = baseline(d)
        n = subset('Flow', d).n.iloc[7]
        t = show(z, 'Characteristic Missing Percent_missing Available_A Available_B Available_C Available_D', 'Characteristic|Missing|Missing, %|Valid A|Valid B|Valid C|Valid D')
        t.insert(1, 'Valid N', (n - z.Missing).map(simple))
        for j in [0, 23]:
            add(2, names[d] + ', nonmissing denominators' + (' (continued)' if j else ''), t.iloc[j:j + 23], 'Group-specific missing counts equal the corresponding group size in Table 1 minus the valid count. Percent missing uses the descriptive cohort.', 'Baseline Table1' + d.upper(), [31, 10, 10, 11, 9.5, 9.5, 9.5, 9.5])
    add(2, 'Selection after exclusion of untestable assessments in MIMIC-IV', show(R['Validity_selection'], 'status n events rate hospital_deaths hospital_rate nt_prop', 'Eligibility|Patients|Deaths by day 28|Risk|Hospital deaths|Hospital risk|Untestable fraction'), 'Risks and the proportion of untestable records are fractions. Hospital death includes deaths beyond day 28.', 'Validity_selection')
    add(3, 'Agreement of raw and hourly classifications', show(R['Agreement'], 'db cohort n agreement kappa changed fractional', 'Cohort|Subset|Patients|Agreement|Kappa|Changed|Fractional'), 'Agreement and unweighted kappa use paired classifications. Fractional indicates an hourly median containing a half point.', 'Agreement')
    for d in 'me':
        for g in range(4):
            t = subset('Exposure96', d).query('grp==@g')
            z = df('Hours|Observed/N|Missing|Coverage, %|Mean (95% CI)|Median (IQR)', [[f'{r.start}–<{r.start + 2}', f'{r.n:,}/{r.total:,}', f'{r.missing:,}', f'{r.coverage:.2%}'.rstrip('%'), f'{r.mean:.2f} ({r.lo:.2f}–{r.hi:.2f})', f'{r.median:.2f} ({r.p25:.2f}–{r.p75:.2f})'] for r in t.itertuples()])
            add(3, names[d] + ', group ' + patterns[g], z, 'One median per measured patient in each two-hour window. Pointwise 95% confidence intervals (CIs) use 2,000 within-window resamples. IQR denotes interquartile range.', 'Exposure96', [11, 15, 12, 15, 24, 23])
    for pop in ['Landmark', 'Common eligible', 'Common CC']:
        t = R['ABCD_matrix'].query('cohort==@pop')
        z = df('Original|Ineligible|A|B|C|D', [[g] + [f'{r.n:,} ({r.events:,})' for r in t[t.original == j].sort_values('valid').itertuples()] for j, g in enumerate(['Ineligible', 'A', 'B', 'C', 'D'], -1)])
        add(4, 'MIMIC-IV reclassification, ' + pop, z, 'Rows use original scores and columns use corrected scores. Values are patients (deaths). CC denotes complete cases.', 'ABCD_matrix')
    add(4, 'Comparisons on original and fixed samples', effects(R['ABCD_models'].query('grp==2')), cn + ' Rows A and B use original scores in the original and common samples, respectively. C and D use corrected scores in the common and corrected samples.', 'ABCD_models')
    add(4, 'Paired differences on the common sample', show(R['Paired_bootstrap'], 'metric delta lo hi completed', 'Contrast scale|Difference|Lower 95% limit|Upper 95% limit|Resamples'), 'Corrected minus original. The risk difference uses probability units. Resampling was paired by patient.', 'Paired_bootstrap')
    add(5, 'Timing discrepancies and exclusions at one hour', show(R['Timing_summary'], 'db set n events rate OR rd', 'Cohort|Set|Patients|Deaths|Mortality|OR|RD'), 'Excludes ICU exit more than 1 h after recorded death or live discharge, or missing hospital length of stay. Mortality and risk difference (RD) use probability units. OR compares C with A.', 'Timing_summary')
    add(5, 'Timing flags among excluded patients', show(R['Timing_flags'].query("set=='Excluded'"), 'db flag n events alone events_alone', 'Cohort|Timing flag|Patients|Deaths|Isolated|Isolated deaths'), 'Flags overlap. Isolated counts require absence of every other listed flag. The final four rows per cohort are supplemental descriptors.', 'Timing_flags', [14, 35, 11, 11, 13, 16])
    add(5, 'Exit time tolerances in the current cohorts', effects(R['Time_models'][R['Time_models'].analysis.str.startswith('V2')]), cn + ' Values after tolerance are hours.', 'Time_models')
    for d in 'me':
        t = subset('Components', d)
        t = t[t.analysis.str.match('^(B|Linked) (All|Unsupported) (Eye|Motor|Verbal|Multiple|Verbal alone|Exclude verbal only|Eye or motor)$')].copy()
        t.analysis = t.analysis.str.replace('^(B |Linked )', '', regex=True)
        add(6, names[d] + ', component deficits at the last assessment', effects(t), 'Each deficit is contrasted with its absence among patients with an initial raw score of 15. The final restriction omits isolated verbal deficits. RD is in percentage points. Counts-only rows reflect sparse data.', 'Components', [11, 27, 12, 14, 16, 20])
    add(6, 'Support by the index assessment', show(R['Support'], 'db cohort grp n vent_by_stop sed_by_stop any_by_stop', 'Cohort|Sample|Group|Patients|Airway|Sedative|Any support').assign(Group=lambda a: a.Group.map(dict(zip('0123', 'ABCD')))), 'Counts include recorded support by the first low score, or the final score in the absence of a low score.', 'Support')
    add(7, 'Recovery opportunities after the first nadir', effects(R['Recovery'][R['Recovery'].analysis.str.contains('reduced|clinical')]), 'Last score below 15 versus return to 15 after a dip. The reduced model includes age, sex, nadir, squared deficit, assessment count, span, nadir timing and opportunity. The clinical model adds clinical covariates. RD uses percentage points.', 'Recovery', [11, 23, 12, 14, 18, 22])
    add(8, 'MIMIC-IV non-neurological SOFA inputs and domains', show(R['SOFA_summary'], 'component count missing mean 25% 50% 75%', 'Measure|Observed|Missing|Mean|Q1|Median|Q3'), 'SOFA denotes Sequential Organ Failure Assessment. Unobserved organ scores contribute zero to the composite. Availability differs across components.', 'SOFA_summary')
    add(8, 'Alternative severity adjustments', effects(R['SOFA'].query('grp==2')), cn + ' S1 includes demographics, admission indicators, comorbidities and non-neurological SOFA. S2 adds heart and respiratory rates, hemoglobin, sodium, potassium, glucose and white blood cell count.', 'SOFA')
    z = R['HF'].query("analysis=='Principal HF'")
    add(9, 'Principal heart failure restrictions', df('Cohort|A|B|C|D|Fit', [[names[d], f'{q.d0.iloc[0]:,}/{q.n0.iloc[0]:,}'] + [count(r) for r in q.itertuples()] + [q['mode'].iloc[0]] for d, q in z.groupby('db', sort=False)]), 'Deaths/N. MIMIC-IV requires a first-listed heart failure code. The eICU-CRD proxy uses the admission diagnosis. Sparse cells restrict inference.', 'HF')
    add(9, 'Alternative clinical populations', effects(R['HF'].query("grp==2 and analysis in ['Principal HF','HF restriction','Medical ICU','Non-elective','No cardiac surgery ICU','Cardiogenic shock']")), cn, 'HF')
    add(10, 'Hospital coverage thresholds in eICU-CRD', show(R['Coverage'], 'minimum threshold sites analyzable candidate qualifying CC events effective_sites', 'Minimum N|Threshold|Sites|Analyzable|Candidates|Eligible|Complete|Deaths|Effective sites'), 'Coverage uses the share of landmark candidates with sufficient valid scores. Thresholds are fractions. Effective sites reflect unequal contributions.', 'Coverage')
    add(11, 'Selection models and target populations', show(R['Selection_targets'], 'model stage target selected hospitals numerator support_min support_max', 'Model|Stage|Target|Selected|Sites|Numerator|Lower|Upper'), 'S1 models eligibility. S2 models complete cases. Lower and upper bounds describe overlap in fitted probabilities. Legacy and Aligned use eICU-CRD. A and B use MIMIC-IV.', 'Selection_targets')
    add(11, 'Joint weights and balance', show(R['Diagnostics_show'], 'model scheme target_n ESS maximum max_smd OR rd', 'Model|Scheme|Target|ESS|Max weight|Max abs. SMD|OR|RD'), 'ESS denotes effective sample size and SMD standardized mean difference from the target. RD uses probability units. Percentages denote lower winsorization percentiles with equal upper-tail limits.', 'Diagnostics_show')
    add(11, 'eICU-CRD hospital bootstrap with refitted models', show(pd.concat([R[k + '_bootstrap'] for k in ['Legacy', 'Aligned']]), 'model scheme success failed OR_lo OR_hi RD_lo RD_hi', 'Model|Scheme|Success|Failed|OR lower|OR upper|RD lower|RD upper'), 'Percentile 95% intervals for C versus A. Risk differences (RDs) use probability units. Both selection models and the outcome model were refitted.', 'Legacy_bootstrap Aligned_bootstrap')
    for d in 'me':
        t = subset('Fig6', d)
        add(12, names[d] + ', principal sensitivity contrasts', df('Analysis|Deaths/N|OR (95% CI)|RD, pp (95% CI)', [[r.analysis, f'{int(r.deaths):,}/{int(r.total):,}' if pd.notna(r.OR) else '—', odds(r) if pd.notna(r.OR) else 'Not applicable', rd(r)] for r in t.itertuples()]), cn + ' eICU-CRD lacks a comparable non-neurological SOFA model.', 'Fig6')
    add(12, 'Standardized risks in patients with an initial score of 15', df('Cohort|Group|Deaths/N|Risk, % (95% CI)', [[names[r.db], groups[r.grp], count(r), marginal(r)] for r in R['Risk15'].itertuples()]), 'One four-level Model 2 per cohort. Risks average counterfactual predictions over the respective initial-15 sample.', 'Risk15')
    add(12, 'All five planned contrasts for each initial-15 cohort', df('Cohort|Contrast|OR (95% CI)|RD, pp (95% CI)|Raw P|Holm P', [[names[r.db], f'G{r.grp + 1} vs G{r.ref + 1}', odds(r), rd(r), pv(r.p), pv(r.holm)] for r in R['InitialFull'].itertuples()]), 'Holm families are separate by database. Overall Wald P values are ' + ' and '.join((pv(sel(d, 'Initial15 M2').overall) for d in 'me')) + ' for MIMIC-IV and eICU-CRD, respectively. RD denotes standardized risk difference in percentage points.', 'InitialFull', [15, 13, 21, 25, 13, 13])
    for d in 'me':
        t = subset('Associations_coefficients', d).query("analysis=='Initial15 M2'")
        add(12, names[d] + ', initial-15 model parameters', show(t, 'term beta se p', 'Term|Log odds coefficient|Robust SE|P value'), 'Group 1, 2 and 3 indicate G2, G3 and G4 relative to G1. Covariates were centered and scaled. SE denotes standard error. See Table S16 for coding.', 'Associations_coefficients')
    add(13, 'Subgroup associations and interaction tests', df('Cohort|Subgroup|Deaths/N|OR (95% CI)|Interaction P', [[names[r.db], {'old': ['Age <65', 'Age ≥65'], 'male': ['Female', 'Male'], 'af': ['No atrial fibrillation', 'Atrial fibrillation']}[r.variable][r.level], f'{r.deaths:,}/{r.n:,}', odds(r), pv(r.interaction) if not r.level else ''] for r in R['Subgroups'].itertuples()]), 'Subgroup odds ratios (ORs) compare C versus A within the two-pattern sample. Interactions are exploratory.', 'Subgroups')
    add(14, 'Multiple imputation of missing covariates', df('Cohort|Contrast|Deaths/N|OR (95% CI)|RD, pp (95% CI)|P value', [[names[r.db], 'ABCD'[r.grp] + ' vs A', count(r), odds(r), rd(r), pv(r.p)] for r in R['MI50'].itertuples()]), 'Deaths/N refers to each comparison group. Fifty completed data sets were pooled using Rubin’s rules. RD denotes risk difference in percentage points.', 'MI50')
    for d in 'me':
        add(15, names[d] + ', prediction performance', show(subset('Prediction', d), 'model n events AUC Brier intercept slope', 'Model|Patients|Deaths|AUC|Brier score|Intercept|Slope'), 'AUC denotes area under the receiver operating characteristic curve. P models include measurement features. Model parameters were estimated in MIMIC-IV.', 'Prediction')
        add(15, names[d] + ', paired differences', show(subset('Prediction_delta', d), 'base new delta_auc lo hi delta_Brier Brier_lo Brier_hi', 'Base|New|ΔAUC|AUC lower|AUC upper|ΔBrier|Brier lower|Brier upper'), 'New minus base, with paired 95% bootstrap intervals. Negative Brier differences favor the new model. P0 uses clinical and observation variables. P1–P3 successively add first, minimum and last GCS. P4 and P5 add group to P2 and P3. P6 adds nonlinear score terms to P3 and P7 adds group to P6.', 'Prediction_delta')
    for i in range(0, len(R['Dictionary']), 11):
        add(16, 'Variable definitions and coding' + (' (continued)' if i else ''), show(R['Dictionary'].iloc[i:i + 11], 'Key Label Definition Adjustment', 'Code|Measure|Definition|Model'), 'Abbreviations and database-specific extraction rules are expanded in the machine-readable dictionary. M2 denotes the primary adjustment set.', 'Dictionary', [15, 24, 46, 15])
supplement()
colrd = 'RD, pp (95% CI)'
for k, key, w in [('S5a', 'Timing_summary', [13, 14, 11, 11, 13, 11, 27]), ('S11b', 'Diagnostics_show', [11, 14, 10, 11, 11, 11, 9, 23])]:
    z = main[k]
    z.pop('RD')
    z[colrd] = [rd(r) for r in R[key].itertuples()]
    meta[k]['width'] = w
meta['S5a']['note'] = 'The restriction excludes ICU exit more than 1 h after recorded death or live discharge, or missing hospital length of stay. Mortality is a proportion. The OR and RD compare group C with group A. A dash indicates no estimate.'
meta['S11b']['note'] = 'ESS denotes effective sample size and SMD standardized mean difference from the target. Percentages indicate the lower winsorization percentile with a symmetric upper limit. Estimates compare C with A and treat fitted weights as fixed.'
t = pd.concat([R[k + '_bootstrap'] for k in ['Legacy', 'Aligned']])
pts = R['Diagnostics_show'].set_index(['model', 'scheme']).rd
z = main['S11c'].iloc[:, :6].copy()
z[colrd] = [interval(pts.loc[r.model, r.scheme], r.RD_lo, r.RD_hi) for r in t.itertuples()]
main['S11c'] = z
meta['S11c']['width'] = [13, 11, 11, 11, 13, 13, 28]
meta['S11c']['note'] = 'For C versus A, the OR columns give the lower and upper 95% confidence limits. RD estimates are from Table S11b. All limits on this page are hospital bootstrap percentiles with both selection models and the outcome model refitted.'
a, b = list(R['Paired_bootstrap'].itertuples())
main['S4e'] = df('Contrast scale|Difference (95% CI)|Resamples', [[a.metric, f'{simple(a.delta)} ({simple(a.lo)}–{simple(a.hi)})', simple(a.completed)], ['Risk difference, pp', interval(b.delta, b.lo, b.hi), simple(b.completed)]])
meta['S4e']['note'] = 'Corrected minus original estimates on the same patients. Resampling was paired by patient. The first row is on the log odds ratio scale. The second gives the change in risk difference in percentage points (pp). CI denotes confidence interval.'
meta['S4d']['note'] = 'Each estimate compares GCS pattern C with A. Analysis labels A and B denote original scoring in the original and common samples. Labels C and D denote corrected scoring in the common and corrected samples.'
for k, t in main.items():
    a = meta[k]
    if k.startswith('S') and colrd in t:
        a['note'] = a['note'].replace('OR denotes odds ratio, CI confidence interval and RD standardized risk difference in percentage points. ', '').replace(' RD denotes standardized risk difference in percentage points.', '').replace(' RD is in percentage points.', '').replace(' RD uses percentage points.', '').replace(' RD denotes risk difference in percentage points.', '')
        a['note'] += ' OR, odds ratio. CI, confidence interval. RD, standardized risk difference. pp, percentage points.'
    if k.startswith('S15'):
        a['note'] += ' V models use the corresponding P specification with the alternative MIMIC-IV comorbidity coding.'
        if k.endswith(('b', 'd')):
            a['note'] += ' AUC, area under the receiver operating characteristic curve. GCS, Glasgow Coma Scale.'
    if k.startswith('S16'):
        a['note'] = 'M2 denotes the primary adjustment set. BUN, blood urea nitrogen. GCS, Glasgow Coma Scale. ICU, intensive care unit. HF, heart failure. Variable codes follow the frozen analysis dictionary.'
    if k == 'S9b':
        a['note'] += ' HF, heart failure. ICU, intensive care unit.'
    if k == 'S8b':
        a['note'] += ' SOFA, Sequential Organ Failure Assessment.'
    if k in ['S12a', 'S12b']:
        a['note'] += ' SOFA, Sequential Organ Failure Assessment. MI50, multiple imputation with 50 completed data sets.'
    if k == 'S13a':
        a['note'] += ' CI, confidence interval.'
    if k in ['S1a', 'S1b', 'S1c', 'S1d', 'S2a', 'S2b', 'S2c', 'S2d']:
        a['note'] += ' ICU, intensive care unit. BUN, blood urea nitrogen.'
    if k == '2B':
        a['note'] = a['note'].replace('HC0 robust', 'heteroskedasticity-consistent (HC0)')
    if k == 'S4d':
        a['note'] += ' GCS, Glasgow Coma Scale.'
from table_v24 import revise
revise(globals())

def write():
    for k, z in main.items():
        save(z, 'Table' + k, B / 'Tables' if k.startswith('S') else M)
    for dest, sup in [(M, False), (B / 'Tables', True)]:
        (dest / 'Table_notes.txt').write_text('\n\n'.join((a['title'] + '\n' + a['note'] for k, a in meta.items() if k.startswith('S') == sup)))
    (I / 'Table_source_map.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2))
if __name__ == '__main__':
    write()
