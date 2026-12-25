"""Stream the large compressed event tables using the selected cohort index."""

from cohorts import *
from contextlib import contextmanager
import sys, os, time, io
from pathlib import Path
W = Path('.work')
W.mkdir(mode=448, exist_ok=True)

def select(d):
    s = selectall(d)
    return {u: s[u] for u in sorted(s) if 'HF' in s[u]['groups']}

@contextmanager
def source(d, key):
    if d == 'm':
        with gzip.open(M / (key + '.csv.gz'), 'rb') as f:
            yield f
    else:
        with zipfile.ZipFile(E) as z:
            with gzip.open(z.open(E.stem + '/' + key + '.csv.gz'), 'rb') as f:
                yield f

def scan(d, kind):
    S = select(d)
    lab = kind == 'lab'
    ident = {str(s['h'] if d == 'm' and lab else u).encode(): (idx, s['b']) for idx, (u, s) in enumerate(S.items())}
    print(d, kind, len(ident), flush=True)
    cat = {'chart': 'icu/chartevents', 'lab': 'hosp/labevents' if d == 'm' else 'lab', 'nurse': 'nurseCharting', 'vital': 'vitalPeriodic', 'bp': 'vitalAperiodic'}[kind]
    tags = set(b'220045 220210 220277 220179 220180 220181 220739 223900 223901 226732 223849 229314 224684 224688 220339 226512 226531 223761 223762 226730 226707 220052'.split())
    labs = dict(zip((b'50912,51006,50983,50902,50882,51222,51277,51265,51301,50931,50862,50971,50960,50970,50813' if d == 'm' else b'creatinine,BUN,sodium,chloride,bicarbonate,Hgb,RDW,platelets x 1000,WBC x 1000,glucose,albumin,potassium,magnesium,phosphate,lactate').split(b','), range(15)))
    out = W / (d + kind + '.gz')
    n = 0
    now = time.time()
    with source(d, cat) as f, gzip.open(out, 'wt', compresslevel=1) as w:
        next(f)
        for ln in f:
            if kind == 'nurse' and (not (b'Glasgow' in ln or b'GCS' in ln)):
                continue
            if d == 'm':
                h = ln.split(b',', 3)
                if len(h) < 4 or h[2] not in ident:
                    continue
                i, b = ident[h[2]]
                r = h[-1].rstrip().split(b',', 8)
                if len(r) < 8:
                    continue
                try:
                    if lab:
                        if r[1] not in labs:
                            continue
                        t = tm(r[3].decode()) - b
                        if 0 <= t < 86400 and 0 <= tm(r[4].decode()) - b < 86400 and r[6]:
                            w.write(f'{i},{t},{labs[r[1]]},{float(r[6])}\n')
                        else:
                            continue
                    else:
                        if r[3] not in tags:
                            continue
                        t = tm(r[1].decode()) - b
                        if not (0 <= t < 86400 and 0 <= tm(r[2].decode()) - b < 86400):
                            continue
                        if b'"' in ln:
                            r = next(csv.reader([ln.decode(errors='replace').rstrip()]))[3:]
                            val = r[4]
                            num = r[5]
                            warn = r[7]
                        else:
                            val = r[4].decode(errors='replace')
                            num = r[5].decode()
                            warn = r[7].decode()
                        if warn == '1':
                            continue
                        tag = int(h[3].split(b',', 4)[3])
                        if tag in (223900, 226732, 223849, 229314):
                            flag = int(bool(re.search('ET/|trach|intubat|endotracheal|ett|unable to assess', val, re.I))) if tag in (223900, 226732) else int(not re.search('bipap|cpap|non.invasive|standby|off', val, re.I))
                        else:
                            flag = 0
                        if num or tag in (226732, 223849, 229314, 223900):
                            w.write(f'{i},{t},{tag},{num},{flag}\n')
                        else:
                            continue
                except (ValueError, IndexError):
                    continue
            else:
                h = ln.split(b',', 2)
                if len(h) < 3 or h[1] not in ident:
                    continue
                i, _ = ident[h[1]]
                r = h[2].rstrip().split(b',')
                try:
                    t = int(r[0]) * 60
                    if not 0 <= t < 86400:
                        continue
                    if kind == 'nurse':
                        if not 0 <= int(r[1]) < 1440:
                            continue
                        if b'GCS Total' in ln:
                            x = float(r[-1].strip(b'"'))
                            if 3 <= x <= 15 and x.is_integer():
                                w.write(f'{i},{t},1,{x},0\n')
                            else:
                                continue
                        elif b'Verbal' in ln and re.search(b'intubat|trach|unable|ETT|1T|not testable', r[-1], re.I):
                            w.write(f'{i},{t},2,0,1\n')
                        else:
                            continue
                    elif lab:
                        if b'"' in ln:
                            r = [v.encode() for v in next(csv.reader([ln.decode(errors='replace')]))[2:]]
                        if r[2] not in labs or not r[3] or (not 0 <= int(r[7]) < 1440):
                            continue
                        w.write(f'{i},{t},{labs[r[2]]},{float(r[3])}\n')
                    else:
                        vals = [r[j].decode() for j in ([3, 4, 2, 9, 1] if kind == 'vital' else [1, 2, 3])]
                        if any(vals):
                            w.write(f'{i},{t},' + ','.join(vals) + '\n')
                        else:
                            continue
                except (ValueError, IndexError):
                    continue
            n += 1
            if n % 1000000 == 0:
                print(n, round(time.time() - now), flush=True)
    print('done', d, kind, n, round(time.time() - now), flush=True)
if __name__ == '__main__':
    for key in sys.argv[2:]:
        scan(sys.argv[1], key)
