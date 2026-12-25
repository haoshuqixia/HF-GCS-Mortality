"""Join database-specific admission, ICU, treatment and diagnostic information."""

from common import *

def data(d):
    S = select(d)
    idx = {u: i for i, u in enumerate(S)}
    x = raw(d)
    assert len(S) == len(x)
    assert np.array_equal([s['e'] for s in S.values()], x.death)
    q = [dict(acute=0, chronic=0, shock=0, neuro=0, elective=0, post=0, medical=0, principal=0, cpr=0, nmb=0, urg=0, ventproc=0, htprior=np.nan) for _ in S]
    if d == 'm':
        H = {s['h']: idx[u] for u, s in S.items()}
        assert len(H) == len(S)
        a = {int(r[1]): r for r in mimic('hosp/admissions') if int(r[1]) in H}
        pmap = {}
        for r in mimic('icu/icustays'):
            u = int(r[2])
            if u not in S:
                continue
            i = idx[u]
            s = S[u]
            ar = a[s['h']]
            base = s['b']
            pmap[r[0]] = i
            start = (tm(ar[2]) - base) / 3600
            end = (tm(ar[3]) - base) / 3600
            death = (tm(ar[4]) - base) / 3600 if ar[4] else np.nan
            unit = r[3]
            o = (tm(r[6]) - base) / 3600
            q[i].update(admit=start, dis=end, dead=death, out=o, icuexp=int(0 <= death <= o), unit=unit, medical=int(unit in ['Medical Intensive Care Unit (MICU)', 'Coronary Care Unit (CCU)']), elective=int(ar[5] in ['ELECTIVE', 'SURGICAL SAME DAY ADMISSION']), urg=int(ar[5] == 'URGENT'), neuro=int(unit.startswith('Neuro')), day=r[5][:10])
        assert len(pmap) == len(x)
        for r in mimic('hosp/diagnoses_icd'):
            if int(r[1]) not in H:
                continue
            i = H[int(r[1])]
            c = r[3].strip()
            if c in ['I5021', 'I5023', 'I5031', 'I5033', 'I5041', 'I5043', 'I50811', 'I50813', '42821', '42823', '42831', '42833', '42841', '42843']:
                q[i]['acute'] = 1
            if c in ['I5022', 'I5032', 'I5042', 'I50812', '42822', '42832', '42842']:
                q[i]['chronic'] = 1
            if c in ['R570', '78551']:
                q[i]['shock'] = 1
            if r[2] == '1' and c.startswith(('428', 'I50')):
                q[i]['principal'] = 1
            if r[2] == '1' and c.startswith(('G', 'I6', 'S06', '430', '431', '432', '433', '434', '435', '436', '437', '438', '345', '348', '85')):
                q[i]['neuro'] = 1
        for r in mimic('hosp/procedures_icd'):
            if int(r[1]) not in H:
                continue
            i = H[int(r[1])]
            c = r[4]
            if c in ('9960', '9963', '5A12012'):
                q[i]['cpr'] = 1
            if (r[5] == '10' and c.startswith(('0', '02', '10')) or (r[5] == '9' and c[:2].isdigit() and (1 <= int(c[:2]) <= 86))) and r[3] < q[i]['day']:
                q[i]['priorproc'] = 1
        svc = {}
        for r in mimic('hosp/services'):
            if int(r[1]) not in H:
                continue
            i = H[int(r[1])]
            t = tm(r[2]) - S[int(listid[i])]['b']
            if t <= 0:
                svc[i] = max(svc.get(i, (-10000000000.0, '')), (t, r[4]))
        for i, z in enumerate(q):
            service = svc.get(i, (0, ''))[1]
            z['post'] = int(z['unit'] == 'PACU' or (z.get('priorproc', 0) and (service.endswith('SURG') or service in ('ORTHO', 'TRAUM', 'GU'))))
            z['surgical'] = int(service.endswith('SURG') or service in ('ORTHO', 'TRAUM', 'GU') or z['unit'] in ('PACU', 'Cardiac Vascular Intensive Care Unit (CVICU)', 'Surgical Intensive Care Unit (SICU)', 'Trauma SICU (TSICU)', 'Neuro Surgical Intensive Care Unit (Neuro SICU)'))
            z['medical'] *= int(not z['surgical'])
        for r in mimic('hosp/transfers'):
            if not r[1] or int(r[1]) not in H or (not r[5]):
                continue
            i = H[int(r[1])]
            diff = (tm(r[5]) - S[listid[i]]['b']) / 3600
            if -24 <= diff <= 0 and r[4] in ('PACU', 'Operating Room', 'Operating Room / PMCU', 'Surgery/Trauma'):
                q[i]['post'] = 1
        for r in mimic('hosp/omr'):
            if r[0] not in pmap or r[3] != 'Height (Inches)' or (not 120 <= num(r[4]) * 2.54 <= 225):
                continue
            i = pmap[r[0]]
            day = dt.date.fromisoformat(q[i]['day'])
            lag = (day - dt.date.fromisoformat(r[1])).days
            if 1 <= lag <= 1826 and lag < q[i].get('htlag', 9999):
                q[i].update(htprior=num(r[4]) * 2.54, htlag=lag)
        drugs = Counter()
        procs = []
        urows = []
        for r in mimic('icu/inputevents'):
            if not r[2] or int(r[2]) not in S or (not r[4]) or (not r[5]) or (not r[6]) or (r[23].lower() == 'rewritten'):
                continue
            u = int(r[2])
            i = idx[u]
            j = int(r[7])
            z = q[i]
            b = S[u]['b']
            t = tm(r[4]) - b
            if not (t < 86400 and tm(r[5]) >= b and (tm(r[6]) - b < 86400) and (num(r[8]) > 0 or num(r[10]) > 0)):
                continue
            if j in (221555, 222062, 229233):
                z['nmb'] = 1
            if j in (221668, 222168, 225150, 229420):
                z['sed2'] = min(z.get('sed2', 999), max(t, 0) / 3600)
            if j not in (221289, 229617, 221906, 221662, 221653) or not num(r[10]) > 0:
                continue
            drugs[j, r[11]] += 1
            rate = num(r[10])
            unit = r[11].lower()
            if unit in ['mcg/min', 'mcg/hour'] and num(r[18]) > 0:
                rate = rate / num(r[18]) / (60 if unit == 'mcg/hour' else 1)
            elif unit != 'mcg/kg/min':
                continue
            key = {221289: 'epi', 229617: 'epi', 221906: 'norepi', 221662: 'dop', 221653: 'dob'}[j]
            z[key] = max(z.get(key, 0), rate)
        save([dict(item=k[0], unit=k[1], n=v) for k, v in drugs.items()], 'M_drug_units')
        for r in mimic('icu/procedureevents'):
            if not r[2] or int(r[2]) not in S or (not r[4]) or (not r[5]) or (r[19].lower() == 'rewritten'):
                continue
            u = int(r[2])
            b = S[u]['b']
            t = tm(r[4]) - b
            end = tm(r[5]) - b
            if int(r[7]) == 225792 and t < 86400 and (end > 0):
                procs.append((idx[u], max(0, t), min(86400, end)))
                q[idx[u]]['ventproc'] = 1
        save(pd.DataFrame(procs, columns=['i', 't', 'end']), 'ventproc', D)
        for r in mimic('icu/outputevents'):
            if not r[2] or int(r[2]) not in S or (not r[4]) or (not r[5]) or (not r[7]):
                continue
            u = int(r[2])
            j = int(r[6])
            b = S[u]['b']
            t = tm(r[4]) - b
            if j in [226557, 226558, 226559, 226560, 226561, 226563, 226564, 226565, 226567, 226584, 227488, 227489] and 0 <= t < 86400 and (0 <= tm(r[5]) - b < 86400):
                v = num(r[7])
                urows.append((idx[u], t, j, -abs(v) if j == 227488 else v))
        save(pd.DataFrame(urows, columns=['i', 't', 'item', 'val']), 'urine', D)
    else:
        hosp = {r[0]: r[1:] for r in eicu('hospital')}
        pids = set()
        adms = set()
        for r in eicu('patient'):
            u = int(r[0])
            if u not in idx:
                continue
            i = idx[u]
            pids.add(r[28])
            adms.add(r[1])
            unit = r[17]
            dx = r[7].lower()
            q[i].update(admit=int(r[10]) / 60, dis=int(r[14]) / 60, dead=int(r[14]) / 60 if r[16] == 'Expired' else np.nan, out=int(r[25]) / 60, icuexp=int(r[27] == 'Expired'), unit=unit, origin=r[19], hospfrom=r[11], size=hosp[r[5]][0], teaching=hosp[r[5]][1], region=hosp[r[5]][2], medical=int(unit in ('MICU', 'Cardiac ICU')), surgical=int(unit in ('SICU', 'CTICU', 'CSICU', 'CCU-CTICU')), post=int(r[19] in ('Operating Room', 'Recovery Room', 'PACU')), principal=int(dx.startswith('chf, congestive heart failure')), neuro=int(unit == 'Neuro ICU' or bool(re.search('stroke|neurolog|coma/|seizure|intracranial|subdural|brain injury', dx))), cpr=int('cardiac arrest' in dx and dx.startswith('cardiac arrest')))
        assert len(pids) == len(adms) == len(x)
        for r in eicu('apachePredVar'):
            if int(r[1]) in idx:
                z = q[idx[int(r[1])]]
                z['elective'] = max(z['elective'], int(r[27] == '1'))
                z['apachedoc'] = 1
        for r in eicu('diagnosis'):
            if int(r[1]) in idx and 0 <= int(r[3]) < 1440 and ('cardiogenic shock' in r[4].lower()):
                q[idx[int(r[1])]]['shock'] = 1
        for r in eicu('treatment'):
            if int(r[1]) in idx and 0 <= int(r[2]) < 1440 and re.search('\\bcpr\\b|cardiopulmonary resuscitation', r[3], re.I):
                q[idx[int(r[1])]]['cpr'] = 1
        for r in eicu('infusionDrug'):
            if int(r[1]) in idx and 0 <= int(r[2]) < 1440 and re.search('atracurium|vecuronium|rocuronium|pancuronium|succinylcholine', r[3], re.I):
                q[idx[int(r[1])]]['nmb'] = 1
    for i, r in enumerate(q):
        assert abs(x.icu.iloc[i] - r['out'] / 24) < 0.0001 and np.isclose((r['dead'] if x.expired.iloc[i] else r['dis']) / 24, x.time.iloc[i])
        r.pop('day', None)
    z = pd.DataFrame(q)
    z.to_pickle(D / (d + 'meta.pkl'))
    print(d, z.shape, z[['elective', 'post', 'principal', 'medical', 'nmb', 'shock', 'cpr']].sum().to_dict(), flush=True)
if __name__ == '__main__':
    d = sys.argv[1]
    listid = list(select(d))
    data(d)
