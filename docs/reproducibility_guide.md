# Reproduction guide

## Before execution

Keep the repository separate from restricted inputs, dependencies and every run directory. Use an environment with Python 3.14.6 and the pinned requirements. In R 4.6.0, install cmprsk 2.2-12, survival 3.8-6 and sandwich 3.1-1 from CRAN or its archives using the institution's approved package service. Keep Rscript on PATH. Use the optional r_library setting for a nondefault installation. Install Times New Roman separately where Matplotlib can find it or specify a folder containing the licensed TrueType files.

Version checks for the source release rely on the MIMIC change log and the eICU archive name and member layout. Verify file checksums independently. No patient data are supplied for testing. Run the program locally without Python optimization flags. The launcher limits BLAS threads and sets a private umask. Use trusted, access-controlled filesystems because the workflow creates and reloads restricted pickle files. Never point it to a run directory obtained from another person.

## Order of operations

Start with a fresh path in your copied configuration. Use the full command in the README or run these stages individually, in order.

```sh
for stage in extract cohort analysis synthesis figures tables qc
do
  python -B run_all.py --config ../hf-local.toml --stage "$stage" || break
done
```

| Stage | Reads | Produces inside the protected output directory |
|---|---|---|
| extract | Source archives and hospitalization records | Read-only source scans, candidate events and narrow streams in cohort/04_Derived_Data |
| cohort | Streams and original demographic and admission records | Linked observations, landmark flags, exposure patterns and severity inputs |
| analysis | Derived cohorts and source checks | cohort/14_Tables, Data/All, model diagnostics and private resampling objects |
| synthesis | Newly fitted estimates and valid records | Data/results.json, Data/Result_registry.csv and timing audit tables |
| figures | Current run registry and event records | Figures/Main, Figures/Supplement and Data/Figure_sources |
| tables | Registry, timing summaries and rendered images | Data/Displays, Data/Tables and two editable Word documents |
| qc | Same run and original inputs | cohort/05_QA/QA.csv and 05_QA/Audit.csv |

A stage requires the preceding completion marker. Repeating a stage invalidates downstream markers. Extraction and full runs reject existing output roots. Checkpoints for incomplete bootstrap and imputation jobs are local to that run. After changing inputs, code, dependencies or configuration, use a new run. Never import checkpoints from another run. The workers setting limits concurrent tasks. Bootstrap tasks may create their own worker processes. Set workers to 1 on memory-constrained systems.

## Seeds and precision

The cross-fitting and prediction seed is 20261223. Imputation uses 20261223 for MIMIC and 20261224 for eICU. Profile resampling uses 12000 + 1000 times the eICU indicator + 100 times interval width + 24 times zero-based group + interval index. Paired validity draws start at 20261224 plus the attempt index. Hospital draws use 901300 plus the attempt index. The auxiliary weighting run has 500 draws. The two principal hospital series and paired validity series target 2000 successful replicates each. Prediction and profile intervals use 2000 draws. Counts must match exactly. Review numerical differences against exported precision and the displayed rounding. Never edit estimates to force agreement.

## Troubleshooting and inspection

The console records job labels, source locations and exit status. Child output is suppressed to protect clinical content. A failed stage stops the workflow. Check the local environment, access permissions, dependency versions and the relevant source line in a protected session. Do not send patient data or diagnostic traces to external services. Independent QC checks SQL counts, key uniqueness, event timing, independent regression and covariance calculations, R fits, Gray tests, pooling, selection weights, resampling, risk sets, and expected output counts. QC does not use a hidden reference dataset.

For separate document environments, set document_python to the Python executable providing python-docx, pypdf, Pillow, NumPy and pandas. The local verification used Python 3.12.16 with NumPy 2.3.5, pandas 2.2.3, Pillow 13.0.0, python-docx 1.2.0 and pypdf 6.21.4 for document assembly and vector page scaling. All statistical estimates and plots were computed in the analysis environment.

## Publishing the reorganized supplement

Complete the seven stages in a protected directory first. Set HF_FONTS to a directory containing licensed Times New Roman TTF files if the fonts are outside the system search path. HF_DOC_PYTHON can point to a separate Python interpreter with python-docx, lxml and Pillow. Keep temporary storage inside the approved environment.

    python -B build_submission.py /secure/run /secure/new-publication

The first argument must be a completed run with Data/results.json, Data/S16_timestamps.csv, Data/Tables, Data/Displays, Figures/Main and the generated main Word figures and tables. The second argument must be a new directory outside the run and repository. This step uses the existing estimates, including unavailable values. It never refits models. It writes a separate editable main figure and table document, six TIFFs, supplementary methods, six supplementary figures in four formats, ten editable supplementary tables and an indexed workbook. The original raw analysis entry point remains run_all.py.

To update the authors' own field-enabled manuscript and assemble a combined review copy, append --manuscript followed by the path to the original V2.4 GitHub review DOCX. That file is intentionally excluded from the source archive. The optional environment setting HF_CITE_RELEASE=1.1.0 updates the software citation and hyperlink for the published release. Without it the adapter retains the source version. The adapter checks paragraph structure and original phrases before editing. Check the master and input run belong to the same analysis before using those private copies. Export Word previews with a local renderer and verify fonts and pagination before submission.

The standard exporter uses Python and registered internal worksheet links. For the styled workbook, use python submission/data.py RUN DESTINATION SPEC followed by node submission/export.mjs SPEC OUTPUT.xlsx and python submission/validate.py RUN DESTINATION SPEC. Set OUTPUT.xlsx to DESTINATION/03_Supplementary_Materials/V2.5_Supplementary_Data.xlsx. The optional renderer requires a locally available @oai/artifact-tool installation. Its display style and hyperlink formulas differ from the portable workbook. Both consume the same specification and pass the same value checks. Keep the intermediate specification private.

The validator reads all worksheet headers and data cells, checks link counts, figure files, output resolution and panel counts. It does not perform institutional disclosure review. The output retains source precision where available. Published baseline summaries may be formatted strings. Risk differences are converted directly from stored proportions to percentage points. See [the crosswalk](v24_to_v25_crosswalk.md) for full panel lineage. Source keys in definitions.json are variable definitions, with no observed data. methods.txt is a rendering template. No clinical files or output workbooks are included.
