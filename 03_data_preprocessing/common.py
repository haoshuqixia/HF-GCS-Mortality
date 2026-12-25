"""Establish the restricted cohort workspace and shared input functions."""

import os, sys, json, hashlib, subprocess, datetime as dt
from pathlib import Path
root = Path(os.environ['HF_RUN']) / 'cohort'
os.chdir(root)
os.umask(63)
for key in ['OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS']:
    os.environ[key] = '1'
os.environ['MPLCONFIGDIR'] = str(root / '04_Derived_Data/mpl')
from stream import select, source, tm, mimic, eicu, M, E
import numpy as np, pandas as pd
from collections import Counter, defaultdict
import csv, re, gzip
D = root / '04_Derived_Data'
old = D / 'V1/code/.work'
V = D / 'V1/tables'
T = root / '14_Tables'
Q = root / '05_QA'
names = {'m': 'MIMIC-IV', 'e': 'eICU-CRD'}

def save(x, k, folder=T):
    if not isinstance(x, pd.DataFrame):
        x = pd.DataFrame(x)
    x.to_csv(folder / (k + '.csv'), index=False, float_format='%.12g')

def read(k, folder=T):
    return pd.read_csv(folder / (k + '.csv'), keep_default_na=False, na_values=[''])

def raw(d):
    return pd.read_csv(old / (d + 'ready.csv.gz'))

def frame(d):
    return pd.read_pickle(D / (d + '.pkl'))

def sha(p):
    return hashlib.file_digest(open(p, 'rb'), 'sha256').hexdigest()

def num(x):
    try:
        return float(x)
    except:
        return np.nan
