# External Data Needs

Record what external datasets or published parameters the modeling route requires before
searching or downloading. Keep roles distinct:

- `official_problem`: files provided directly by COMAP.
- `true_dataset`: real tabular/time-series/spatial data downloaded locally and registered in
  `reports/data_source_manifest.csv` with SHA-256.
- `validation_source`: independent external dataset used to validate model predictions.
- `documentation_source`: specification sheets, reports, or literature (never disguised as a dataset).

## Required Inputs

| Quantity / Need | Role | Candidate Primary Source | Status |
| --- | --- | --- | --- |
| *(list problem inputs before searching)* | `official_problem` / `true_dataset` / `documentation_source` | Official agency, open repository, or peer-reviewed paper | pending |
