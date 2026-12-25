"""Build publication assets in a new directory after the seven v1.0.0 stages."""
import argparse,sys,os,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('run',type=Path);p.add_argument('destination',type=Path);p.add_argument('--manuscript',type=Path)
a=p.parse_args();src=Path(__file__).resolve().parent/'submission'
run=a.run.resolve();out=a.destination.resolve()
if out.exists() or out.is_relative_to(run) or out.is_relative_to(src.parent):p.error('Choose a new destination outside the repository and analysis run.')
out.mkdir(parents=True)
def runpy(name,*args,doc=False):
 interpreter=os.getenv('HF_DOC_PYTHON',sys.executable) if doc else sys.executable
 subprocess.run([interpreter,'-B',str(src/(name+'.py')),*map(str,args)],check=True)
with tempfile.TemporaryDirectory() as directory:
 data=Path(directory)/'aggregates.json'
 runpy('figures',run,out)
 runpy('data',run,out,data)
 runpy('portable',data,out/'03_Supplementary_Materials'/'V2.5_Supplementary_Data.xlsx')
 runpy('documents',run,out,*([a.manuscript] if a.manuscript else []),doc=True)
 runpy('validate',run,out,data,doc=True)
