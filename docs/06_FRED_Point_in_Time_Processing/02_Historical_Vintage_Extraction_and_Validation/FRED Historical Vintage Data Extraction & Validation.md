## FRED Historical Vintage Data Extraction & Validation

### 1. Objective

The objective of this stage was to retrieve and validate historical versions of US economic indicators from FRED.

Unlike conventional economic datasets that contain only the currently available historical values, vintage data preserves the values as they appeared across different real-time periods.

This stage aimed to establish a reliable historical record of economic information while ensuring data integrity, completeness, and consistency with the initial-release observations.

### 2. Data Source

The project used the official Federal Reserve Economic Data (FRED) API.

| Resource | Source |
|---|---|
| FRED Website | https://fred.stlouisfed.org/ |
| API Documentation | https://fred.stlouisfed.org/docs/api/fred/series_observations.html |
| API Endpoint | `/series/observations` |
| Extraction Method | Historical observations using real-time vintage dates |
| API Output Format | Wide format (`output_type=2`) |

The extraction used the FRED API's real-time historical observation functionality to retrieve values associated with different vintage dates.

### 3. Vintage Extraction Methodology

The extraction process was designed to preserve the historical evolution of economic observations.

The main steps were:

1. Retrieve historical observations for each of the 15 economic series.
2. Request the available real-time vintage information.
3. Extract the resulting wide-format data.
4. Transform the data from Wide Format into Long Format.
5. Preserve the original economic reference date.
6. Preserve the corresponding vintage date.
7. Retain missing values rather than removing them.
8. Save individual vintage datasets and a consolidated dataset.

The resulting structure uses four principal fields:

| Column | Description |
|---|---|
| `series_id` | Official FRED series identifier |
| `observation_date` | Economic reference date |
| `vintage_date` | Date associated with the historical vintage |
| `value` | Value available in that vintage |

This structure allows each economic observation to be examined across its available historical versions.

### 4. Dataset Structure and Coverage

The extraction successfully processed all 15 target series.

| Metric | Result |
|---|---:|
| Total Series | 15 |
| Successful Series | 15 |
| Failed Series | 0 |
| Total Records | 9,447,116 |
| Missing Values | 4,840,573 |
| Non-Missing Values | 4,606,543 |
| Duplicate Series-Date-Vintage Keys | 0 |
| Combined Dataset Size | Approximately 280.77 MB |

The large number of records reflects the historical vintage structure, rather than the number of unique economic observations.

### 5. Data Transformation and Storage

The original wide-format responses were transformed into a unified long-format structure.

The datasets were stored in:

`data/processed/economic/fred_vintage/`

The extraction produced:

- Individual CSV files for each economic series.
- A consolidated historical vintage dataset.
- Supporting audit records.

Individual files were retained to support independent validation and facilitate subsequent processing.

### 6. Structural and Integrity Validation

Several independent checks were performed to establish the integrity of the extracted data.

The validation covered:

- Successful extraction of all 15 series.
- Consistency between individual files and the consolidated dataset.
- Correct data types and date fields.
- Absence of duplicate `(series_id, observation_date, vintage_date)` keys.
- Preservation of missing values.
- Correct ordering of the historical records.
- Consistency of the total record counts.

The consolidated dataset contained 9,447,116 records, with no duplicate observation-vintage keys.

### 7. Initial Release Comparison

A comparison was performed between the initial-release observations and the first available historical vintage values.

The purpose was to verify that the initial published values were consistent with the corresponding historical vintage records.

The comparison found no numerical mismatches among the comparable values.

Two documented exceptions were identified:

**Exception 1 — VIXCLS**

- Observation Date: 2023-02-24
- Initial Release Value: Missing (`.`)
- First Available Non-Missing Vintage: 21.67
- Vintage Date: 2023-02-28

The initial-release record was missing, while the first available non-missing historical vintage contained a value.

**Exception 2 — BAMLH0A0HYM2**

- Observation Date: 2023-12-04
- First Vintage Date: 2023-12-04
- First Vintage Value: 3.80
- Initial Release Dataset: Begins on 2023-12-05

The observation was present in the historical vintage data but absent from the initial-release dataset for that date.

These exceptions were documented rather than treated as numerical mismatches.

### 8. Missing Value Treatment

Missing values were preserved throughout the extraction and validation process.

The dataset contained:

- 9,447,116 total records.
- 4,840,573 missing values.
- 4,606,543 non-missing values.

The validation also established that no missing values appeared after the first available non-missing vintage for the same observation.

Preserving these records is important because the absence of a value in an earlier vintage represents historical information about data availability.

### 9. Limitations

Several methodological considerations remain important:

1. Vintage dates represent date-level real-time information and do not establish exact intraday publication timestamps.
2. The first available vintage should not automatically be interpreted as an exact publication timestamp.
3. Some initial-release records may be missing or absent from the comparison dataset.
4. Missing values must remain distinguishable from numerical revisions.
5. Historical vintage availability does not, by itself, determine the exact trading session on which information could safely be used.

The final limitation was addressed in the subsequent temporal alignment stage.

### 10. Final Assessment

**Status: COMPLETED — INDEPENDENTLY VALIDATED**

The historical vintage extraction successfully processed all 15 economic series and generated a consolidated dataset containing 9,447,116 records.

Structural integrity checks confirmed that individual datasets matched the consolidated output, with no duplicate keys or unexplained record differences.

The initial-release comparison identified no numerical mismatches among comparable values, with two documented data-coverage exceptions.

The resulting vintage dataset was approved as the historical source for subsequent revision analysis and point-in-time temporal alignment.
