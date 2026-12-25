"""Resolve run-specific paths and load cohort or aggregate outputs."""

import os, sys, json, hashlib, csv, datetime as dt, subprocess
from pathlib import Path
root = Path(os.environ['HF_RUN'])
os.chdir(root)
os.umask(63)
for k in ['OPENBLAS_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS']:
    os.environ[k] = '1'
D = root / '04_Cohort_Construction/private'
D.mkdir(exist_ok=True)
os.environ['MPLCONFIGDIR'] = str(D / 'mpl')
b = root / 'cohort'
src = b / '04_Derived_Data'
P = root / 'Data'
T = P / 'All'
Q = root / '05_QA'
import pandas as pd, numpy as np
names = {'m': 'MIMIC-IV', 'e': 'eICU-CRD'}

def xdata(d):
    return pd.read_pickle(src / (d + '.pkl'))

def save(a, n, f=T):
    if not isinstance(a, pd.DataFrame):
        a = pd.DataFrame(a)
    a.to_csv(f / (n + '.csv'), index=False, float_format='%.14g')

def read(n, f=T):
    return pd.read_csv(f / (n + '.csv'), keep_default_na=False, na_values=[''])

def sha(p):
    return hashlib.file_digest(open(p, 'rb'), 'sha256').hexdigest()

def gate():
    assert (root / 'status/cohort.ok').exists()

def oldmod():
    import model
    os.chdir(root)
    os.environ['MPLCONFIGDIR'] = str(D / 'mpl')
    return model

def master():
    return {k: pd.DataFrame(v) for k, v in json.loads((P / 'results.json').read_text()).items()}
