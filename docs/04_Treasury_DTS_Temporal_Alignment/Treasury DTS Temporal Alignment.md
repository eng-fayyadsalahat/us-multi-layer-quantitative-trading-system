# Treasury DTS Temporal Alignment
## Technical Documentation and Quality Assessment

### 1. Objective

The objective of this stage was to establish a reliable temporal alignment between US Treasury Daily Treasury Statement (DTS) features and the US stock market trading calendar.

The main purpose was to ensure that Treasury information is only made available to the trading system after its actual publication and availability window, preventing look-ahead bias during subsequent feature integration and model development.

### 2. Input Data

Two datasets were used:

| Dataset | Description |
|---|---|
| `treasury_daily_features.csv` | Processed daily Treasury features |
| `trading_calendar.csv` | SPY-based US trading calendar |

The Treasury dataset contained 1,156 records and 17 columns before alignment.

The trading calendar contained 1,254 trading sessions covering December 1, 2021, through November 30, 2026.

### 3. Temporal Alignment Methodology

The alignment process followed a conservative availability rule.

For each Treasury record:

1. `Publication_Date` was treated as the Treasury publication date.
2. The following US federal business day was calculated.
3. The first SPY trading session strictly after that business day was selected as the availability date.
4. The corresponding trading session index was recorded.

The resulting dataset includes:

- `Publication_Date`
- `Following_Business_Day`
- `Available_From_Date`
- `Available_Session_Index`
- `Calendar_Days_To_Availability`
- `Business_Day_To_Availability`

This approach prevents the trading system from using Treasury information on or before the conservative availability boundary.

### 4. Alignment Results

| Metric | Result |
|---|---:|
| Total Treasury Records | 1,156 |
| Successfully Aligned | 1,155 |
| Unmapped Records | 1 |
| Duplicate Publication Dates | 0 |
| Duplicate Rows | 0 |
| Missing Publication Dates | 0 |
| Availability Date Mismatches | 0 |
| Following Business Day Mismatches | 0 |

The alignment process preserved all original records and all 16 Treasury features.

### 5. Availability Delay Analysis

The average delay between publication and availability was 2.92 calendar days.

| Calendar Days | Number of Records |
|---|---:|
| 2 | 651 |
| 3 | 19 |
| 4 | 407 |
| 5 | 78 |

The observed delays reflect weekends and federal holidays, as well as the conservative trading-session availability rule.

### 6. Temporal Integrity Validation

The independent Jupyter Notebook performed the following checks:

| Validation | Result |
|---|---|
| No Duplicate Rows | PASS |
| No Duplicate Publication Dates | PASS |
| No Invalid Publication Dates | PASS |
| Publication Dates Sorted | PASS |
| Following Business Day Correct | PASS |
| Availability Dates Correct | PASS |
| Availability After Publication | PASS |
| Availability After Following Business Day | PASS |
| Availability Dates Exist in SPY Calendar | PASS |
| Original Features Preserved | PASS |

All temporal integrity checks passed.

### 7. Unmapped Record Investigation

One record remained unmapped:

| Field | Value |
|---|---|
| Publication Date | 2026-11-27 |
| Following Business Day | 2026-11-30 |
| Available From Date | NaT |

The last available SPY trading session in the calendar was November 30, 2026.

Under the selected alignment methodology, this record requires the next trading session after November 30. That session was outside the available calendar range.

This is a calendar-boundary limitation rather than a temporal alignment error.

The record was retained in the output dataset and was not assigned an incorrect availability date.

It can be aligned after the trading calendar is extended with the next completed SPY session.

### 8. Missing Values in Treasury Features

The original Treasury features contain missing values in rolling calculations, particularly at the beginning of the dataset.

These missing values are expected because rolling features require sufficient historical observations.

No imputation or removal was performed during temporal alignment. Missing-value treatment will be addressed later during model dataset preparation.

### 9. Output Files

The alignment process generated:

**Aligned Dataset:**
`data/processed/economic/treasury_aligned_features.csv`

**Quality Audit:**
`data/processed/economic/audits/treasury_alignment_audit.json`

**Independent Validation Notebook:**
`notebooks/05_temporal_alignment/02_treasury_alignment/treasury_alignment_analysis.ipynb`

### 10. Final Assessment

The Treasury DTS Temporal Alignment stage received the status:

**CONDITIONALLY APPROVED — CALENDAR BOUNDARY**

The alignment methodology passed all temporal validation checks. A total of 1,155 records were successfully aligned, while one record remained pending because its required availability session was beyond the current trading calendar.

No data was deleted, no availability date was artificially assigned, and all original Treasury features were preserved.

The resulting dataset is suitable for subsequent development, subject to updating the trading calendar when the next completed market session becomes available.

### 11. Next Stage

The next stage is **FRED Temporal Alignment**.

Each of the 15 FRED economic series will require an appropriate availability methodology based on its publication frequency, release schedule, and revision characteristics.

Observation dates will not be treated as publication dates. Historical data availability and vintage considerations must be addressed before integrating FRED features into the final market dataset.
