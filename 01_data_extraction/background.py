"""Derive outcomes, comorbidities, treatment times and screening counts."""

from stream import *
import numpy as np, pandas as pd, json

def num(x):
    try:
        return float(x)
    except:
        return np.nan

def assemble(d):
    S = select(d)
    ids = {u: j for j, u in enumerate(S)}

    def fresh(s):
        z = dict(age=s['demo'][0], male=s['demo'][1], site=s['site'], death=s['e'])
        z.update({k: 0 for k in 'af cad dm htn ckd copd stroke dementia brain arrest hfprior hfearly postop ed cardiac rrt'.split()})
        z.update({k: np.nan for k in 'bmi sed pressor airway vent'.split()})
        return z
    vals = {u: fresh(s) for u, s in S.items()}

    def mark(u, key, h):
        z = vals[u]
        z[key] = h if not np.isfinite(z[key]) else min(h, z[key])
    counts = []
    hset = set()
    if d == 'm':
        H = {s['h']: u for u, s in S.items()}
        dx = {'af': ('42731', 'I480', 'I481', 'I482', 'I4891'), 'cad': ('4140', 'I25', '412', 'I252', 'Z951', 'Z955', 'V4581', 'V4582'), 'dm': ('250', 'E10', 'E11', 'E13'), 'htn': ('401', '402', '403', '404', '405', 'I10', 'I11', 'I12', 'I13', 'I15'), 'ckd': ('585', 'N18', 'Z992', 'V451'), 'copd': ('491', '492', '496', 'J43', 'J44'), 'stroke': ('438', 'I69', 'Z8673', 'V1254'), 'dementia': ('290', '2941', '3310', 'F00', 'F01', 'F02', 'F03', 'G30'), 'brain': ('I60', 'I61', 'I62', 'I63', 'I64', 'S06', 'G931', '430', '431', '432', '434', '436', '850', '851', '852', '853', '854', '3481'), 'arrest': ('I46', '4275')}
        for r in mimic('hosp/diagnoses_icd'):
            h = int(r[1])
            c = r[3]
            if c.startswith(('428', 'I50')):
                hset.add(h)
            if h not in H:
                continue
            z = vals[H[h]]
            if (c.startswith(('428', 'I50')) or c in ('I110', 'I130', 'I132', '40201', '40211', '40291', '40401', '40403', '40411', '40413', '40491', '40493')) and r[2] == '1':
                z['hfprior'] = 1
            for k, pat in dx.items():
                if c.startswith(pat):
                    z[k] = 1
        ages = {r[0]: (int(r[2]), int(r[3])) for r in mimic('hosp/patients')}
        adm = {int(r[1]): r for r in mimic('hosp/admissions') if int(r[1]) in hset}
        stays = {}
        for r in mimic('icu/icustays'):
            h = int(r[1])
            if h not in hset or not r[5] or (not r[6]):
                continue
            if h not in stays or (r[5], r[2]) < (stays[h][5], stays[h][2]):
                stays[h] = r
        adult = valid = eligible = 0
        for h, r in stays.items():
            a, y = ages[r[0]]
            if a + int(r[5][:4]) - y < 18:
                continue
            adult += 1
            ar = adm[h]
            flag = ar[-1]
            if not ar[3] or flag not in ('0', '1') or bool(ar[4]) != (flag == '1'):
                continue
            valid += 1
            start = tm(r[5])
            end = tm(ar[4] if flag == '1' else ar[3]) - start
            icu = tm(r[6]) - start
            if min(icu, end) <= 86400:
                continue
            eligible += 1
            u = int(r[2])
            if u in S:
                z = vals[u]
                z.update(time=end / 86400, expired=int(flag), icu=icu / 86400, los=(tm(ar[3]) - tm(ar[2])) / 86400, ed=int(bool(ar[13])), cardiac=int('CVICU' in r[3]), postop=int(ar[5] in ('ELECTIVE', 'SURGICAL SAME DAY ADMISSION')))
        counts = [len(stays), adult, valid, eligible, len(S)]
        drugs = {v: k for k, l in {'sed': [221668, 222168, 225150, 229420], 'pressor': [221289, 221662, 221749, 221906, 222315, 229617, 229630]}.items() for v in l}
        for r in mimic('icu/inputevents'):
            if not r[2] or int(r[2]) not in S or (not r[4]) or (not r[6]) or (r[23].lower() == 'rewritten') or (int(r[7]) not in drugs):
                continue
            u = int(r[2])
            t = tm(r[4]) - S[u]['b']
            store = tm(r[6]) - S[u]['b']
            if 0 <= t < 86400 and 0 <= store < 86400 and (num(r[10]) > 0):
                mark(u, drugs[int(r[7])], t / 3600)
        for r in mimic('icu/procedureevents'):
            if not r[2] or int(r[2]) not in S or (not r[4]) or (not r[6]) or (r[19].lower() == 'rewritten') or (int(r[7]) not in (225441, 225802, 225803, 225805, 225809, 225955)):
                continue
            u = int(r[2])
            if 0 <= tm(r[4]) - S[u]['b'] < 86400 and 0 <= tm(r[6]) - S[u]['b'] < 86400:
                vals[u]['rrt'] = 1
    else:
        dx = {'af': 'atrial fibrillation', 'cad': 'coronary artery disease|angina|cabg -|procedural coronary intervention|/mi -', 'dm': 'diabetes mellitus|dependent diabetes', 'htn': '(?<!pulmonary )(?<!portal )(?<!intracranial )hypertension', 'ckd': 'chronic kidney|chronic renal|renal insufficiency -|renal failure -|renal failure-', 'copd': 'copd|chronic obstructive', 'stroke': '/stroke -|/tia\\(s\\)', 'dementia': 'dementia|alzheimer'}
        pats = {k: re.compile(p) for k, p in dx.items()}
        for file in ['diagnosis', 'pastHistory']:
            for r in eicu(file):
                u = int(r[1])
                v = r[4 if file == 'diagnosis' else 5].lower()
                if file == 'diagnosis' and v.startswith('cardiovascular|ventricular disorders|congestive heart failure'):
                    hset.add(u)
                if u not in S:
                    continue
                z = vals[u]
                if file == 'diagnosis':
                    if v.startswith('cardiovascular|ventricular disorders|congestive heart failure'):
                        if 0 <= int(r[3]) < 1440:
                            z['hfearly'] = 1
                        if r[6].lower() == 'primary':
                            z['hfprior'] = 1
                    if re.search('stroke|intracranial hemorrhage|intracerebral hemorrhage|subarachnoid hemorrhage|cerebral infarct|brain injury|subdural|epidural hematoma|anoxic|post-anoxic|head trauma|head injury', v):
                        z['brain'] = 1
                    if 'cardiac arrest' in v:
                        z['arrest'] = 1
                    if not 0 <= int(r[3]) < 1440:
                        continue
                elif not r[3] or int(r[3]) >= 1440:
                    continue
                for k, p in pats.items():
                    if p.search(v):
                        z[k] = 1
        first = adult = valid = eligible = 0
        for r in eicu('patient'):
            u = int(r[0])
            if u not in hset or r[20] != '1':
                continue
            first += 1
            if not r[3] or r[3].startswith('<') or (not r[3].startswith('>') and int(r[3]) < 18):
                continue
            adult += 1
            if not r[28] or r[16] not in ('Alive', 'Expired') or (not r[14]) or (not r[25]):
                continue
            valid += 1
            if min(int(r[14]), int(r[25])) <= 1440:
                continue
            eligible += 1
            if u in S:
                z = vals[u]
                z.update(time=int(r[14]) / 1440, expired=int(r[16] == 'Expired'), icu=int(r[25]) / 1440, los=(int(r[14]) - int(r[10])) / 1440, ed=int('Emergency Department' in (r[19], r[11])), cardiac=int(r[17] in ('CSICU', 'CTICU', 'CCU-CTICU')), postop=int(r[19] in ('Operating Room', 'Recovery Room', 'PACU')))
                if 120 <= num(r[8]) <= 225 and 25 <= num(r[22]) <= 300:
                    z['bmi'] = num(r[22]) / (num(r[8]) / 100) ** 2
        counts = [first, adult, valid, eligible, len(S)]
        for f in ['infusionDrug', 'respiratoryCharting', 'respiratoryCare', 'treatment']:
            for r in eicu(f):
                u = int(r[1])
                if u not in S or not r[2] or (not 0 <= int(r[2]) < 1440):
                    continue
                h = int(r[2]) / 60
                if f == 'infusionDrug':
                    if not any((num(v) > 0 for v in [r[4], r[5]])):
                        continue
                    for k, p in {'sed': 'propofol|diprivan|midazolam|versed|dexmedetomidine|precedex', 'pressor': 'norepinephrine|levophed|noradrenaline|vasopressin|phenylephrine|neo-synephrine|dopamine|epinephrine|adrenaline'}.items():
                        if re.search(p, r[3], re.I):
                            mark(u, k, h)
                if f == 'respiratoryCharting' and r[3] and (0 <= int(r[3]) < 1440) and (r[5].lower() in ('peep', 'tidal volume (set)', 'vent rate')) and (num(r[6]) > 0):
                    mark(u, 'vent', h)
                if f == 'respiratoryCare' and r[4].lower() in ('oral ett', 'nasal ett', 'tracheostomy'):
                    mark(u, 'airway', h)
                if f == 'treatment':
                    if '|mechanical ventilation' in r[3].lower():
                        mark(u, 'vent', h)
                    if re.search('hemodialysis|peritoneal dialysis|renal replacement|cvvh|crrt|cavh', r[3], re.I) and 'catheter' not in r[3].lower():
                        vals[u]['rrt'] = 1
    a = pd.DataFrame(list(vals.values()))
    assert a.time.notna().all() and (a.expired & (a.time <= 28) == a.death).all()
    print(d, counts, a[['death', 'af', 'cad', 'ckd', 'dm', 'hfprior', 'hfearly', 'rrt']].sum().to_dict(), flush=True)
    a.to_csv(W / (d + 'base.csv'), index=False)
    (W / (d + 'flow.json')).write_text(json.dumps(counts))
if __name__ == '__main__':
    assemble(sys.argv[1])
