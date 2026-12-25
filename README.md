# HF-GCS-Mortality

**First-day changes in Glasgow Coma Scale scores and 28-day in-hospital mortality in critically ill patients with heart failure: a two-cohort landmark study**

Research software v1.1.0 · Target journal *Frontiers in Cardiovascular Medicine*

## Study overview and objectives

This retrospective study asks whether a change in Glasgow Coma Scale (GCS) score during the first ICU day is associated with subsequent in-hospital death in patients with heart failure. It also examines the magnitude of decline and recovery among patients who initially scored 15, and tests how much discrimination the four patterns add to simpler summaries of repeated measurements.

## Design and data sources

The two cohorts are analyzed separately. Measurements precede a 24-hour landmark. Follow-up ends at in-hospital death, live discharge or day 28 from ICU admission. Live discharge is a competing event for the cumulative incidence analysis. The observational estimates do not establish a causal effect.

Use [MIMIC-IV v3.1](https://physionet.org/content/mimiciv/3.1/) and [eICU-CRD v2.0](https://physionet.org/content/eicu-crd/2.0/). Each analyst needs independent credentials, required training and a signed agreement for each resource. The repository contains no patient data. See [access and file layout](docs/data_access.md).

## Software and setup

The reference system uses Python 3.14.6, R 4.6.0 with cmprsk 2.2-12, survival 3.8-6 and sandwich 3.1-1, and locally licensed Times New Roman fonts. Use a protected workspace. Install dependencies separately from the data. No step downloads data or contacts a database server.

```sh
python3 -m venv ../hf-env
. ../hf-env/bin/activate
python -m pip install -r requirements.txt
Rscript --vanilla -e 'library(cmprsk); library(sandwich); sessionInfo()'
cp config.example.toml ../hf-local.toml
```

## Database configuration and reproduction

Edit the two input paths and a new private output path in the copied TOML file. Preserve the original filenames and column orders. Paths are relative to the configuration file. Run the following from the repository root after configuration.

```sh
python -B run_all.py --config ../hf-local.toml --stage all
python -B run_all.py --config ../hf-local.toml --stage qc
```

The full command starts with raw records, checks the source versions and refuses an existing output directory. The second command rechecks a completed local run. The [reproduction guide](docs/reproducibility_guide.md) describes individual stages, seed formulas, environment details, errors and verification. Treat the entire run directory as restricted.

## Repository structure

| Directory | Responsibility |
|---|---|
| 01_data_extraction | Read compressed tables, assessment times and clinical records |
| 02_cohort_selection | Identify heart failure admissions and resolve repeat stays |
| 03_data_preprocessing | Construct landmark cohorts, harmonize variables and validate scores |
| 04_primary_analysis | Fit the prespecified models, estimate risks and generate aggregate tables |
| 05_secondary_analysis | Derive observed profiles, competing risks and prediction metrics |
| 06_sensitivity_analysis | Compare scoring rules, fit selection models and resample hospitals |
| 07_figures | Draw main and supplementary figures from the current run |
| 08_tables | Format results, legends and editable Word tables |
| 09_supplementary_analysis | Perform imputation, check timing and assemble the results registry |
| 10_quality_control | Validate with SQLite, independent Python calculations and R |

## V2.5 publication files

After the protected run, execute the following command with a fresh destination.

    python -B build_submission.py /secure/run /secure/new-publication

The publication stage reorganizes the same estimates into six supplementary figures, ten tables, eight methods sections and a workbook with 21 worksheets. It preserves the six main figures and three tables. See the [run instructions](docs/reproducibility_guide.md#publishing-the-reorganized-supplement) and [panel crosswalk](docs/v24_to_v25_crosswalk.md). The prior [v1.0.0 release](https://github.com/haoshuqixia/HF-GCS-Mortality/releases/tag/v1.0.0) remains the analysis reference.

## Statistical analyses and manuscript outputs

See [variable definitions](docs/variable_definitions.md) and [statistical methods](docs/statistical_methods.md) for group definitions, adjustment sets, competing risks, missingness, resampling, sensitivity analyses and prediction. [The manuscript map](docs/manuscript_mapping.md) links the original Figures 1–6, Tables 1–3, Figures S1–S9 and Tables S1–S17 to code, inputs and output files. The release includes source code and documentation only.

## Data availability, ethics and privacy

Both sources contain de-identified clinical records subject to controlled access. The original database approvals and de-identification processes are documented by PhysioNet. Users must follow their local review requirements. Keep all raw files, derived data, weights, fitted objects, bootstrap draws and logs inside the authorized environment. Review any proposed aggregate disclosures separately. Never commit local configuration or output files.

## Code availability and citation

The analysis entry point is `run_all.py`. This source distribution has no dependency on a prior run or on the manuscript. Cite Jiang M, Xu S, Zhou Y and Liu M, *HF-GCS-Mortality*, version 1.1.0, using [CITATION.cff](CITATION.cff). Cite both database versions separately following the dataset pages.

## License

[Rights notice](LICENSE) · [Third-party dependencies and methods](docs/third_party.md). No open-source license has been assigned pending authorization from the rights holders.
