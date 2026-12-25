"""Retain component scores, entry times, laboratory and severity measurements."""

from common import *

def stream2(job):
    d = 'e' if job == 'nurse' else 'm'
    S = select(d)
    lab = job == 'lab'
    ids = {str(s['h'] if lab else u).encode(): (i, s['b']) for i, (u, s) in enumerate(S.items())}
    typ = {'chart': 'icu/chartevents', 'lab': 'hosp/labevents', 'nurse': 'nurseCharting'}[job]
    need = re.compile({'chart': b',(220739|223900|223901|223835|227214|229788|224639|226707|226730|226512|226531|223849|229314|226732),', 'lab': b',(50821|52033|50816|50885|50912|51265),', 'nurse': b'Glasgow|GCS Total|Temperature \\(|Respiratory Rate|Verbal Response|Respiratory rate|Glasgow Coma|GCS -'}[job])
    tags = {int(i) for i in re.findall(b'\\d{5,6}', need.pattern)}
    count = 0
    bad = 0
    with source(d, typ) as f, gzip.open(D / (job + '.csv.gz'), 'wt', compresslevel=1) as g:
        next(f)
        w = csv.writer(g)
        for ln in f:
            if not need.search(ln):
                continue
            h = ln.split(b',', 3)
            if len(h) < 4 or h[1 if d == 'e' else 2] not in ids:
                continue
            i, origin = ids[h[1 if d == 'e' else 2]]
            try:
                if d == 'm':
                    b = h[3].split(b',', 5)
                    if int(b[1 if lab else 3]) not in tags:
                        continue
                    t = tm(b[3 if lab else 1].decode()) - origin
                    if not -60 <= t <= 86400:
                        continue
                    r = next(csv.reader([ln.decode(errors='replace')]))
                    st = tm(r[7 if lab else 5]) - origin if r[7 if lab else 5] else -999999
                    if lab:
                        w.writerow([i, t, st, r[4], r[3], r[8] if r[4] == '52033' else r[9]])
                    else:
                        w.writerow([i, t, st, r[6], r[7][:65], r[8], r[10]])
                else:
                    t = int(h[2]) * 60
                    if not -60 <= t <= 86400:
                        continue
                    r = next(csv.reader([ln.decode(errors='replace')]))
                    if r[6] not in ['Eyes', 'Verbal', 'Motor', 'GCS Total', 'Respiratory Rate', 'Temperature (C)', 'Temperature (F)'] and 'gcs' not in r[6].lower():
                        continue
                    w.writerow([i, t, int(r[3]) * 60, r[6], r[7][:48]])
                count += 1
            except (ValueError, IndexError):
                bad += 1
    print(job, count, bad, flush=True)
if __name__ == '__main__':
    stream2(sys.argv[1])
