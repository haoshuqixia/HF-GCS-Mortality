"""Local, read-only source access. Outputs must be outside this checkout."""
import argparse, concurrent.futures, datetime, json, os, pathlib, subprocess, sys, tomllib, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODULES = sorted(p for p in HERE.glob('[0-9][0-9]_*') if p.is_dir())
EXTRACT = ['stream m chart','stream e nurse lab bp','stream m lab','stream e vital',
           'extract2 chart','extract2 nurse','extract2 lab','pre','background m','background e']
def setup():
    os.umask(0o077)
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', type=Path, required=True)
    ap.add_argument('--stage', choices=('all',*STAGES), default='all')
    args = ap.parse_args()
    conf = args.config.resolve()
    cfg = tomllib.loads(conf.read_text())
    def local(key):
        return (conf.parent / Path(cfg[key]).expanduser()).resolve()
    root, m, e = map(local, ['output', 'mimic', 'eicu'])
    if root == HERE or root.is_relative_to(HERE) or root.is_relative_to(m) or m.is_relative_to(root) or e.is_relative_to(root):
        raise SystemExit('Use an isolated run directory outside the data and code trees.')
    if not __debug__:
        raise SystemExit('Assertions must be enabled.')
    import hashlib
    fingerprint = hashlib.sha256((str(m)+'|'+str(e)).encode()).hexdigest()
    if args.stage in ('extract','all'):
        if 'v3.1' not in (m/'CHANGELOG.txt').read_text().splitlines()[0]:
            raise SystemExit('MIMIC-IV v3.1 required.')
        with zipfile.ZipFile(e) as z:
            if e.stem != 'eicu-collaborative-research-database-2.0' or e.stem+'/patient.csv.gz' not in z.namelist():
                raise SystemExit('Use the original eICU v2.0 archive.')
        root.mkdir(parents=True,exist_ok=False)
        (root/'input.sha256').write_text(fingerprint)
        for d in ['status','cohort/04_Derived_Data/V1/code/.work','cohort/04_Derived_Data/V1/tables',
                  'cohort/17_Logs','cohort/14_Tables','cohort/05_QA','cohort/06_Main_Analysis',
                  'cohort/03_Data_Dictionary','cohort/00_README','04_Cohort_Construction/private',
                  '06_Primary_Analysis/All','05_QA','Data/All','Data/Displays','Data/Tables','Data/Figure_sources',
                  'Figures/Main','Figures/Supplement','QA','Private']:
            (root/d).mkdir(parents=True, exist_ok=True)
    if not (root/'status').is_dir():
        raise SystemExit('Run extraction first.')
    if (root/'input.sha256').read_text()!=fingerprint:
        raise SystemExit('Inputs changed. Use a fresh run directory.')
    os.environ.update(HF_RUN=str(root),HF_MIMIC=str(m),HF_EICU=str(e),HF_CODE=str(HERE),
        PYTHONPATH=os.pathsep.join(map(str,MODULES)),PYTHONDONTWRITEBYTECODE='1',
        MPLCONFIGDIR=str(root/'Private/mpl'),OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',
        VECLIB_MAXIMUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONHASHSEED='0',MPLBACKEND='Agg')
    if cfg.get('fonts'):os.environ['HF_FONTS']=str(local('fonts'))
    if cfg.get('r_library'):os.environ['R_LIBS_USER']=str(local('r_library'))
    if cfg.get('document_python'):
        os.environ['HF_DOC_PYTHON']=str(local('document_python'))
    workers=int(cfg.get('workers',4))
    if workers<1:
        raise SystemExit('Set workers to a positive integer.')
    return args.stage,root,workers

def job(label):
    name,*args = label.split()
    ext = '.R' if name.endswith('.R') else '.py'
    path, = [p/(name if ext=='.R' else name+ext) for p in MODULES if (p/(name if ext=='.R' else name+ext)).is_file()]
    cwd = ROOT/'cohort/04_Derived_Data/V1/code' if name in ('stream','background','prepare') else ROOT
    cmd = ['Rscript','--vanilla'] if ext=='.R' else [sys.executable,'-B']
    print(datetime.datetime.now().isoformat(timespec='seconds'), 'Starting',label, flush=True)
    if name=='docs':cmd[0]=os.environ.get('HF_DOC_PYTHON',sys.executable)
    proc = subprocess.run([*cmd,str(path),*args],cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if proc.returncode:
        import re
        # Keep only source locations. Never expose record values or exception messages.
        for f,n in re.findall(r'File "([^"]+)", line (\d+)',proc.stderr.decode(errors='replace')):
            print(Path(f).name,n,flush=True)
        raise RuntimeError('Stage failed: '+label+' (exit '+str(proc.returncode)+')')
    if name=='extract2':
        import re
        if not re.fullmatch(rb'[a-z]+ \d+ \d+\s*',proc.stdout):
            raise RuntimeError('Unexpected extraction summary')
        (ROOT/'cohort/17_Logs'/('extract2_'+args[0]+'.log')).write_bytes(proc.stdout)
    (ROOT/'status'/('_'.join(label.split())+'.done')).write_text(datetime.datetime.now().isoformat())
    print('Completed',label,flush=True)

def batch(tasks,cap):
    with concurrent.futures.ThreadPoolExecutor(min(WORKERS,cap)) as pool:
        list(pool.map(job,tasks))


STAGES = ('extract','cohort','analysis','synthesis','figures','tables','qc')

def stage_run(stage):
    if stage=='extract':
        batch(EXTRACT,6)
    elif stage=='cohort':
        batch(['prepare m','prepare e'],2)
        batch(['basics m','basics e','history'],3)
        batch(['build m','build e'],2)
        job('severity')
    elif stage=='analysis':
        def core():
            for item in ('analysis','weights','confirm','prediction','weight_analysis','checkweights.R','dictionary','dynamic','pair','weight_boot'):
                job(item)
        with concurrent.futures.ThreadPoolExecutor(min(5,WORKERS)) as pool:
            futures=[pool.submit(core)]+[pool.submit(job,j) for j in ['prob Legacy','prob Aligned','mi m','mi e']]
            for task in futures:task.result()
        job('audit')
    elif stage=='synthesis':
        for name in ['assemble','timing','transfer']:job(name)
    elif stage=='figures':
        for name in ['plots','four','maincharts']:job(name)
    elif stage=='tables':
        for name in ['tables','legends','docs']:job(name)
    elif stage=='qc':
        for name in ['audit','timing','quality']:job(name)

def execute(stage):
    if stage not in (*STAGES,'all'):
        raise SystemExit('Unknown stage. Choose all or '+', '.join(STAGES))
    for selected in (STAGES if stage=='all' else [stage]):
        pos=STAGES.index(selected)
        if pos and not (ROOT/'status'/(STAGES[pos-1]+'.ok')).exists():
            raise SystemExit('Required previous stage: '+STAGES[pos-1])
        for later in STAGES[pos:]:
            (ROOT/'status'/(later+'.ok')).unlink(missing_ok=True)
        stage_run(selected)
        (ROOT/'status'/(selected+'.ok')).touch()
        print('Finished',selected,flush=True)

if __name__=='__main__':
    STAGE,ROOT,WORKERS=setup()
    execute(STAGE)
