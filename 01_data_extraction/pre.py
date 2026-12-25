"""Identify earlier height measurements and first-day medication signals."""

from common import *
S = select('m')
uid = {str(k).encode(): i for i, k in enumerate(S)}
sid = {r[0].encode(): uid[r[2].encode()] for r in mimic('icu/icustays') if r[2].encode() in uid}
bs = [s['b'] for s in S.values()]
rec = []
pat = re.compile(b',(22721[0-5]|229788|22670[7]|226730|226432),')
with source('m', 'icu/chartevents') as f:
    for ln in f:
        h = ln.split(b',', 3)
        if h[0] not in sid or not pat.search(ln):
            continue
        r = next(csv.reader([ln.decode(errors='replace')]))
        i = sid[h[0]]
        t = tm(r[4]) - bs[i]
        st = tm(r[5]) - bs[i] if r[5] else -10000000000.0
        if r[10] == '1':
            continue
        if r[6] in ('226707', '226730') and -1826 * 86400 < t < 0 and (t - 86400 <= st < 0) and (120 <= num(r[8]) * (2.54 if r[6] == '226707' else 1) <= 225):
            rec.append((i, t, 'ht', num(r[8]) * (2.54 if r[6] == '226707' else 1)))
        if h[2] in uid and 0 <= t < 86400 and (0 <= st < 86400):
            if r[6] in ['227213', '227214', '227215', '229788'] and num(r[8]) > 0 or (r[6] == '226432' and re.search('curonium|atracurium|succ', r[7], re.I)):
                rec.append((i, t, 'nmb', 1))
            if r[6] in ['227210', '227211', '227212'] and num(r[8]) > 0:
                rec.append((i, t, 'sed2', 1))
save(pd.DataFrame(rec, columns='i t tag val'.split()), 'other', D)
print(Counter((r[2] for r in rec)))
