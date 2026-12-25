"""Select a single eligible heart failure stay per patient in source order."""

from util import *
import datetime as dt, hashlib
parse = dt.datetime.fromisoformat

def tm(t):
    return int((parse(t) - dt.datetime(1970, 1, 1)).total_seconds() // 1)

def selectall(database):
    result = defaultdict(list)
    side = {}
    if database == 'm':
        ages = {r[0]: (int(r[2]), int(r[3]), r[1]) for r in mimic('hosp/patients')}
        D = defaultdict(set)
        for r in mimic('hosp/diagnoses_icd'):
            c = r[3]
            if c.startswith(('428', 'I50')):
                D[r[1]].add('HF')
            if c.startswith(('410', 'I21', 'I22')):
                D[r[1]].add('AMI')
            if c in ('42731', 'I480', 'I481', 'I4811', 'I4819', 'I482', 'I4820', 'I4821', 'I4891'):
                D[r[1]].add('AF')
            if c.startswith(('4140', 'I251')):
                D[r[1]].add('CAD')
            if c in ('78551', 'R570'):
                D[r[1]].add('CS')
            if c.startswith(('I46', '4275')):
                D[r[1]].add('CA')
        adm = {r[1]: (r[3], r[4], r[-1]) for r in mimic('hosp/admissions') if r[1] in D}
        stays = {}
        for r in mimic('icu/icustays'):
            if r[5] and r[6] and (r[1] in D) and (r[1] not in stays or (r[5], r[2]) < (stays[r[1]][5], stays[r[1]][2])):
                stays[r[1]] = r
        for hadm, r in stays.items():
            ag, yr, sex = ages[r[0]]
            if ag + int(r[5][:4]) - yr < 18:
                continue
            side[int(r[2])] = (min(90, ag + int(r[5][:4]) - yr), {'F': 0, 'M': 1}.get(sex, float('nan')))
            base = tm(r[5])
            ul = (parse(r[6]) - parse(r[5])).total_seconds() / 60
            dis, death, flag = adm[hadm]
            if not dis or flag not in ('0', '1') or (flag == '1' and (not death)) or (flag == '0' and death):
                continue
            end = (parse(death if flag == '1' else dis) - parse(r[5])).total_seconds() / 60
            if end <= 1440 or ul <= 1440:
                continue
            event = int(flag == '1' and end <= 40320)
            for g in D[hadm]:
                result[r[0], g].append((r[5], int(r[2]), int(hadm), base, event, 0))
    else:
        D = defaultdict(set)
        pats = {}
        for r in eicu('patient'):
            if r[20] != '1' or not r[28] or r[16] not in ('Alive', 'Expired') or (not r[3]) or r[3].startswith('<'):
                continue
            if not r[3].startswith('>') and int(r[3]) < 18:
                continue
            if not r[14] or not r[25] or int(r[14]) <= 1440 or (int(r[25]) <= 1440):
                continue
            side[int(r[0])] = (90 if r[3].startswith('>') else min(90, int(r[3])), {'Female': 0, 'Male': 1}.get(r[2], float('nan')))
            pats[r[0]] = (r[28], int(r[16] == 'Expired' and int(r[14]) <= 40320), int(r[5]), r[12])
        for r in eicu('diagnosis'):
            if r[1] not in pats:
                continue
            c = r[4].lower()
            if c.startswith('cardiovascular|ventricular disorders|congestive heart failure'):
                D[r[1]].add('HF')
            if c.startswith('cardiovascular|chest pain / ashd|acute coronary syndrome|acute myocardial infarction'):
                D[r[1]].add('AMI')
            if c.startswith('cardiovascular|arrhythmias|atrial fibrillation'):
                D[r[1]].add('AF')
            if c.startswith('cardiovascular|chest pain / ashd|coronary artery disease'):
                D[r[1]].add('CAD')
            if c.startswith('cardiovascular|shock / hypotension|cardiogenic shock'):
                D[r[1]].add('CS')
            if c.startswith('cardiovascular|cardiac arrest|cardiac arrest'):
                D[r[1]].add('CA')
        for u, ds in D.items():
            pat, event, hosp, year = pats[u]
            for g in ds:
                result[pat, g].append((year + hashlib.sha256(('cv28_' + u).encode()).hexdigest(), int(u), int(u), 0, event, hosp))
    S = defaultdict(dict)
    for (p, g), li in result.items():
        t, u, h, b, e, site = min(li)
        S[u].update(h=h, b=b, e=e, site=site, demo=side[u])
        S[u].setdefault('groups', []).append(g)
    return {k: v for k, v in S.items() if set(v['groups']).intersection({'HF', 'AF', 'AMI', 'CAD'})}
