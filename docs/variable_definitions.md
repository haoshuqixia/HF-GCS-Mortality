# Cohorts, exposure and endpoints

## Patient selection

MIMIC-IV uses hospitalization diagnoses beginning with ICD-9-CM 428 or ICD-10-CM I50. The eICU definition uses the cardiovascular, ventricular disorders, congestive heart failure branch of the diagnosis tree. The study identifies documented heart failure, including secondary diagnoses. Ejection fraction is not required.

Use the first ICU stay of each hospitalization. Require adulthood, identifiers, ascertainable outcomes and survival in intensive care beyond 24 hours. Retain one eligible admission per person before final landmark verification. For MIMIC use ICU admission time and the stay key for ties. For eICU order by discharge year and the deterministic hash of the prefixed stay key. Age is capped at 90. Verify that hospital admission preceded the landmark and both hospital and ICU follow-up extend beyond it. Require consistent death status. See 02_cohort_selection/cohorts.py and 03_data_preprocessing/build.py.

## GCS

Both assessment and entry must be within [0, 86400) seconds. MIMIC timestamps are converted to elapsed seconds and eICU minute offsets are multiplied by 60. MIMIC requires co-timed valid eye, verbal and motor components (item codes 220739, 223900 and 223901, maxima 4, 5 and 6). Filter warning flags, unresolved conflicting values and explicitly untestable responses. eICU uses nonconflicting integer GCS Total observations from 3 to 15. Matched component triples are a separate analysis.

Calculate medians in left-closed hourly bins numbered 0–23. Require at least three observed bins with last minus first index at least 12. Actual elapsed time is evaluated separately. A is 15 → 15, B is <15 → 15, C is 15 → <15, and D is <15 → <15, regardless of intermediate values. Retain fractional hourly medians. Among those initially at 15, G1 is consistently 15, G2 recovers to 15 after a dip, G3 ends above 13 and below 15, and G4 ends at or below 13.

Table S16 uses actual valid timestamps for the first score, time remaining to the landmark and elapsed span. Count each person once in [22,24), [20,24) and [18,24) hours. Compute each overall and within-group denominator separately for eligible patients and complete cases.

## Endpoints and covariates

In-hospital death in (24,672] hours is the primary event. For cumulative incidence, event 1 is death, 2 is live discharge by day 28, and 0 is administrative censoring at day 28. Time is measured from ICU admission. No postdischarge mortality is inferred.

The eligible population supplies characteristics, competing events and observed profiles. The four main models share the same complete cases on the 24 Model 2 variables. Refer to 03_data_preprocessing/prepare.py for measurement ranges and unit conversions, basics.py for database-specific proxies, severity.py for the non-neurological score and 09_supplementary_analysis/dictionary.py for the full dictionary rendered in Table S17. The table is generated during the run.
