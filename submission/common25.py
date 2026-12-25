"""Load only aggregate products from a completed, authorized run."""
import json, csv, sys, os, re, shutil
from pathlib import Path
D=Path(sys.argv[1]).resolve()
O=Path(sys.argv[2]).resolve()
S=O/'03_Supplementary_Materials'
F=O/'04_Supplementary_Figures'
M=O/'01_Manuscript'
for p in (S,F,M,O/'02_Main_Figures'):p.mkdir(exist_ok=True,parents=True)
source=D/'Data'
master=next(p for p in (source/'results.json',source/'master_results_v2_2.json') if p.exists())
R=json.loads(master.read_text())
def rows(name,**kw):
 return [r for r in R[name] if all(r[k]==v for k,v in kw.items())]
def one(name,**kw):
 a=rows(name,**kw)
 assert len(a)==1,(name,kw,len(a))
 return a[0]
def table(name):
 return list(csv.reader((source/('Displays' if name[0]!='S' else 'Tables')/('Table'+name+'.csv')).open(encoding='utf-8-sig')))
names=['MIMIC-IV','eICU-CRD']
font='Times New Roman'
