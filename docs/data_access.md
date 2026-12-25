# Authorized data access

1. Create an individual PhysioNet account and complete credentialing and the required human research protection training.
2. Request access separately for [MIMIC-IV v3.1](https://doi.org/10.13026/kpb9-mt58) and [eICU-CRD v2.0](https://doi.org/10.13026/C2WM1R). Read and accept the [MIMIC agreement](https://physionet.org/content/mimiciv/view-dua/3.1/) and [eICU agreement](https://physionet.org/content/eicu-crd/view-dua/2.0/).
3. Obtain the original files using an authorized institutional process. Do not place them inside the repository. Confirm the versions and integrity against the official distribution before running.
4. Run on a controlled machine. Use approved storage and access controls for the entire output directory. Do not share clinical or derived patient data. The agreements require contribution of analysis code to a repository open to the research community when results are openly disseminated.

## File contract

The MIMIC directory contains CHANGELOG.txt, hosp/ and icu/. Keep each table as a header-bearing CSV compressed with gzip. The hospital files include patients, admissions, diagnoses_icd, procedures_icd, services, transfers, omr and labevents. The ICU files include icustays, chartevents, inputevents, outputevents and procedureevents. Patient, admission and stay keys are subject_id, hadm_id and stay_id.

Keep the eICU ZIP intact. Its top directory must have the same name as the ZIP stem. Required gzip tables include patient, hospital, diagnosis, pastHistory, nurseCharting, vitalPeriodic, vitalAperiodic, lab, infusionDrug, respiratoryCharting, respiratoryCare and treatment. Join stays by patientunitstayid and use hospital and person identifiers only inside the protected workspace. The source readers use the original field positions. A re-export with reordered fields is unsupported.

Python reads source files in read-only mode. SQLite validates a derived candidate table in memory. No server password, SQL dump, access key or cloud service is required. Do not use shared caches, remote debugging, notebook previews or external logging tools with these records.
