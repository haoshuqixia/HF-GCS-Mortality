"""Build submission documents. Supply the private, field-enabled review manuscript separately."""
from common25 import *
from docx import Document
from docx.shared import Pt,Mm,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from lxml import etree as ET
from zipfile import ZipFile,ZIP_DEFLATED
from io import BytesIO
from copy import deepcopy
def w(tag,**args):
 e=OxmlElement('w:'+tag)
 for k,v in args.items():e.set(qn('w:'+k),str(v))
 return e
def dump(x):return ET.tostring(x,encoding='UTF-8',xml_declaration=True,standalone=True)
def save(d,path,title,anon=True):
 raw=BytesIO();d.save(raw)
 with ZipFile(raw) as z,ZipFile(path,'w',ZIP_DEFLATED) as dst:
  empty_bib='customXml/item1.xml' in z.namelist() and len(ET.fromstring(z.read('customXml/item1.xml')))==0 and b'bibliography' in z.read('customXml/item1.xml')
  for n in z.namelist():
   if empty_bib and n in ('customXml/item1.xml','customXml/itemProps1.xml','customXml/_rels/item1.xml.rels'):continue
   if n.startswith('docProps/thumbnail'):continue
   b=z.read(n)
   if n in ('docProps/core.xml','docProps/app.xml'):
    t=ET.fromstring(b)
    for a in list(t):t.remove(a)
    if 'core' in n:
     ET.SubElement(t,'{http://purl.org/dc/elements/1.1/}title').text=title
     if not anon:ET.SubElement(t,'{http://purl.org/dc/elements/1.1/}creator').text='Ming Jiang, Shijie Xu, Ya Zhou, Minghao Liu'
    b=dump(t)
   if n in ('_rels/.rels','[Content_Types].xml','word/_rels/document.xml.rels'):
    t=ET.fromstring(b)
    for a in list(t):
     if empty_bib and (a.get('Target','').endswith('customXml/item1.xml') or a.get('PartName')=='/customXml/itemProps1.xml'):t.remove(a);continue
     if 'thumbnail' in (a.get('Target','')+a.get('PartName','')) or (a.get('Type','').endswith('hyperlink') and ('"'+a.get('Id')+'"').encode() not in z.read('word/document.xml')):t.remove(a)
    b=dump(t)
   dst.writestr(n,b)
def layout(sec):
 sec.page_width=Mm(210);sec.page_height=Mm(297);sec.left_margin=sec.right_margin=Mm(16);sec.top_margin=Mm(17);sec.bottom_margin=Mm(17)
def new():
 d=Document();layout(d.sections[0]);s=d.styles['Normal'];s.font.name=font;s.font.size=Pt(11.5)
 return d
def text(s,size=11.5,b=False,pre=0,after=6,line=1.12,center=False,p=None):
 if p is None:p=d.add_paragraph()
 p.alignment=Align.CENTER if center else Align.LEFT
 pf=p.paragraph_format;pf.space_before=Pt(pre);pf.space_after=Pt(after);pf.line_spacing=line
 r=p.add_run(str(s));r.bold=b;r.font.name=font;r.font.size=Pt(size);r.font.color.rgb=RGBColor(0,0,0)
 return p
def start():
 if len(d.paragraphs):d.add_page_break()
def photo(i):
 p=text('',after=6,line=1,center=True);p.add_run().add_picture(str(F/'PNG'/f'Figure_S{i}.png'),width=Mm(178))
def tab(t,widths=None,size=10.5,pad=3):
 n=len(t[0]);assert all(len(row)==n for row in t)
 if not widths:widths=[max(6,min(32,max(len(line) for row in t for line in row[k].split('\n')))) for k in range(n)]
 assert len(widths)==n
 widths=[Mm(177*a/sum(widths)) for a in widths]
 a=d.add_table(rows=0,cols=n);a.alignment=WD_TABLE_ALIGNMENT.CENTER;a.autofit=False
 for col,width in zip(a.columns,widths):col.width=width
 borders=w('tblBorders')
 for side in ['top','bottom']:borders.append(w(side,val='single',sz=10,color='000000'))
 a._tbl.tblPr.append(borders)
 m=w('tblCellMar')
 for side in ['left','right']:m.append(w(side,w=52,type='dxa'))
 a._tbl.tblPr.append(m)
 for ix,row in enumerate(t):
  tr=a.add_row();pr=tr._tr.get_or_add_trPr();pr.append(w('cantSplit'))
  if not ix:pr.append(w('tblHeader'))
  for j,(c,s) in enumerate(zip(tr.cells,row)):
   c.width=widths[j];c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
   text(s,size,not ix,pad,pad,1,j>0,c.paragraphs[0])
   if not ix:
    z=w('tcBorders');z.append(w('bottom',val='single',sz=6,color='000000'));c._tc.get_or_add_tcPr().append(z)
def title(i,sub='',cont=False):
 start();text(f'Table S{i}. '+titles[i-1]+(' (continued)' if cont else ''),14,True,after=8)
 if sub:head(sub)
def head(s):text(s,11.5,True,pre=7,after=5)
def note(s):text(s,10,False,6,5,1.08)
def appendix(i,sub):title(i,sub,True)
def t(k):return table('S'+k)
def fmt(x):return f'{x:,.0f}'
def odds(r):return '{OR:.2f} ({lo:.2f}–{hi:.2f})'.format(**r) if r['OR']!=None else '—'
def rd(r):return ('{:.2f} ({:.2f} to {:.2f})'.format(*[r[k]*100 for k in ['rd','rd_lo','rd_hi']])).replace('-','−') if r['rd']!=None else '—'
def make_methods():
 text('Supplementary Methods',16,True,after=9)
 for s in (Path(__file__).parent/'methods.txt').read_text().splitlines():
  if s.startswith('S') and s[1].isdigit():text(s,13,True,7,6).paragraph_format.keep_with_next=True
  elif '10¹⁰' in s:
   before,after=s.split('10¹⁰')
   p=text(before+'10',12,line=1.23,after=7)
   for v,high in [('10',True),(after,False)]:
    r=p.add_run(v);r.font.name=font;r.font.size=Pt(12);r.font.superscript=high
  elif s:text(s,12,line=1.23,after=7)
legends=[
('Reclassification after exclusion of untestable GCS assessments','Bars show the proportions of MIMIC-IV patients who retained their pattern, changed patterns or lost eligibility. Denominators are the original pattern totals. GCS, Glasgow Coma Scale.'),
('GCS component deficits at the last assessment','MIMIC-IV patients initially scoring 15 with valid component triples (A) and the subset without recorded support (B). Each deficit is compared with its absence. The final row excludes isolated verbal deficits. An asterisk indicates age and sex adjustment only.'),
('Recovery after comparable nadir GCS scores','Among patients initially scoring 15 who subsequently declined, odds ratios compare a final score below 15 with recovery to 15. Upper rows use reduced models by observation opportunity. Lower rows show nadir strata without time restrictions. Asterisks indicate adjustment for age and sex only.'),
('Diagnostics of inverse probability weighting','Panels A and C compare predicted eligibility by observed selection status. Panels B and D show the ten largest absolute imbalances across unweighted and weighted samples, with a reference at 0.10. Joint weights were winsorized at the 1st and 99th percentiles. ESS, effective sample size.'),
('Subgroup analyses of GCS decline and mortality','Odds ratios compare group C with group A within each stratum. Each interaction P value tests heterogeneity across the two levels of one characteristic within the corresponding cohort. CI, confidence interval.'),
('Calibration of exploratory prognostic models','Points show observed mortality by predicted risk decile using out-of-fold MIMIC-IV predictions and transported eICU-CRD predictions. The diagonal denotes perfect calibration. P0 uses clinical and measurement variables, P5 adds linear scores and patterns, and P6 uses nonlinear scores without patterns.')]
titles=['Extended baseline characteristics and missing data','GCS measurement coverage and assessment timing','Agreement and reclassification across GCS definitions','Timing discrepancies and alternative temporal restrictions','GCS components, organ support, and recovery opportunities','Alternative severity adjustment and clinical eligibility criteria','Hospital-level coverage and selection weighting analyses','Sensitivity analyses and multiple imputation','Subgroup associations and interaction tests','Exploratory prognostic performance and incremental discrimination']
effect='OR, odds ratio. CI, confidence interval. RD, standardized risk difference in percentage points (pp). A dash indicates an unavailable estimate.'
def supplement():
 for i,(s,desc) in enumerate(legends,1):
  start();photo(i);text(f'Figure S{i}. '+s,13,True,5,5);text(desc,11)
  if i in (2,3):note('GCS, Glasgow Coma Scale. OR, odds ratio. CI, confidence interval. N denotes the analysis population for each row.')
 for j,db in enumerate('me'):
  title(1,'Panel '+'AB'[j]+'. '+names[j]+' descriptive cohort',j)
  b=rows('Baseline',db=db);m=t('2'+'ac'[j])[1:]+t('2'+'bd'[j])[1:]
  matrix=[['Characteristic','Overall','Valid N','Missing','Missing, %']]
  main='age male ed postop af htn dm ckd cad stroke hr map rr spo creat bun na hgb venttimebin sedbin pressorbin hours'.split()
  for a,r in zip(b,m):
   if a['variable'] not in main or a['Missing']>0:
    matrix.append([r[0],a['Overall'],r[1],r[2],format(a['Percent_missing'],'.2f')])
  tab(matrix,[35,26,12,12,15],10.5,3.1)
  note('Values are medians (interquartile ranges) or counts (% of available observations). Rows include characteristics beyond Table 1 and variables with missing observations. Full group-specific values and denominators appear in 02_Extended_Baseline and 03_Missing_Data.')
  note('GCS, Glasgow Coma Scale. ICU, intensive care unit. BMI, body mass index. BUN, blood urea nitrogen. COPD, chronic obstructive pulmonary disease. RDW, red cell distribution width. SBP, systolic blood pressure.')
 for j,db in enumerate(names):
  title(2,'Panel '+'AB'[j]+'. '+db,j);tt=[x[1:] for x in t('16')[1:] if x[0]==db]
  tab([['Sample','Group','N','Admission to\nfirst score, h','Last score to\nlandmark, h','First to last\nscore, h']]+[r[:6] for r in tt],[17,10,10,21,21,21],10,4)
  head('Patients assessed near the landmark')
  tab([['Sample','Group','N','Final 2 h','Final 4 h','Final 6 h']]+[r[:3]+r[6:] for r in tt],[20,12,11,19,19,19],10.5,4)
  note('Times are medians (interquartile ranges) from valid timestamps. Counts (%) use the row denominator. Windows extend from hours 22, 20 or 18 to just before hour 24. Patients contribute once per window. Coverage by 2-h interval is available in 04_GCS_Coverage.')
 title(3,'Panel A. Agreement between raw and hourly GCS patterns')
 x=t('3a')
 for a in x[1:]:a[1]={'All':'Descriptive','CC':'Complete cases','Actual span':'Span ≥12 h','Windows':'Early and late','4 hours':'≥4 intervals','5 hours':'≥5 intervals'}[a[1]]
 tab(x,[15,20,12,15,11,12,15],10.5,4)
 note('Agreement is a proportion. Kappa is unweighted. Fractional indicates a half-point median in any observed hour. Early and late assessments occurred before hour 6 and at or after hour 18.')
 head('Panel B. Eligibility after excluding untestable assessments in MIMIC-IV')
 x=t('2e');tab([['Eligibility','Patients','Deaths by day 28','Risk','Hospital deaths','Hospital risk']]+[a[:6] for a in x[1:]],[18,14,19,12,20,17],10.5,4)
 note('Both denotes eligibility under both definitions. Lost and gained refer to the effect of excluding untestable assessments. Hospital deaths include those after day 28. Risks are proportions.')
 appendix(3,'Panel C. Reclassification of MIMIC-IV landmark candidates')
 tab(t('4a'),[16,19,17,16,16,16],10.5,4)
 note('Rows represent original classifications and columns represent classifications after excluding untestable assessments. Entries are patients (deaths by day 28). See Figure S1 and 06_Reclassification.')
 head('Panel D. Association of decline with mortality under each definition')
 x=t('4d');tab([['Definition and population','Deaths/N','OR (95% CI)','RD, pp (95% CI)']]+[[s,a[2],a[4],a[5]] for s,a in zip(['Original, all complete cases','Original, common sample','Revised, common sample','Revised, all complete cases'],x[1:])],[33,18,22,27],10.5,5)
 head('Paired differences in the common sample')
 tab(t('4e'),[36,43,21],11,5)
 note('Each model compares C with A. Paired differences subtract the original estimate from the revised estimate in the same patients. Bootstrap resampling was by patient. '+effect)
 title(4,'Panel A. Recorded ICU exit more than 1 h after the hospital outcome')
 tab(t('5a'),[14,12,10,10,11,19,24],9.5,4)
 note('Mortality is a proportion. The restriction excludes patients with late ICU exit or missing hospital length of stay. In MIMIC-IV the excluded set accounts for a substantial share of deaths. The change in RD therefore describes a different population.')
 head('Panel B. Timing discrepancies among excluded patients')
 x=t('5b')
 tab([['Cohort','Timing flag','Patients','Deaths']]+[a[:4] for a in x[1:]],[19,51,15,15],10.5,3)
 note('Flags overlap. Only delayed exit after death or live discharge and missing length of stay (LOS) defined exclusion. ICU, intensive care unit. '+effect)
 appendix(4,'Panel C. Sensitivity to the permitted delay in recorded ICU exit')
 x=t('5c');tb=[['Cohort','Delay','Retained N','Deaths','Excluded N','Excluded deaths','OR (95% CI)','RD, pp (95% CI)']]
 for a in x[1:]:
  db='me'[names.index(a[0])];q=one('Timing_summary',db=db,set='All');rr=one('Time_models',db=db,analysis=a[1]);ev,n=rr['deaths'],rr['total']
  tb.append([a[0],a[1].split()[-1]+' h',fmt(n),fmt(ev),fmt(q['n']-n),fmt(q['events']-ev),a[4],a[5]])
 tab(tb,[13,8,10,9,10,11,18,21],9.5,6)
 note('Each restriction excludes missing hospital length of stay and ICU exit recorded after death or live discharge by more than the stated delay. Exclusions refer to the full complete-case sample. Effects compare C with A among retained patients. '+effect)
 for j,db in enumerate(names):
  title(5,'Panel '+'AB'[j]+'. Final component deficits in '+db,j)
  x=t('6'+'ab'[j])
  for k in (1,8):
   head('All valid component assessments' if k==1 else 'No recorded support')
   tab([['Deficit','Deaths/N','Adjustment','OR (95% CI)','RD, pp (95% CI)']]+[[a[1].split(' ',1)[1].replace('Exclude verbal only','Excluding verbal only')]+a[2:] for a in x[k:k+7]],[23,13,17,21,26],10,4)
  note('Patients initially scored 15 on the unaggregated scale. Each deficit is compared with its absence. The final row excludes isolated verbal deficits. No support excludes documented airway support, sedation and related interventions. Counts only indicates sparse data. '+effect)
 appendix(5,'Panel C. Support recorded by the index assessment')
 tab(t('6c'),[15,17,10,13,12,13,20],10,1.9)
 note('The index assessment was the first score below 15 or the last valid assessment when none was below 15. Counts include support documented at or before that assessment. Categories can overlap. Eligible and Complete denote the descriptive and complete-case cohorts.')
 head('Panel D. Recovery opportunities after the first nadir')
 x=t('7a')
 for a in x[1:]:
  _,m,k=a[1].split();a[1]=m.capitalize()+', '+{'All':'all','Later':'later score','2h':'≥2 h','4h':'≥4 h'}[k]
 tab(x,[13,20,12,14,18,23],9.5,1.9)
 note('The comparison is a final score below 15 versus recovery to 15 after an interim decline. The reduced model accounts for age, sex, minimum score, squared deficit, assessment frequency, span, nadir timing and opportunity. The clinical model uses clinical covariates, minimum score and squared deficit unless the Fit column specifies age and sex alone. See Figure S3 and 09_Recovery_Analyses. '+effect)
 title(6,'Panel A. Non-neurological organ dysfunction in MIMIC-IV')
 tab(t('8b'),[13,20,12,14,18,23],9.5,3)
 note('S1 includes demographics, admission characteristics, comorbidity and non-neurological Sequential Organ Failure Assessment (SOFA) score. S2 adds selected vital signs and laboratory values. Four domains denotes at least four measured domains. No equivalent score was fitted in eICU-CRD.')
 head('Panel B. Restrictions on admission or diagnosis')
 x=t('9b');x[2][1]='Broader primary HF';x[8][1]='HF in first 24 h'
 for j in (1,0):
  r=one('HF',db='me'[j],analysis='No brain or arrest',grp=2)
  assert r['mode']=='Requested'
  z=one('Fig6',db='me'[j],analysis=r['analysis'])
  assert all(z[k]==r[k] for k in ['deaths','total','OR','lo','hi','rd','rd_lo','rd_hi'])
  x.insert(7+6*j,[names[j],'No brain injury or arrest code',fmt(r['deaths'])+'/'+fmt(r['total']),'As specified',odds(r),rd(r)])
 tab(x,[12,22,12,13,18,23],9.5,2.8)
 note('Principal heart failure (HF) uses a first-listed HF code in MIMIC-IV or an HF admission diagnosis in eICU-CRD. Effects compare C with A. Counts only indicates insufficient data for stable estimation. ICU, intensive care unit. '+effect)
 title(7,'Panel A. Hospital coverage and the C versus A comparison in eICU-CRD')
 tb=[['Min. N','Coverage, %','Sites','Analyzable','Eligible','Deaths/N','OR (95% CI)','RD, pp (95% CI)']]
 for a in t('10a')[1:]:
  r=one('Weighted',analysis=f'Coverage {a[1]} min {a[0]}',grp=2)
  tb.append(a[:4]+[a[5],a[7]+'/'+a[6],odds(r),rd(r)])
 tab(tb,[8,12,8,12,10,12,17,21],9.5,4)
 note('Minimum N refers to landmark candidates per hospital. Coverage is the percentage meeting measurement requirements. Analyzable sites supplied complete cases. Deaths/N refers to complete cases. See 11_Hospital_Coverage. '+effect)
 head('Panel B. Target populations for the main weighting schemes')
 x=t('11a');tab([['Cohort']+x[0][1:]]+[[names[int(a[0]=='Aligned')]]+a[1:] for a in x[1:] if a[0] in ('A','Aligned')],[15,10,12,13,9,15,13,13],10,4)
 note('Stage S1 models measurement eligibility and S2 models covariate completeness. Numerator is the marginal selection rate. Lower and upper limits describe probability overlap. Both eICU-CRD stages use hospitals contributing complete cases.')
 appendix(7,'Panel C. Joint weights, balance and association with mortality')
 x=t('11b')
 for a in x[1:]:
  if a[0] in ('A','Aligned'):
   a[3]=format(one('Diagnostics',model=a[0],stage='Joint',scheme=a[1])['ESS'],',.1f')
 for model,db in zip(['A','Aligned'],names):
  head(db)
  tab([x[0][1:]]+[[{'Raw':'Untrimmed','1%':'1st–99th','2.5%':'2.5th–97.5th'}.get(a[1],a[1])]+a[2:] for a in x[1:] if a[0]==model],[16,10,12,11,11,18,22],9.5,4)
 note('ESS, effective sample size. SMD, standardized mean difference from the target. Percentiles indicate winsorization limits. The main analysis used 1st–99th percentiles. Intervals above treat weights as fixed. '+effect)
 head('Panel D. Hospital bootstrap with model refitting in eICU-CRD')
 x=t('11c');tab([x[0][1:]]+[a[1:] for a in x[1:] if a[0]=='Aligned'],[14,14,12,15,15,30],10.5,4)
 note('OR lower and upper denote percentile limits. The RD point estimates are from Panel C. Both selection stages and the outcome model were refitted. Alternative targets and diagnostics appear in 12_Weighting_Diagnostics and 13_Bootstrap_Results.')
 title(8,'Panel A. Alternative measurement rules and treatment restrictions')
 for j,db in enumerate(names):
  head(db);x=t('12'+'ab'[j]);tab([x[i] for i in (0,1,2,3,4,5,6,9,12,13)],[30,13,20,11,26],10,3)
 note('Each comparison contrasts C with A. Deaths/N covers the model sample. Timing, severity, clinical restrictions and weighting appear in Tables S4, S6 and S7. The index assessment is defined in Table S5. '+effect)
 appendix(8,'Panel B. Multiple imputation of missing covariates')
 tab(t('14a'),[14,12,14,21,26,13],10,3)
 note('Deaths/N refers to the indicated comparison group. Estimates combine 50 completed datasets using Rubin’s rules.')
 head('Panel C. Prespecified contrasts among patients initially scoring 15')
 tab(t('12d'),[14,14,21,27,12,12],10,4)
 note('G1, all hourly medians 15. G2, interim decline with final score 15. G3, final score >13 and <15. G4, final score ≤13. Holm adjustment covers five tests per cohort. Confidence intervals are pointwise. See 14_Model_Coefficients for model parameters. '+effect)
 title(9,'GCS decline versus a score of 15 at both assessments')
 x=t('13a')
 for j,db in enumerate(names):
  head(db)
  rr=rows('Subgroups',db='me'[j]);tab([['Subgroup','Deaths/N','Group C deaths/N','OR (95% CI)','Interaction P']]+[[a[1],a[2],str(r['deathC'])+'/'+fmt(r['nC']),a[3],a[4]] for a,r in zip(x[1+6*j:7+6*j],rr)],[24,16,19,23,18],10.5,5)
 note('Only groups A and C contributed. Deaths/N includes both groups. The interaction P value on the first row of each pair applies to the entire characteristic. See Figure S5. GCS, Glasgow Coma Scale. OR, odds ratio. CI, confidence interval.')
 title(10,'Panel A. Model performance')
 for j,db in enumerate(names):
  head(db);x=t('15'+'ac'[j]);tab(x[:9],[12,13,12,12,17,17,17],10,2.3)
 head('Panel B. Incremental performance associated with the addition of GCS patterns')
 tb=[['Cohort','Contrast','ΔAUROC (95% CI)','ΔBrier score (95% CI)']]
 for j,db in enumerate(names):
  for base,added in [('P2','P4'),('P3','P5'),('P6','P7')]:
   a=one('Prediction_delta',db='me'[j],base=base,new=added)
   def change(keys):
    v,lo,hi=[format(a[k],'.6f').replace('-','−') for k in keys]
    return f'{v} ({lo} to {hi})'
   tb.append([db,added+' vs '+base,change(['delta_auc','lo','hi']),change(['delta_Brier','Brier_lo','Brier_hi'])])
 tab(tb,[14,13,36.5,36.5],9.5,3)
 note('AUROC, area under the receiver operating characteristic curve (AUC). Differences are new minus base with paired bootstrap 95% confidence intervals (CIs). Lower Brier scores indicate smaller errors. Section S8 defines P0–P7. Calibration uses jointly estimated intercepts and slopes. See Figure S6 and 18_Paired_Comparisons.')
d=new();make_methods();save(d,S/'V2.5_Supplementary_Methods.docx','Supplementary Methods')
d=new();supplement();save(d,S/'V2.5_Supplementary_Material.docx','Supplementary Material')
# The protected staging copy is available even without the authors' manuscript.
d=Document(D/'V2.4_FCVM_Main_Figures_and_Tables.docx')
for idx,before,after in [(22,'Tables S12a and S12b','Tables S4 and S6–S8'),(25,'Tables S1 and S2','Table S1 and Supplementary Data (03_Missing_Data)'),(28,'Tables S1 and S2','Table S1 and Supplementary Data (03_Missing_Data)'),(38,'Table S12','Table S8')]:
 p=d.paragraphs[idx];assert before in p.text
 for run in p.runs:
  if before in run.text:run.text=run.text.replace(before,after);break
 else:p.text=p.text.replace(before,after)
assert len(d.tables)==6
save(d,M/'V2.5_Main_Figures_and_Tables.docx','Main figures and tables')
if len(sys.argv)<4:sys.exit()
d=Document(sys.argv[3]);ps=d.paragraphs
assert len(ps)==192 and ps[119].text=='References'
def replace(i,a,b):
 for r in ps[i].runs:
  if a in r.text:r.text=r.text.replace(a,b);return
 raise ValueError((i,a))
for i,a,b in [(33,'Table S16','Table S2'),(55,'Table S15','Table S10 and Figure S6'),(65,'Table S16','Table S2'),(74,'Table S12','Table S8'),(78,'Table S5','Table S4'),(79,'Figure S7 and Table S13','Figure S5 and Table S9'),(81,'Figure S3 and Table S6','Figure S2 and Table S5'),(81,'Figure S4 and Table S7','Figure S3 and Table S5'),(82,'Table S15','Table S10'),(179,'Tables S12a and S12b','Tables S4 and S6–S8'),(181,'Tables S1 and S2 provide denominators and missing counts.','Table S1 and Supplementary Data (03_Missing_Data) provide denominators and missing counts.'),(183,'Tables S1 and S2 provide denominators and missing counts.','Table S1 and Supplementary Data (03_Missing_Data) provide denominators and missing counts.'),(191,'Table S12','Table S8')]:replace(i,a,b)
replace(23,'Details of ethical oversight and data access are provided in the Supplementary Methods.','Details of ethical oversight and data access are provided in the Ethics statement and Data availability statement, respectively.')
if os.getenv('HF_CITE_RELEASE')=='1.1.0':
 replace(101,'version 1.0.0','version 1.1.0')
 for a in ps[101]._p.xpath('.//w:hyperlink'):
  rel=qn('r:id');uri=d.part.rels[a.get(rel)].target_ref
  if uri.endswith('/releases/tag/v1.0.0'):
   a.set(rel,d.part.relate_to(uri[:-5]+'1.1.0',RT.HYPERLINK,is_external=True))
   for el in a.iter(qn('w:t')):el.text=el.text.replace('v1.0.0','v1.1.0')
for i,tail in [(37,'Variable codes appear in Supplementary Data (01_Variable_Dictionary).'),(52,'Figure S4 and Table S7 summarize balance and selection diagnostics.'),(61,'Figure S1 and Table S3 show how excluding untestable assessments affected classification in MIMIC-IV.'),(76,'Tables S6–S8 provide the corresponding estimates.')]:
 ps[i].add_run(' '+tail)
ps[118].text='Supplementary Methods describes cohort construction, measurement rules and statistical analyses. Supplementary Figures S1–S6 and Tables S1–S10 present additional results. The index in Supplementary Data links to variable definitions, detailed estimates, diagnostics and model specifications.'
wc=sum(len(p.text.split()) for p in ps[13:97] if p.style.name=='Normal')
replace(6,re.search(r'[0-9,]+(?= words)',ps[6].text).group(),fmt(wc))
from docx.enum.style import WD_STYLE_TYPE
line_style=d.styles['Line Number'] if 'Line Number' in d.styles else d.styles.add_style('Line Number',WD_STYLE_TYPE.CHARACTER)
line_style.font.name=font
line_style.font.size=Pt(9)
d.styles['Normal'].paragraph_format.line_spacing=1.0
for p in ps[:167]:p.paragraph_format.line_spacing=1
print('Main text',wc)
save(d,M/'V2.5_FCVM_Manuscript_Zotero.docx',ps[0].text,False)
for i in range(6):
 p=ps[168+2*i];ph=p.insert_paragraph_before();ph.alignment=Align.CENTER
 ph.add_run().add_picture(str(next((D/'Figures/Main').glob('F'+str(i+1)+'_*.png'))),width=Mm(174))
 if i:ph.paragraph_format.page_break_before=True
 p.paragraph_format.page_break_before=False
ps[167]._p.getparent().remove(ps[167]._p)
ps[168]._p.getprevious().get_or_add_pPr().append(w('pageBreakBefore'))
for sec in d.sections:
 for elem in sec._sectPr.xpath('./w:lnNumType'):elem.getparent().remove(elem)
sec=d.add_section(WD_SECTION.NEW_PAGE);layout(sec);make_methods()
sec=d.add_section(WD_SECTION.NEW_PAGE);layout(sec)
start0=start
def start():
 if not getattr(start,'first',False):start.first=True
 else:start0()
supplement()
save(d,O/'V2.5_FCVM_Complete_Review.docx',ps[0].text,False)
