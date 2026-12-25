"""Render all six supplementary figures from stored estimates. No model fitting."""
from common25 import *
import matplotlib as mpl
mpl.use('Agg')
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import NullLocator,PercentFormatter
from matplotlib import font_manager
from PIL import Image
from io import BytesIO
if os.getenv('HF_FONTS'):
 for p in Path(os.environ['HF_FONTS']).glob('*.ttf'):font_manager.fontManager.addfont(str(p))
font_manager.findfont(font,fallback_to_default=False)
colors=['#245A8D','#087F78'];grey='#D6E0E6';ink='#182E40';muted='#526574';accent='#C75912'
mpl.rcParams.update({'font.family':font,'font.size':10,'text.color':ink,'axes.labelcolor':ink,'axes.edgecolor':muted,'xtick.color':muted,'ytick.color':ink,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.7,'svg.fonttype':'path','pdf.fonttype':42,'legend.frameon':False,'savefig.facecolor':'white'})
for s in ('TIFF','PNG','SVG','PDF'):(F/s).mkdir(exist_ok=True)
for i in range(1,7):
 f=next((D/'Figures/Main').glob(f'F{i}_*.tiff'))
 with Image.open(f) as im:
  assert min(im.info['dpi'])>=599
  to=O/'02_Main_Figures'/f'Figure_{i}.tiff'
  if im.mode=='RGB':shutil.copyfile(f,to)
  else:im.convert('RGB').save(to,dpi=(600,600),compression='tiff_lzw')
def save(f,i):
 n=f'Figure_S{i}'
 for ext in ('pdf','svg','png'):
  f.savefig(F/ext.upper()/(n+'.'+ext),dpi=600,bbox_inches='tight',pad_inches=.09,metadata={'Creator':'Research team'} if ext!='png' else {'Software':None})
 with Image.open(F/'PNG'/(n+'.png')) as raw:
  im=raw.convert('RGB')
  im.save(F/'TIFF'/(n+'.tiff'),compression='tiff_lzw',dpi=(600,600))
 plt.close(f)
q=R['Reclass'];f,a=plt.subplots(figsize=(8.5,3.1));x=np.zeros(4)
for key,c,lab in zip(['same','changed','lost'],[colors[0],'#009E73',accent],['Same group','Changed group','No longer eligible']):
 w=np.array([r[key]/r['n'] for r in q])
 a.barh(range(4),w,left=x,color=c,height=.59,label=lab)
 for i,v in enumerate(w):
  if v>.085:a.text(x[i]+v/2,i,f'{v:.1%}',ha='center',va='center',color='white',weight='bold')
 x+=w
a.set_yticks(range(4),[s+'    (n = {:,})'.format(r['n']) for s,r in zip(['15 → 15','<15 → 15','15 → <15','<15 → <15'],q)])
a.set(xlim=(0,1),ylim=(3.6,-.6),xlabel='Share of original group')
a.xaxis.set_major_formatter(PercentFormatter(1));a.tick_params(axis='y',length=0);a.spines['left'].set_visible(False)
a.text(1.03,-.6,'Excluded, n (%)',weight='bold')
for i,r in enumerate(q):a.text(1.03,i,'{:,} ({:.1%})'.format(r['lost'],r['lost']/r['n']),va='center')
a.legend(loc='lower center',bbox_to_anchor=(.48,1.055),ncol=3)
save(f,1)
def forest(num,labs,data,heads,nt=False,interaction=False):
 f=plt.figure(figsize=(10, .48*len(labs)+1.12))
 for j,rr in enumerate(data):
  left=.193+j*.421;wid=.156 if interaction else .182
  a=f.add_axes([left,.16,wid,.71]);c=colors[j]
  a.set_xscale('log');a.set_xlim(.35,9);a.set_xticks([.5,1,2,4,8],['0.5','1','2','4','8']);a.xaxis.set_minor_locator(NullLocator())
  a.axvline(1,color=muted,ls='--',lw=.85);a.set_ylim(len(labs)-.5,-.5)
  a.set_yticks(range(len(labs)),labs if not j else []);a.tick_params(axis='y',length=0,pad=7)
  a.spines['left'].set_visible(False);a.set_xlabel('Odds ratio')
  a.set_title('('+('AB'[j])+')  '+heads[j],loc='left',weight='bold',color=c,fontsize=10,pad=12)
  def tx(x,y,t,**kw):a.text(x,y,t,transform=a.get_yaxis_transform(),va='center',fontsize=9.4,**kw)
  tx(1.12,-.97,'OR (95% CI)',weight='bold')
  if interaction:tx(2.06,-.97,'P for interaction',ha='center',weight='bold')
  if nt:tx(1.99,-.97,'N',ha='right',weight='bold')
  for i,r in enumerate(rr):
   v,l,h=r['OR'],r['lo'],r['hi']
   if v is not None:
    assert .35<l<=v<=h<9
    a.plot([l,h],[i,i],color=c,lw=1.65);a.plot(v,i,'o',ms=5.2,color=c)
    lab=f'{v:.2f} ({l:.2f}–{h:.2f})'
    if r.get('mode')=='Age/sex only':lab+='*'
   else:lab='Not estimated'
   tx(1.12,i,lab)
   if nt:tx(1.99,i,f"{r['total']:,}",ha='right')
   if interaction and i%2==0:tx(2.06,i+.5,f"{r['interaction']:.3f}",ha='center')
   if (interaction and i in (1,3)) or (num==3 and i==3):a.axhline(i+.5,color=grey,lw=.85)
 save(f,num)
keys=['Eye','Verbal','Motor','Eye or motor','Verbal alone','Multiple','Exclude verbal only']
forest(2,['Eye opening','Verbal','Motor','Eye or motor','Verbal alone','Multiple components','Exclude verbal alone'],[[one('Components',db='m',analysis='B '+k+' '+key) for key in keys] for k in ['All','Unsupported']],['Valid triples','No support recorded'],True)
keys=['reduced '+i for i in ['All','Later','2h','4h']]+['All '+i for i in ['14','13','12','11 or less']]
forest(3,['Any opportunity','Later assessment','At least 2 h','At least 4 h','Nadir 14','Nadir 13','Nadir 12','Nadir ≤11'],[[one('Recovery',db=d,analysis='Recovery '+key) for key in keys] for d in 'me'],names,True)
f=plt.figure(figsize=(9,7.55))
def label(s):
 if s.endswith('_missing'):return label(s[:-8])+' missing'
 return {'ed':'Emergency department','postop':'Elective / postoperative','early_venttime':'Airway support','early_sed':'Sedation','early_pressor':'Vasopressors','early_hr':'Heart rate','early_map':'Mean arterial pressure','early_rr':'Respiratory rate','early_spo':'Oxygen saturation','early_creat':'Creatinine','early_bun':'Blood urea nitrogen','early_wbc':'White cell count','early_hgb':'Hemoglobin','teaching_f':'Nonteaching hospital','teaching_t':'Teaching hospital','unit_CTICU':'Cardiothoracic ICU','unit_Coronary Care Unit (CCU)':'Coronary care unit','unit_Cardiac Vascular Intensive Care Unit (CVICU)':'Cardiovascular ICU'}.get(s,s.replace('region_','Region, ').replace('size_','Beds, ').replace('>= ','≥').replace('_',' '))
for j,k in enumerate(['A','Aligned']):
 c=colors[j];y=.605-.475*j
 a=f.add_axes([.07,y,.30,.305]);b=f.add_axes([.688,y,.297,.305])
 for ss,cc,sty in [('Included',c,'-'),('Excluded',accent,'--')]:
  h=rows('Weight_hist21',model=k,variable='S1',scheme=ss)
  a.stairs([100*r['proportion'] for r in h],np.linspace(0,1,21),color=cc,ls=sty,lw=1.65,label=ss)
 a.set(xlabel='Probability of eligibility',ylabel='Patients (%)',xlim=(0,1),ylim=(0,1.27*a.get_ylim()[1]))
 a.legend(fontsize=9,loc='upper left',ncol=2,columnspacing=1)
 a.set_title('('+('AC'[j])+')  '+names[j]+'   •   First stage',color=c,fontsize=11,loc='left',weight='bold',pad=11)
 sel=rows('Weight_balance',model=k,stage='Joint')
 def score(t):return {r['feature']:abs(r['SMD']) for r in sel if r['scheme']==t and r['SMD']!=None}
 u,v=score('Unweighted'),score('1%')
 features=sorted(u.keys()&v.keys(),key=lambda t:(-max(u[t],v[t]),t))[:10];assert len(features)==10
 for i,t in enumerate(features):b.plot([u[t],v[t]],[i,i],lw=1.1,color='#afbfc9')
 for m,dic,desc,cc in [('o',u,'Unweighted',accent),('s',v,'Weighted',c)]:b.scatter([dic[t] for t in features],range(len(features)),marker=m,label=desc,s=26,color=cc,zorder=3)
 b.axvline(.1,ymax=.875,lw=.9,color=muted,ls='--');b.set(xlim=(0,max(.32,max(u.values())*1.08,max(v.values())*1.08)),ylim=(9.6,-1.9),xlabel='Absolute standardized mean difference')
 b.set_yticks(range(10),[label(t) for t in features],fontsize=9);b.tick_params(axis='y',length=0)
 b.legend(fontsize=8.7,ncol=2,loc='upper left',columnspacing=.7,handletextpad=.2)
 z=one('Diagnostics_show',model=k,scheme='1%')
 b.set_title('('+('BD'[j])+')  Balance    ESS = '+format(z['ESS'],',.1f'),loc='left',color=c,fontsize=11,weight='bold',pad=11)
save(f,4)
forest(5,['Age <65 years','Age ≥65 years','Female','Male','No atrial fibrillation','Atrial fibrillation'],[rows('Subgroups',db=d) for d in 'me'],names,interaction=True)
f,axs=plt.subplots(1,2,figsize=(8.3,3.95),layout='constrained')
for j,a in enumerate(axs):
 a.plot([0,.5],[0,.5],ls='--',color=muted,lw=1)
 for k,c,m in zip(['P0','P5','P6'],[muted,accent,colors[1]],['s','^','o']):
  t=rows('Calibration',db='me'[j],model=k);assert len(t)==10
  a.plot([r['predicted'] for r in t],[r['observed'] for r in t],color=c,label=k,marker=m,ms=4,lw=1.45)
 a.set(xlim=(0,.51),ylim=(0,.51),xlabel='Mean predicted risk',ylabel='Observed mortality')
 a.set_title('('+('AB'[j])+')  '+names[j],color=colors[j],weight='bold',loc='left');a.legend(loc='upper left')
save(f,6)
