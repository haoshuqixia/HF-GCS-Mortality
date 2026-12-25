"""Resolve the output paths for presentation files from the current run."""

import os, sys, hashlib, json, csv, re, shutil, subprocess
from pathlib import Path
import numpy as np, pandas as pd
root = Path(os.environ['HF_RUN'])
os.chdir(root)
os.umask(63)
check = root
C = Path(os.environ['HF_CODE']) / '07_figures'
F = root / 'Figures/Main'
S = root / 'Figures/Supplement'
B = root / 'Data'
M = B / 'Displays'
I = B / 'Figure_sources'
Q = root / 'QA'
Y = Q / 'Render'
D = check / '04_Cohort_Construction/private'
Y.mkdir(exist_ok=True)
prefix = 'V2.4_FCVM_'
names = {'m': 'MIMIC-IV', 'e': 'eICU-CRD'}
os.environ['MPLCONFIGDIR'] = str(Q / 'cache')
ref = B / 'results.json'

def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def master():
    return {k: pd.DataFrame(rows) for k, rows in json.loads(ref.read_text()).items()}

def save(obj, n, folder=Q):
    pd.DataFrame(obj).to_csv(folder / (n + '.csv'), index=False, float_format='%.14g')
