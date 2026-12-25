"""Read the authorized gzip tables in place without extracting an archive."""

from pathlib import Path
from collections import defaultdict, Counter
import zipfile, gzip, csv, re
import os
M = Path(os.environ['HF_MIMIC'])
E = Path(os.environ['HF_EICU'])

def eicu(f):
    with zipfile.ZipFile(E) as z:
        with gzip.open(z.open(f'{E.stem}/{f}.csv.gz'), 'rt', errors='replace') as data:
            reader = csv.reader(data)
            next(reader)
            yield from reader

def mimic(f):
    with gzip.open(M / (f + '.csv.gz'), 'rt') as data:
        it = csv.reader(data)
        next(it)
        yield from it
