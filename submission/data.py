"""Create an explicit set of public aggregate tables. Never read patient or site rows."""
from common25 import *
import statistics as stats
meta="""Variable_Dictionary|Variable definitions and source fields|Supplementary Methods S3
Extended_Baseline|Descriptive characteristics and clinical outcomes|Table S1
Missing_Data|Availability by cohort and GCS pattern|Table S1
GCS_Coverage|Repeated assessments in 2-hour windows|Table S2
GCS_Distribution|Observed patient profiles and score categories by 2-hour window|Table S2
Reclassification|Agreement, validity and reclassification|Table S3, Figure S1
Timing_Diagnostics|Discharge and mortality timestamps|Table S4
GCS_Components|Deficits in individual responses and treatment records|Table S5, Figure S2
Recovery_Analyses|Recovery after a first-day decline|Table S5, Figure S3
Severity_Adjustment|Non-neurological organ dysfunction and clinical restrictions|Table S6
Hospital_Coverage|Hospital eligibility and pooled effects by threshold|Table S7
Weighting_Diagnostics|Selection models, weight distributions and balance|Table S7, Figure S4
Bootstrap_Results|Refitted models and paired reclassification contrasts|Tables S3 and S7
Model_Coefficients|Regression coefficients, standard errors and tests|Table S8
Sensitivity_Results|Adjusted risks, contrasts and subgroup analyses|Tables S8 and S9
Imputation_Diagnostics|Predictive mean matching across 50 chains|Supplementary Methods S6, Table S8
Prediction_Performance|Performance estimates and calibration by decile|Table S10, Figure S6
Paired_Comparisons|Paired differences in discrimination and prediction error|Table S10
Assessment_Timing|Time from admission, time to landmark and observed span|Table S2
Software_and_Models|Model specifications, coding conventions and software|Supplementary Methods S1–S8"""
tabs=[dict(name='00_Index',title='Supplementary Data',blocks=[])]
for j,s in enumerate(meta.splitlines(),1):
 n,title,new=s.split('|');tabs.append(dict(name=f'{j:02d}_'+n,title=title,new=new,blocks=[]))
def clean(v):
 if not isinstance(v,str):return v
 if v=='No brain or arrest':return 'No brain injury or arrest code'
 if v=='old':return 'Age ≥65 years'
 return v.replace('Legacy','Stage-specific').replace('V2 tolerance','Exit tolerance, h').replace('Unsupported','No support').replace('Version A','Original scoring').replace('V1 tolerance','Original scoring, exit tolerance, h')
def block(i,key,desc,seq=None,cols=None):
 if seq is None:seq=R[key]
 if cols is None:cols=list(seq[0])
 if isinstance(cols,str):cols=cols.split()
 head=[{'deathC':'Deaths in C','nC':'N in C','lower':'Lower limit','coverage':'Coverage','pct':'Missing (%)','normal':'GCS 15','mild':'GCS >13 to <15','moderate':'GCS >8 to 13','severe':'GCS ≤8','threshold':'Threshold (%)','nt_prop':'Untestable share','db':'Database','rd':'RD (pp)','rd_lo':'RD lower (pp)','rd_hi':'RD upper (pp)','RD_lo':'RD lower (pp)','RD_hi':'RD upper (pp)','grp':'Group','ref':'Reference','risk0':'Reference risk','d0':'Reference deaths','n0':'Reference N','p':'P value','lo':'Lower 95% CI','hi':'Upper 95% CI','pct':'Missing (%)','holm':'Holm P','OR':'Odds ratio','delta_auc':'ΔAUROC','delta_Brier':'ΔBrier','missing':'Missing','pct2':'Final 2 h (%)','pct4':'Final 4 h (%)','pct6':'Final 6 h (%)','n2':'Final 2 h (n)','n4':'Final 4 h (n)','n6':'Final 6 h (n)'}.get(c,c.replace('_',' ')) for c in cols]
 vals=[]
 for row in seq:
  data=[]
  for c in cols:
   v=clean(row[c])
   if c=='db':v={'m':names[0],'e':names[1]}[v]
   if v is not None and (c.lower() in ('rd','rd_lo','rd_hi') or (key=='Paired_bootstrap' and row['metric']=='Risk difference' and c in ('delta','lo','hi'))):v*=100
   data.append(v)
  vals.append(data)
 tabs[i]['blocks'].append(dict(key=key,desc=desc,head=head,data=vals,fields=cols))
defs=json.loads((Path(__file__).parent/'definitions.json').read_text())
def field(v):return re.sub(r' See diagnosis screen in background.py| as in background.py| in pre.py','',v)
block(1,'Dictionary','Variable names correspond to the analysis code. M2 denotes the primary model. M3 adds treatment and observation variables.',[dict(r,Label=defs[r['Key']][0],Definition=defs[r['Key']][1],MIMIC=field(r['MIMIC']),eICU=field(r['eICU'])) for r in R['Dictionary']])
base=R['Baseline']+[r for k in ['Table1M','Table1E'] for r in R[k] if r['variable'] in ('span','Nraw')]
block(2,'Baseline','Median (IQR) or count (%). Summaries retain the available source precision. See the next sheet for denominators.',base,'db variable Characteristic Overall A B C D')
block(2,'Outcomes','Deaths, live discharges and ongoing stays by day 28. Late deaths occurred after day 28.')
block(2,'Flow','Sequential eligibility criteria. Removed denotes the loss at each step.')
block(3,'Baseline','Available counts by group in the descriptive cohort.',base,'db variable Characteristic Missing Percent_missing Available_A Available_B Available_C Available_D')
block(3,'Missing_by_group','Missing counts and percentages in each descriptive pattern.')
block(4,'Exposure96','Starting hour is inclusive. Each patient contributes at most one score per window. Coverage is a proportion.',cols='db grp start width total n missing coverage mean sd p25 median p75 lo hi')
block(5,'Exposure96','Among assessed patients. Normal 15, mild >13 to <15, moderate >8 to 13, severe ≤8. Category shares are proportions.',cols='db grp start n normal mild moderate severe lt15 le13 le8')
for key,desc in [('Agreement','Agreement with raw integer scoring. CC denotes complete cases.'),('Validity_selection','MIMIC-IV eligibility under the original and revised rules. NT denotes untestable responses.'),('ABCD_matrix','Original and revised patterns. −1 denotes ineligible. CC denotes complete cases.'),('ABCD_agreement','Paired agreement between the two scoring rules.'),('ABCD_models','A and B use original scores in the original and shared samples. C and D use revised scores in the shared and revised samples.'),('Reclass','Figure S1. Distribution within each original pattern.')]:block(6,key,desc)
block(7,'Timing_summary','ICU exit restriction of 1 h. Excluded patients contribute counts only.')
block(7,'Timing_flags','Overlapping discrepancies. Alone indicates the absence of any other listed flag.')
block(7,'Time_models','C versus A after excluding missing hospital duration and delays beyond each tolerance.',[r for r in R['Time_models'] if r['analysis'].startswith('V2')])
block(8,'Components','B denotes MIMIC-IV valid triples. Linked denotes matched eICU-CRD components. Each binary comparison uses absence as reference.',[r for r in R['Components'] if not r['analysis'].startswith('A ')])
block(8,'Support','Recorded treatment by the first low or final assessment. See Table S5.',cols='db cohort grp n vent_by_stop sed_by_stop any_by_stop no_support')
block(9,'Opportunity','Opportunity in hours from the first nadir to the final valid assessment. Counts refer to patients with a decline.')
block(9,'Recovery','Final score below 15 versus recovery. Time restrictions and nadir strata are listed separately. Descriptive denotes counts only.')
block(10,'SOFA_summary','MIMIC-IV organ scores and measured inputs. Quartiles are conditional on availability.',cols='component count missing mean std 25% 50% 75%')
block(10,'SOFA_counts','Number by domain score. A score of −1 denotes missingness.')
block(10,'SOFA','Non-neurological SOFA adjustment and domain restrictions.')
block(10,'HF','Alternative definitions of HF, comorbidity and admission type. The reference is coded in each row.')
block(11,'Coverage','Minimum candidates per hospital and percentage coverage threshold. All results pool hospitals.',cols='minimum threshold sites analyzable candidate qualifying CC events effective_sites mode unstable')
block(11,'Weighted','Pooled effects by hospital coverage threshold. No individual hospital estimates are reported.',[r for r in R['Weighted'] if r['analysis'].startswith('Coverage')])
for k,desc in [('Selection_targets','S1 models GCS coverage and S2 models covariate completeness. Model codes are defined in 20_Software_and_Models.'),('Diagnostics','Weight quantiles, effective sample size and maximum absolute imbalance.'),('Weight_effects','Weighted associations. Confidence intervals condition on the estimated weights.'),('Weight_balance','Covariate balance relative to target. SMD denotes standardized mean difference.'),('Weight_hist21','Binned probabilities and weights. Lower limits are on the log₂ scale for weights and the probability scale for S1 and S2.')]:block(12,k,desc)
block(13,'Paired_bootstrap','Paired change in log odds ratio and RD (pp) after excluding untestable scores.')
block(13,'Hospital bootstrap','eICU-CRD refitted hospital bootstrap. Only interval endpoints and convergence counts are shown.',R['Legacy_bootstrap']+R['Aligned_bootstrap'])
block(14,'Associations_coefficients','Fitted coefficients on the log odds scale. Continuous and binary adjustment variables were centered and scaled. See 01_Variable_Dictionary.')
for k,desc in [('Primary','First-day patterns, all primary specifications.'),('Risk','Standardized risks for A–D and comparisons with A.'),('Risk15','Standardized risks for G1–G4 and comparisons with G1.'),('Four','Four initial-15 strata across adjustment models. Group codes 0 through 3 indicate G1 through G4.'),('MI50','Pooled estimates across 50 imputations.'),('Subgroups','A value of 1 indicates age ≥65 years, male sex or atrial fibrillation (af), respectively. Interaction tests are exploratory.')]:block(15,k,desc)
block(15,'Associations','Measurement, support and admission restrictions. Estimates retain the adjustment status in the mode column.',[r for r in R['Associations'] if r['analysis'] in ['Strict windows','Actual span','Four hours','Five hours','Raw integer','Raw 12h','No prior support','No support','No ventilation or sedation','No postoperative','No cardiac surgery ICU','No brain or arrest','Non-elective','No timing discrepancy','Death and discharge aligned','Six hour vitals','Spline covariates','Only 15 reference','Matched triples']])
block(15,'InitialFull','Five prespecified contrasts within each cohort. Group 0 denotes G1. Holm P values use all five comparisons.')
block(15,'Gray','Unadjusted comparison of the four cumulative incidence curves.',cols='db chi2 df p')
block(15,'CIF','Counts immediately before each tick in Figure 4. Death and discharge denote cumulative incidences.',[r for r in R['CIF'] if r['day'] in [1,4,7,10,14,18,21,24,28]])
mi=[];dist=[]
for db in 'me':
 a=R[db+'_MI_distribution'];t=R[db+'_MI_trace']
 for var in sorted(set(r['covariate'] for r in a)):
  z=[r for r in a if r['covariate']==var];n=z[0]['missing']
  if n<10:continue
  dist.append(dict(db=db,variable=var,missing=n,observed_mean=z[0]['observed_mean'],observed_sd=z[0]['observed_sd'],mean_imputed_mean=stats.mean(r['imputed_mean'] for r in z),mean_imputed_sd=stats.mean(r['imputed_sd'] for r in z)))
  v=[r for r in t if r['variable']==var];allv=[r['avg'] for r in v];mu=stats.mean(allv);sd=stats.stdev(allv)
  for cycle in sorted(set(r['step'] for r in v)):
   vals=[r['avg'] for r in v if r['step']==cycle];mean=stats.mean(vals)
   mi.append(dict(db=db,variable=var,cycle=cycle,chains=len(vals),mean=mean,centered_mean_SD=(mean-mu)/sd if sd else None))
block(16,'PMM cycles' ,'Means over chains, centered by the overall mean and scaled by the SD of chain-cycle means. Variables with fewer than ten missing observations are omitted.',mi)
block(16,'Distributions','Observed summaries and averages of the completed-chain summaries. No donor values or individual imputation records are included.',dist)
block(17,'Prediction','AUROC, Brier score and jointly estimated calibration intercept and slope. Offset intercept fixes the slope at one.')
block(17,'Calibration','Mean predicted probability and observed risk by decile.')
block(18,'Prediction_delta','New minus base. The first confidence limits apply to ΔAUROC. Negative Brier differences favor the new model.')
def parse(v):
 try:return int(v)
 except ValueError:
  try:return float(v)
  except ValueError:return v
block(19,'S16_timestamps','First, gap and span are hours. Gap measures time to the 24-h landmark. Window percentages use row N.',[{k:parse(v) for k,v in r.items()} for r in csv.DictReader((source/'S16_timestamps.csv').open())])
legend={'Patterns':'0 = A, 1 = B, 2 = C, 3 = D. Initial15 and Risk15 use 0 = G1 through 3 = G4. Binary contrasts use 1 versus 0.','Estimates':'OR denotes odds ratio. CI limits are pointwise 95% bounds. Risks and rates are proportions. RD is in percentage points. P values are two-sided.','Availability':'Blank estimates are unavailable or not applicable. Descriptive rows have no fitted effect. Age/sex only denotes reduced adjustment. Requested denotes the stated specification.','Weighting':'A targets all MIMIC-IV landmark candidates, B those meeting the original scoring rule. Aligned uses eICU-CRD hospitals with complete cases, stage-specific uses separate hospital sets.','Schemes':'Raw indicates no winsorization. 1% and 2.5% refer to the lower percentile and its symmetric upper percentile.','P0':'Clinical predictors, number of occupied intervals, interval span and last interval index.','P1':'P0 plus first score.','P2':'P1 plus minimum score.','P3':'P2 plus last score.','P4':'P2 plus GCS pattern.','P5':'P3 plus GCS pattern.','P6':'P3 with piecewise linear terms at integer knots 4–14 for the first, minimum and last scores.','P7':'P6 plus GCS pattern.','V2–V7':'Corresponding P models using index admission rather than previous MIMIC-IV diagnoses.','M1':'Age and sex.','M2':'M1 plus admission characteristics, comorbidities, vital signs and laboratory values. See the variable dictionary.','M3':'M2 plus treatment records and GCS observation characteristics.','Components':'Among mutually exclusive deficits, 0 is intact, 1 eye, 2 verbal, 3 motor and 4 multiple.','Software':'Python 3.14.6, NumPy 2.5.1, pandas 3.0.5, SciPy 1.18.1, statsmodels 0.15.0, scikit-learn 1.9.0 and Matplotlib 3.11.1.'}
block(20,'Specifications','Definitions apply throughout this workbook.',[{'Term':k,'Specification':v} for k,v in legend.items()])
block(0,'Contents','First-day Glasgow Coma Scale scores and mortality in heart failure. Select a worksheet name to open its data.',[{'Worksheet':s['name'],'Content':s['title'],'Related manuscript section':s['new'],'Rows':sum(len(b['data']) for b in s['blocks'])} for s in tabs[1:]])
Path(sys.argv[3]).write_text(json.dumps(tabs,ensure_ascii=False,allow_nan=False))
print('Public rows',sum(len(b['data']) for t in tabs[1:] for b in t['blocks']))
