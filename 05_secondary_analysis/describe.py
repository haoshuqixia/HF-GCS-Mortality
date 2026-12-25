"""Summarize baseline variables and evaluate Gray's test at rho zero. The score and covariance use the tie corrections of Gray (1988) as in cmprsk, with administrative censoring only at day 28."""

from estimate import *
from scipy.stats import kruskal, chi2_contingency, fisher_exact
import json
fields = dict(age='Age, years', male='Male', bmi='BMI, kg/m²', ed='ED route', postop='Elective / postoperative proxy', af='Atrial fibrillation', htn='Hypertension', dm='Diabetes', ckd='Chronic kidney disease', cad='Coronary disease', stroke='Prior cerebrovascular disease', copd='COPD', dementia='Dementia', hr='Heart rate, bpm', map='MAP, mmHg', rr='Respiratory rate, /min', spo='SpO2, %', sbp='Cuff SBP, mmHg', temp='Temperature, °C', creat='Creatinine, mg/dL', bun='BUN, mg/dL', na='Sodium, mmol/L', k='Potassium, mmol/L', hgb='Hemoglobin, g/dL', plt='Platelets, 10⁹/L', wbc='WBC, 10⁹/L', glu='Glucose, mg/dL', rdw='RDW, %', lact='Lactate, mmol/L', alb='Albumin, g/dL', venttimebin='Ventilation / airway record', sedbin='Sedative infusion', pressorbin='Vasopressor infusion', rrt='Renal replacement record', first='First GCS', last='Last GCS', minimum='Minimum GCS', hours='GCS hours recorded', fh='First hour bin', lh='Last hour bin', icu='ICU stay, days', los='Hospital stay, days', death='28-day in-hospital death')
bins = binary + ['male', 'venttimebin', 'sedbin', 'pressorbin', 'rrt', 'death']

def desc(x, k):
    v = x[k].dropna()
    if len(v) == 0:
        return '—'
    if k in bins:
        return f'{int(v.sum()):,} ({100 * v.mean():.1f}%)'
    a, b, c = v.quantile([0.25, 0.5, 0.75])
    return f'{b:.1f} ({a:.1f}–{c:.1f})'

def smd(a, b, k):
    v = a[k].dropna()
    u = b[k].dropna()
    den = np.sqrt((v.var() + u.var()) / 2)
    return (v.mean() - u.mean()) / den if den > 0 else np.nan

def gray(x):
    assert (x.loc[x.event == 0, 'exitday'] == 28).all()
    events = x[x.event != 0]
    tm, idx = np.unique(events.exitday, return_inverse=True)
    n = np.bincount(x.grp)
    N = n.sum()
    K = len(n)
    h = np.zeros((len(tm), K, 2))
    np.add.at(h, (idx, events.grp.values, events.event.values - 1), 1)
    d, j = (h[:, :, 0], h[:, :, 1])
    D = d.sum(axis=1, keepdims=True)
    after = n - np.cumsum(d + j, axis=0)
    before = after + d + j
    assert after.min() > 0
    rem = n - d.cumsum(0) + d
    U = (d - D * rem / rem.sum(1, keepdims=True)).sum(0)[:-1]
    A = (np.diag(n) - np.outer(n, n) / N)[:-1]
    surv = (N - D.cumsum(axis=0)) / N
    dt = D / (N * surv + D)
    delta = dt.sum() - dt.cumsum(0)
    q = surv / (after / n)
    f1 = np.where(D > 1, 1 - (D - 1) / (N * before / n - 1), 1)
    f2 = np.where(j > 1, 1 - (j - 1) / (before - 1), 1)
    weight = ((1 + delta * (1 - q)) ** 2 * D * f1 / (N * n) + (delta * q) ** 2 * j * f2 / n ** 2).sum(0)
    V = A * weight @ A.T
    stat = U @ np.linalg.solve(V, U)
    B = rem / rem.sum(1, keepdims=True)
    w = D * (rem.sum(1, keepdims=True) - D) / (rem.sum(1, keepdims=True) - 1)
    V2 = (np.diag((B * w).sum(0)) - B.T @ (B * w))[:-1, :-1]
    return dict(chi2=stat, df=K - 1, p=chi2.sf(stat, K - 1), score_check=U @ np.linalg.solve(V2, U))
