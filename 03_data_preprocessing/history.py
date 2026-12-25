"""Derive prior diagnoses using admissions ending before ICU entry."""

from common import *
import ast
src = ast.parse((Path(os.environ['HF_CODE']) / '01_data_extraction/background.py').read_text())
dx = next((ast.literal_eval(a.value) for a in ast.walk(src) if isinstance(a, ast.Assign) and getattr(a.targets[0], 'id', '') == 'dx' and ('42731' in ast.unparse(a.value))))
s = select('m')
k = {u: i for i, u in enumerate(s)}
keys = {r[0]: (k[int(r[2])], r[5]) for r in mimic('icu/icustays') if int(r[2]) in k}
vals = list(s.values())
h = {r[1]: keys[r[0]][0] for r in mimic('hosp/admissions') if r[0] in keys and r[3] and (r[3] < keys[r[0]][1]) and (r[1] != str(vals[keys[r[0]][0]]['h']))}
q = np.zeros((len(k), len(dx)), int)
for r in mimic('hosp/diagnoses_icd'):
    if r[1] in h:
        for j, v in enumerate(dx.values()):
            if r[3].startswith(v):
                q[h[r[1]], j] = 1
pd.DataFrame(q, columns=dx).to_pickle(D / 'past.pkl')
print(len(set(h.values())), q.sum(0))
