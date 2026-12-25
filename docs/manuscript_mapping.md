# Manuscript mapping

The launcher orders extraction, cohort preparation, analysis, synthesis, figures, tables and QC. Stage 4 combines the estimates in 09_supplementary_analysis/assemble.py. Input keys refer to Data/results.json, except S16_timestamps, a CSV in Data. The manuscript map names the underlying analytic routines and final renderer for each output. Figure PNG files also have TIFF, vector PDF and SVG counterparts. Captions and editable tables are assembled by 08_tables/legends.py and 08_tables/docs.py.

| Item | Subject | Stage | Analysis script | Aggregate inputs | Rendering code | Expected output |
|---|---|---|---|---|---|---|
| Figure 1 | BW_Timeline | 5 | 04_primary_analysis/analysis.py | Flow | 07_figures/maincharts.py | Figures/Main/F1_BW_Timeline.png |
| Figure 2 | Transitions | 5 | 04_primary_analysis/analysis.py | Fig2 | 07_figures/plots.py | Figures/Main/F2_Transitions.png |
| Figure 3 | Observed | 5 | 05_secondary_analysis/dynamic.py | Exposure96 | 07_figures/plots.py | Figures/Main/F3_Observed.png |
| Figure 4 | Incidence | 5 | 04_primary_analysis/analysis.py | CIF Gray | 07_figures/four.py | Figures/Main/F4_Incidence.png |
| Figure 5 | Initial15 | 5 | 04_primary_analysis/analysis.py | Risk15 | 07_figures/maincharts.py | Figures/Main/F5_Initial15.png |
| Figure 6 | Sensitivity | 5 | 04_primary_analysis/analysis.py, 09_supplementary_analysis/mi.py, 06_sensitivity_analysis/weight_analysis.py | Associations MI50 Weight_effects | 07_figures/maincharts.py | Figures/Main/F6_Sensitivity.png |
| Figure S1 | Reclassification | 5 | 06_sensitivity_analysis/pair.py | Reclass | 07_figures/plots.py | Figures/Supplement/S1_Reclassification.png |
| Figure S2 | Distribution | 5 | 05_secondary_analysis/dynamic.py | Exposure96 | 07_figures/plots.py | Figures/Supplement/S2_Distribution.png |
| Figure S3 | Components | 5 | 04_primary_analysis/analysis.py | Components | 07_figures/plots.py | Figures/Supplement/S3_Components.png |
| Figure S4 | Recovery | 5 | 04_primary_analysis/analysis.py | Recovery | 07_figures/plots.py | Figures/Supplement/S4_Recovery.png |
| Figure S5 | Hospitals | 5 | 06_sensitivity_analysis/weights.py | Hospitals Weighted | 07_figures/plots.py | Figures/Supplement/S5_Hospitals.png |
| Figure S6a | Weighting | 5 | 06_sensitivity_analysis/weight_analysis.py | Love Weight_hist21 Diagnostics_show | 07_figures/plots.py | Figures/Supplement/S6a_Weighting.png |
| Figure S6b | Weighting | 5 | 06_sensitivity_analysis/weight_analysis.py | Love Weight_hist21 Diagnostics_show | 07_figures/plots.py | Figures/Supplement/S6b_Weighting.png |
| Figure S6c | Weighting | 5 | 06_sensitivity_analysis/weight_analysis.py | Love Weight_hist21 Diagnostics_show | 07_figures/plots.py | Figures/Supplement/S6c_Weighting.png |
| Figure S6d | Weighting | 5 | 06_sensitivity_analysis/weight_analysis.py | Love Weight_hist21 Diagnostics_show | 07_figures/plots.py | Figures/Supplement/S6d_Weighting.png |
| Figure S7 | Subgroups | 5 | 04_primary_analysis/analysis.py | Subgroups | 07_figures/plots.py | Figures/Supplement/S7_Subgroups.png |
| Figure S8 | Calibration | 5 | 05_secondary_analysis/prediction.py | Calibration | 07_figures/plots.py | Figures/Supplement/S8_Calibration.png |
| Figure S9 | Imputation | 5 | 09_supplementary_analysis/mi.py | m_MI_trace e_MI_trace | 07_figures/plots.py | Figures/Supplement/S9_Imputation.png |
| Table 1A | Baseline and first-day characteristics according to Glasgow Coma Scale patterns. Panel A. MIMIC-IV | 6 | 04_primary_analysis/analysis.py | Baseline Outcomes Table1M | 08_tables/tables.py + 08_tables/table_v24.py | Data/Displays/Table1A.csv |
| Table 1B | Baseline and first-day characteristics according to Glasgow Coma Scale patterns. Panel B. eICU-CRD | 6 | 04_primary_analysis/analysis.py | Baseline Outcomes Table1E | 08_tables/tables.py + 08_tables/table_v24.py | Data/Displays/Table1B.csv |
| Table 2A | Associations of first-day Glasgow Coma Scale patterns with 28-day in-hospital mortality. Panel A. Observed mortality and odds ratios | 6 | 04_primary_analysis/analysis.py | Primary Risk Associations | 08_tables/tables.py + 08_tables/table_v24.py | Data/Displays/Table2A.csv |
| Table 2B | Panel B. Standardized mortality risks and risk differences | 6 | 04_primary_analysis/analysis.py | Risk Associations | 08_tables/tables.py + 08_tables/table_v24.py | Data/Displays/Table2B.csv |
| Table 3A | Mortality and adjusted comparisons among patients with an initial Glasgow Coma Scale score of 15. Panel A. MIMIC-IV | 6 | 04_primary_analysis/analysis.py | Risk15 InitialFull Associations | 08_tables/tables.py + 08_tables/table_v24.py | Data/Displays/Table3A.csv |
| Table 3B | Panel B. eICU-CRD | 6 | 04_primary_analysis/analysis.py | Risk15 InitialFull Associations | 08_tables/tables.py + 08_tables/table_v24.py | Data/Displays/Table3B.csv |
| Table S1a | MIMIC-IV, descriptive cohort | 6 | 04_primary_analysis/analysis.py | Baseline Table1M | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS1a.csv |
| Table S1b | MIMIC-IV, descriptive cohort (continued) | 6 | 04_primary_analysis/analysis.py | Baseline Table1M | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS1b.csv |
| Table S1c | eICU-CRD, descriptive cohort | 6 | 04_primary_analysis/analysis.py | Baseline Table1E | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS1c.csv |
| Table S1d | eICU-CRD, descriptive cohort (continued) | 6 | 04_primary_analysis/analysis.py | Baseline Table1E | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS1d.csv |
| Table S2a | MIMIC-IV, nonmissing denominators | 6 | 04_primary_analysis/analysis.py | Baseline Table1M | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS2a.csv |
| Table S2b | MIMIC-IV, nonmissing denominators (continued) | 6 | 04_primary_analysis/analysis.py | Baseline Table1M | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS2b.csv |
| Table S2c | eICU-CRD, nonmissing denominators | 6 | 04_primary_analysis/analysis.py | Baseline Table1E | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS2c.csv |
| Table S2d | eICU-CRD, nonmissing denominators (continued) | 6 | 04_primary_analysis/analysis.py | Baseline Table1E | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS2d.csv |
| Table S2e | Selection after exclusion of untestable assessments in MIMIC-IV | 6 | 06_sensitivity_analysis/pair.py | Validity_selection | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS2e.csv |
| Table S3a | Agreement of raw and hourly classifications | 6 | 04_primary_analysis/analysis.py | Agreement | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS3a.csv |
| Table S3b | MIMIC-IV, group A   15 → 15 | 6 | 05_secondary_analysis/dynamic.py | Exposure96 | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS3b.csv |
| Table S3c | MIMIC-IV, group B   <15 → 15 | 6 | 05_secondary_analysis/dynamic.py | Exposure96 | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS3c.csv |
| Table S3d | MIMIC-IV, group C   15 → <15 | 6 | 05_secondary_analysis/dynamic.py | Exposure96 | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS3d.csv |
| Table S3e | MIMIC-IV, group D   <15 → <15 | 6 | 05_secondary_analysis/dynamic.py | Exposure96 | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS3e.csv |
| Table S3f | eICU-CRD, group A   15 → 15 | 6 | 05_secondary_analysis/dynamic.py | Exposure96 | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS3f.csv |
| Table S3g | eICU-CRD, group B   <15 → 15 | 6 | 05_secondary_analysis/dynamic.py | Exposure96 | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS3g.csv |
| Table S3h | eICU-CRD, group C   15 → <15 | 6 | 05_secondary_analysis/dynamic.py | Exposure96 | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS3h.csv |
| Table S3i | eICU-CRD, group D   <15 → <15 | 6 | 05_secondary_analysis/dynamic.py | Exposure96 | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS3i.csv |
| Table S4a | MIMIC-IV reclassification, Landmark | 6 | 06_sensitivity_analysis/pair.py | ABCD_matrix | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS4a.csv |
| Table S4b | MIMIC-IV reclassification, Common eligible | 6 | 06_sensitivity_analysis/pair.py | ABCD_matrix | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS4b.csv |
| Table S4c | MIMIC-IV reclassification, Common CC | 6 | 06_sensitivity_analysis/pair.py | ABCD_matrix | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS4c.csv |
| Table S4d | Comparisons on original and fixed samples | 6 | 06_sensitivity_analysis/pair.py | ABCD_models | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS4d.csv |
| Table S4e | Paired differences on the common sample | 6 | 06_sensitivity_analysis/pair.py | Paired_bootstrap | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS4e.csv |
| Table S5a | Timing discrepancies and exclusions at one hour | 6 | 09_supplementary_analysis/timing_flags.py | Timing_summary | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS5a.csv |
| Table S5b | Timing flags among excluded patients | 6 | 09_supplementary_analysis/timing_flags.py | Timing_flags | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS5b.csv |
| Table S5c | Exit time tolerances in the current cohorts | 6 | 04_primary_analysis/analysis.py | Time_models | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS5c.csv |
| Table S6a | MIMIC-IV, component deficits at the last assessment | 6 | 04_primary_analysis/analysis.py | Components | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS6a.csv |
| Table S6b | eICU-CRD, component deficits at the last assessment | 6 | 04_primary_analysis/analysis.py | Components | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS6b.csv |
| Table S6c | Support by the index assessment | 6 | 04_primary_analysis/analysis.py | Support | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS6c.csv |
| Table S7a | Recovery opportunities after the first nadir | 6 | 04_primary_analysis/analysis.py | Recovery | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS7a.csv |
| Table S8a | MIMIC-IV non-neurological SOFA inputs and domains | 6 | 03_data_preprocessing/severity.py | SOFA_summary | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS8a.csv |
| Table S8b | Alternative severity adjustments | 6 | 04_primary_analysis/analysis.py | SOFA | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS8b.csv |
| Table S9a | Principal heart failure restrictions | 6 | 04_primary_analysis/analysis.py | HF | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS9a.csv |
| Table S9b | Alternative clinical populations | 6 | 04_primary_analysis/analysis.py | HF | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS9b.csv |
| Table S10a | Hospital coverage thresholds in eICU-CRD | 6 | 06_sensitivity_analysis/weights.py | Coverage | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS10a.csv |
| Table S11a | Selection models and target populations | 6 | 06_sensitivity_analysis/weight_analysis.py | Selection_targets | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS11a.csv |
| Table S11b | Joint weights and balance | 6 | 06_sensitivity_analysis/weight_analysis.py | Diagnostics_show | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS11b.csv |
| Table S11c | eICU-CRD hospital bootstrap with refitted models | 6 | 06_sensitivity_analysis/prob.py | Legacy_bootstrap Aligned_bootstrap | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS11c.csv |
| Table S12a | MIMIC-IV, principal sensitivity contrasts | 6 | 04_primary_analysis/analysis.py, 09_supplementary_analysis/mi.py, 06_sensitivity_analysis/weight_analysis.py | Fig6 Associations MI50 Weight_effects | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS12a.csv |
| Table S12b | eICU-CRD, principal sensitivity contrasts | 6 | 04_primary_analysis/analysis.py, 09_supplementary_analysis/mi.py, 06_sensitivity_analysis/weight_analysis.py | Fig6 Associations MI50 Weight_effects | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS12b.csv |
| Table S12c | Standardized risks in patients with an initial score of 15 | 6 | 04_primary_analysis/analysis.py | Risk15 | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS12c.csv |
| Table S12d | All five planned contrasts for each initial-15 cohort | 6 | 04_primary_analysis/analysis.py | InitialFull | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS12d.csv |
| Table S12e | MIMIC-IV, initial-15 model parameters | 6 | 04_primary_analysis/analysis.py | Associations_coefficients | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS12e.csv |
| Table S12f | eICU-CRD, initial-15 model parameters | 6 | 04_primary_analysis/analysis.py | Associations_coefficients | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS12f.csv |
| Table S13a | Subgroup associations and interaction tests | 6 | 04_primary_analysis/analysis.py | Subgroups | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS13a.csv |
| Table S14a | Multiple imputation of missing covariates | 6 | 09_supplementary_analysis/mi.py | MI50 | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS14a.csv |
| Table S15a | MIMIC-IV, prediction performance | 6 | 05_secondary_analysis/prediction.py | Prediction | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS15a.csv |
| Table S15b | MIMIC-IV, paired differences | 6 | 05_secondary_analysis/prediction.py | Prediction_delta | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS15b.csv |
| Table S15c | eICU-CRD, prediction performance | 6 | 05_secondary_analysis/prediction.py | Prediction | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS15c.csv |
| Table S15d | eICU-CRD, paired differences | 6 | 05_secondary_analysis/prediction.py | Prediction_delta | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS15d.csv |
| Table S16 | Timing of valid Glasgow Coma Scale assessments in the first 24 h by cohort and pattern | 6 | 09_supplementary_analysis/timing.py | S16_timestamps | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS16.csv |
| Table S17a | Variable definitions and coding | 6 | 09_supplementary_analysis/dictionary.py | Dictionary | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS17a.csv |
| Table S17b | Variable definitions and coding (continued) | 6 | 09_supplementary_analysis/dictionary.py | Dictionary | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS17b.csv |
| Table S17c | Variable definitions and coding (continued) | 6 | 09_supplementary_analysis/dictionary.py | Dictionary | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS17c.csv |
| Table S17d | Variable definitions and coding (continued) | 6 | 09_supplementary_analysis/dictionary.py | Dictionary | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS17d.csv |
| Table S17e | Variable definitions and coding (continued) | 6 | 09_supplementary_analysis/dictionary.py | Dictionary | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS17e.csv |
| Table S17f | Variable definitions and coding (continued) | 6 | 09_supplementary_analysis/dictionary.py | Dictionary | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS17f.csv |
| Table S17g | Variable definitions and coding (continued) | 6 | 09_supplementary_analysis/dictionary.py | Dictionary | 08_tables/tables.py + 08_tables/table_v24.py | Data/Tables/TableS17g.csv |

## V2.5 publication outputs

Run build_submission.py after the seven original stages. Paths in this section are relative to submission/. The original 82 items above remain reproducible. See [the crosswalk](v24_to_v25_crosswalk.md) for panel-level destinations.

| Asset | Source or output block | Renderer |
| --- | --- | --- |
| Figure 1 | Figures/Main/F1_BW_Timeline.tiff | figures.py (unchanged RGB content) |
| Figure 2 | Figures/Main/F2_Transitions.tiff | figures.py (unchanged RGB content) |
| Figure 3 | Figures/Main/F3_Observed.tiff | figures.py (unchanged RGB content) |
| Figure 4 | Figures/Main/F4_Incidence.tiff | figures.py (unchanged RGB content) |
| Figure 5 | Figures/Main/F5_Initial15.tiff | figures.py (unchanged RGB content) |
| Figure 6 | Figures/Main/F6_Sensitivity.tiff | figures.py (unchanged RGB content) |
| Table 1A | Data/Displays/Table1A.csv | documents.py (staged main document or supplied manuscript) |
| Table 1B | Data/Displays/Table1B.csv | documents.py (staged main document or supplied manuscript) |
| Table 2A | Data/Displays/Table2A.csv | documents.py (staged main document or supplied manuscript) |
| Table 2B | Data/Displays/Table2B.csv | documents.py (staged main document or supplied manuscript) |
| Table 3A | Data/Displays/Table3A.csv | documents.py (staged main document or supplied manuscript) |
| Table 3B | Data/Displays/Table3B.csv | documents.py (staged main document or supplied manuscript) |
| Figure S1 | Reclass | figures.py and documents.py |
| Figure S2 | Components | figures.py and documents.py |
| Figure S3 | Recovery | figures.py and documents.py |
| Figure S4 | Weight_hist21, Weight_balance, Diagnostics | figures.py and documents.py |
| Figure S5 | Subgroups | figures.py and documents.py |
| Figure S6 | Calibration | figures.py and documents.py |
| Table S1 | Baseline, S2a–d | documents.py (supplement) |
| Table S2 | Exposure96 and S16_timestamps | documents.py (supplement) |
| Table S3 | S2e, S3a, S4a–e | documents.py (supplement) |
| Table S4 | S5a–c, Time_models | documents.py (supplement) |
| Table S5 | S6a–c, S7a, Components, Recovery | documents.py (supplement) |
| Table S6 | S8b, S9a–b and HF (No brain or arrest, checked against Fig6) | documents.py (supplement) |
| Table S7 | S10a, S11a–c, Diagnostics, Weight_effects | documents.py (supplement) |
| Table S8 | S12a–b, S12d, S14a, InitialFull | documents.py (supplement) |
| Table S9 | S13a, Subgroups | documents.py (supplement) |
| Table S10 | S15a and S15c, Prediction_delta (P4 vs P2, P5 vs P3, P7 vs P6) | documents.py (supplement) |
| Supplementary Methods | methods.txt | documents.py |
| 00_Index | Contents | data.py and portable.py or export.mjs |
| 01_Variable_Dictionary | Dictionary | data.py and portable.py or export.mjs |
| 02_Extended_Baseline | Baseline, Outcomes, Flow | data.py and portable.py or export.mjs |
| 03_Missing_Data | Baseline, Missing_by_group | data.py and portable.py or export.mjs |
| 04_GCS_Coverage | Exposure96 | data.py and portable.py or export.mjs |
| 05_GCS_Distribution | Exposure96 | data.py and portable.py or export.mjs |
| 06_Reclassification | Agreement, Validity_selection, ABCD_matrix, ABCD_agreement, ABCD_models, Reclass | data.py and portable.py or export.mjs |
| 07_Timing_Diagnostics | Timing_summary, Timing_flags, Time_models | data.py and portable.py or export.mjs |
| 08_GCS_Components | Components, Support | data.py and portable.py or export.mjs |
| 09_Recovery_Analyses | Opportunity, Recovery | data.py and portable.py or export.mjs |
| 10_Severity_Adjustment | SOFA_summary, SOFA_counts, SOFA, HF | data.py and portable.py or export.mjs |
| 11_Hospital_Coverage | Coverage, Weighted | data.py and portable.py or export.mjs |
| 12_Weighting_Diagnostics | Selection_targets, Diagnostics, Weight_effects, Weight_balance, Weight_hist21 | data.py and portable.py or export.mjs |
| 13_Bootstrap_Results | Paired_bootstrap, Hospital bootstrap | data.py and portable.py or export.mjs |
| 14_Model_Coefficients | Associations_coefficients | data.py and portable.py or export.mjs |
| 15_Sensitivity_Results | Primary, Risk, Risk15, Four, MI50, Subgroups, Associations, InitialFull, Gray, CIF | data.py and portable.py or export.mjs |
| 16_Imputation_Diagnostics | PMM cycles, Distributions | data.py and portable.py or export.mjs |
| 17_Prediction_Performance | Prediction, Calibration | data.py and portable.py or export.mjs |
| 18_Paired_Comparisons | Prediction_delta | data.py and portable.py or export.mjs |
| 19_Assessment_Timing | S16_timestamps | data.py and portable.py or export.mjs |
| 20_Software_and_Models | Specifications | data.py and portable.py or export.mjs |

Exposure96 supplies both the assessment counts and score distributions. Workbook block names are defined in data.py. validate.py checks the saved workbook, panel count and figure files.
