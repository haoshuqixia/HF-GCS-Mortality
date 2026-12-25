"""Check the recorded ICU exit time against transfer and hospital records."""

from display import *
import gzip, datetime
os.chdir(root / 'Private')
from stream import select, mimic, tm
os.chdir(root)
S0 = select('m')
h = {u: i for i, u in enumerate(S0)}
x = pd.read_pickle(root / 'cohort/04_Derived_Data/m.pkl')
assert len(h) == len(x)
adm = {s['h']: h[u] for u, s in S0.items()}
a = {int(r[1]): r for r in mimic('hosp/admissions') if int(r[1]) in adm}
icu = {int(r[2]): r for r in mimic('icu/icustays') if int(r[2]) in h}
match = set()
unit = set()
eol = {(r[1], r[6]): u for u, r in icu.items()}
for t in mimic('hosp/transfers'):
    u = eol.get((t[1], t[6]))
    if u is not None:
        match.add(u)
        if t[4] == icu[u][4]:
            unit.add(u)
z = []
for u, i in h.items():
    r = icu[u]
    ar = a[int(r[1])]
    t = tm(r[5])
    end = tm(ar[4] if ar[4] else ar[3])
    assert abs(x.out.iat[i] * 3600 - (tm(r[6]) - t)) < 1e-05 and abs(x.time.iat[i] * 86400 - (end - t)) < 1e-05
    z.append([i, tm(r[6]) - end > 3600, ar[4] != '' and end - t <= 28 * 86400, u in match, u in unit, ar[3] == ar[4], (tm(r[6]) - end) / 3600])
q = pd.DataFrame(z, columns=['i', 'late', 'dead', 'transfer', 'careunit', 'same', 'hours']).set_index('i')
assert q.dead.eq(x.death.astype(bool)).all()
q = q.loc[x.cc].copy()
rs = []
for label, mask in {'All': q.index >= 0, 'Excluded': q.late, 'Excluded deaths': q.late & q.dead, 'Retained deaths': ~q.late & q.dead, 'Non-events': ~q.dead}.items():
    y = q[mask]
    rs.append(dict(subset=label, N=len(y), events=y.dead.sum(), outtime_transfer=y.transfer.sum(), same_last_unit=y.careunit.sum(), death_discharge_equal=y.same.sum(), excluded=y.late.sum(), late_pct=100 * y.late.mean()))
save(rs, 'Transfer_audit', B)
print(pd.DataFrame(rs).to_string(index=False))
