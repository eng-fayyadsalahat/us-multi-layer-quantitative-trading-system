# Stage 04 — Economic Exploratory Data Analysis
## Detailed Stage Completion Report

**Status:** APPROVED — COMPLETE  
**Stage:** 04 — Economic Exploratory Data Analysis  
**Dataset:** Stock, Market & Economic Integrated Dataset  
**Reporting Scope:** FRED and U.S. Treasury economic features

---

## 1. Executive Summary

The Economic Exploratory Data Analysis (EDA) stage was completed and formally approved.

The analysis examined the 171 economic columns available in the integrated stock, market, and economic dataset, consisting of:

- 150 FRED-related columns representing 15 economic series and their associated temporal metadata.
- 21 U.S. Treasury-related columns, including economic values, derived measurements, and publication/availability metadata.

For the statistical and distributional analysis, 31 numeric economic value features were examined:

- 15 FRED economic value features.
- 16 Treasury economic value features.

The analysis covered 1,254 approved SPY trading sessions from December 1, 2021, through November 30, 2026.

The stage produced the required analytical CSV files, diagnostic outputs, correlation matrices, and visualizations.

Final validation passed all 51 checks with zero failures.

No source data was modified, and no economic feature engineering or predictive modeling was performed during this stage.

---

## 2. Input Data and Scope

### 2.1 Primary Integrated Dataset

**Input:**

`data/processed/integration/stock_market_economic/stock_market_economic_daily.parquet`

Dataset characteristics:

| Attribute | Value |
|---|---:|
| Total rows | 5,798,033 |
| Total columns | 315 |
| Parquet row groups | 95 |
| Dataset size | Approximately 0.303 GB |
| Trading sessions | 1,254 |
| Economic columns | 171 |
| Numeric economic value features | 31 |

The economic EDA used the existing integrated economic values rather than rebuilding or downloading the underlying data.

Because economic values are shared across stock records for a given trading date, the analysis used a daily economic dataset with one representative observation per date.

This avoided unnecessary processing of the full stock-level dataset for analyses that operate at the economic time-series level.

### 2.2 FRED Economic Series

The 15 FRED series examined were:

| Series | Description |
|---|---|
| DFF | Federal Funds Effective Rate |
| CPIAUCSL | Consumer Price Index |
| CPILFESL | Core Consumer Price Index |
| UNRATE | Unemployment Rate |
| PAYEMS | Total Nonfarm Payrolls |
| DGS10 | 10-Year Treasury Yield |
| DGS2 | 2-Year Treasury Yield |
| DGS3MO | 3-Month Treasury Yield |
| VIXCLS | CBOE Volatility Index |
| INDPRO | Industrial Production |
| UMCSENT | Consumer Sentiment |
| M2SL | M2 Money Stock |
| USREC | NBER Recession Indicator |
| NFCI | National Financial Conditions Index |
| BAMLH0A0HYM2 | ICE BofA US High Yield Index Option-Adjusted Spread |

Each FRED series contains ten associated fields, including:

- Value
- Observation_Date
- Vintage_Date
- First_Numeric_Vintage_Date
- Available_From_Date
- Calendar_Days_Since_Observation
- Calendar_Days_Since_Availability
- Is_Revised_Vintage
- Snapshot_Status
- Predictive_Eligibility

### 2.3 Treasury Economic Features

The 21 Treasury-related columns include:

- TGA closing balance.
- Total deposits and withdrawals.
- Net TGA flow.
- Daily and percentage changes.
- Five-session and twenty-session changes.
- Rolling deposit and withdrawal measurements.
- Publication date.
- Following business day.
- Availability date.
- Calendar and trading-session availability ages.

These features were analyzed using their existing integrated values.

---

## 3. Analysis Workflow and Results

### 3.1 Feature Classification and Coverage Audit

**Output files:**

- `summaries/economic_feature_classification.csv`
- `summaries/economic_feature_coverage_summary.csv`

The classification and coverage analysis documented the economic feature structure and availability across the 1,254 trading sessions.

Key coverage observations:

- Most FRED series had coverage above 96%.
- VIXCLS had 99.92% coverage.
- DFF and the Treasury yield series had approximately 99.84% coverage.
- BAMLH0A0HYM2 had 749 available observations, corresponding to approximately 59.73% coverage.
- Treasury core features had approximately 92.34% coverage.

The classification output contained 36 records, while the numeric coverage summary contained 31 features.

**Result:** PASS — 6/6 checks.

### 3.2 Missingness and Availability Diagnostics

**Outputs:**

- `diagnostics/economic_fred_missingness_diagnostics.csv`
- `diagnostics/economic_fred_missing_date_intervals.csv`
- `diagnostics/economic_treasury_missingness_diagnostics.csv`
- `diagnostics/economic_treasury_missing_date_intervals.csv`
- `diagnostics/economic_baml_missingness_status_summary.csv`

The analysis distinguished missing observations from unavailable historical information.

#### FRED findings

All identified FRED missingness was associated with `NO_VALUE_AVAILABLE`.

The missing observations were concentrated at the beginning of the analysis period rather than appearing as internal or trailing gaps.

Notable cases included:

- CPIAUCSL and CPILFESL: 30 initial missing sessions.
- UNRATE and PAYEMS: 27 initial missing sessions.
- INDPRO: 32 initial missing sessions.
- M2SL: 38 initial missing sessions.
- BAMLH0A0HYM2: 505 initial missing sessions.

BAMLH0A0HYM2 first appeared in the initial-release dataset on December 5, 2023. Its earlier vintage-related observation was not used to fill the initial-release gap.

#### Treasury findings

The core Treasury features contained 1,158 available sessions and 96 missing sessions.

The missing period was concentrated at the beginning of the dataset, with the first available Treasury observations appearing on April 20, 2022.

No imputation or artificial backfilling was performed.

**Result:** PASS — 6/6 checks.

### 3.3 Data Freshness and Temporal Availability

The freshness analysis examined two distinct concepts:

1. Observation age: the age of the economic reference period.
2. Availability age: the time elapsed since the information became available.

These measures are not interchangeable.

Monthly economic observations may remain repeated across several daily trading sessions because the latest available observation is carried forward until a newer release becomes available.

Selected findings:

| Series | Observation Age Median | Availability Age Median |
|---|---:|---:|
| DFF | 2 days | 0 days |
| CPIAUCSL | 58 days | 14 days |
| UNRATE | 52 days | 14 days |
| DGS10 | 2 days | 0 days |
| VIXCLS | 1 day | 0 days |
| INDPRO | 62 days | 14 days |
| UMCSENT | 42 days | 14 days |
| M2SL | 70 days | 14 days |
| NFCI | 10 days | 4 days |
| BAMLH0A0HYM2 | 1 day | 0 days |

Treasury freshness was also examined using calendar-day and trading-session age.

No negative age observations or future availability violations were identified.

The independent temporal review passed 9/9 checks.

**Result:** PASS.

### 3.4 Economic Descriptive Statistics

**Output:**

`summaries/economic_descriptive_statistics.csv`

Descriptive statistics were generated for all 31 numeric economic value features.

The analysis included:

- Observation counts.
- Missing values.
- Coverage percentages.
- Mean and median.
- Standard deviation.
- Minimum and maximum.
- Percentiles.
- Skewness.
- Excess kurtosis.
- Unique values.
- Zero and negative value counts.

The output contained 31 feature records and 589 statistical cells.

The only undefined skewness and excess kurtosis values were associated with USREC, which was constant over the analyzed period.

The output was independently revalidated after an initial formatting/type-validation issue.

**Result:** PASS — 8/8 checks.

### 3.5 Distribution Analysis

**Output:**

`distributions/economic_distribution_analysis.csv`

**Visual outputs:**

31 feature distribution plots.

The analysis examined:

- Central tendency.
- Dispersion.
- Percentile ranges.
- Interquartile ranges.
- IQR-based outliers.
- Values outside the 1st and 99th percentiles.
- Skewness and excess kurtosis.

Important findings included:

- VIXCLS exhibited positive skewness and excess kurtosis.
- BAMLH0A0HYM2 also showed positive skewness and heavy-tailed behavior.
- Several Treasury percentage-change features displayed particularly large skewness and kurtosis.

For example:

| Feature | Skewness | Excess Kurtosis |
|---|---:|---:|
| TGA_Change_20D_Pct | 10.1405 | 130.6046 |
| TGA_Change_5D_Pct | 5.8339 | 51.7125 |
| TGA_Pct_Change | 8.4606 | 158.7146 |

These statistics identify distributional characteristics requiring further investigation. They do not independently establish data errors.

Plots used the 1st–99th percentile range for visual readability where appropriate. Statistical calculations retained the underlying observations.

No observations were removed.

**Result:** PASS — 8/8 checks.

### 3.6 Time-Series Analysis

**Output:**

`time_series/economic_time_series_summary.csv`

**Visual outputs:**

31 economic time-series plots.

The analysis documented:

- First and last available dates.
- First and last values.
- Minimum and maximum values and their dates.
- Mean and median.
- Standard deviation.
- Number of unique observations.

Selected findings:

- DFF reached a maximum of 5.33 and its latest value was 3.88.
- DGS10 reached a maximum of 5.31 and its latest value was 4.85.
- DGS2 reached a maximum of 5.19 and its latest value was 4.61.
- DGS3MO reached a maximum of 5.63 and its latest value was 4.34.
- VIXCLS reached a maximum of 52.33 on April 9, 2025.
- NFCI reached a minimum of -0.6668 on February 27, 2025.
- UMCSENT reached a minimum of 44.8 on May 26, 2026.
- M2SL reached a maximum of 23,532.8 on November 25, 2026.

Treasury rolling features began later than the core Treasury features because they require sufficient historical observations.

Large percentage-change values were documented without automatically treating them as errors.

**Result:** PASS — 8/8 checks.

### 3.7 Correlation Analysis

**Outputs:**

- `correlations/economic_pearson_correlation.csv`
- `correlations/economic_spearman_correlation.csv`
- `correlations/economic_pairwise_observation_counts.csv`
- `correlations/economic_correlation_pairs.csv`
- `correlations/economic_correlation_source_summary.csv`

The analysis examined 31 economic features, producing 465 unique feature pairs.

Both Pearson and Spearman correlations were calculated using pairwise available observations, with a minimum of 30 observations per pair.

#### Strong positive relationships

| Feature Pair | Pearson Correlation | Spearman Correlation |
|---|---:|---:|
| CPIAUCSL – CPILFESL | 0.9945 | 0.9996 |
| DFF – DGS3MO | 0.9890 | 0.9654 |
| Treasury deposits and withdrawals, 20-day | 0.9661 | 0.9511 |

#### Strong negative relationships

Selected Pearson relationships included:

- NFCI versus Deposits_20D: -0.8393.
- NFCI versus Withdrawals_20D: -0.8388.
- UMCSENT versus M2SL: -0.7754.
- UNRATE versus NFCI: -0.7181.
- PAYEMS versus NFCI: -0.6605.

#### Derived-feature relationships

Several Treasury features exhibited perfect correlations:

- TGA_Change_5D and Net_TGA_Flow_5D.
- TGA_Change_20D and Net_TGA_Flow_20D.
- Net_TGA_Flow and TGA_Daily_Change.

These relationships are consistent with formula-derived or algebraically related features and should not be interpreted as independent economic discoveries.

#### Correlation by source

| Source Group | Total Pairs | Valid Pairs | Mean Absolute Pearson Correlation |
|---|---:|---:|---:|
| FRED–FRED | 105 | 91 | 0.4383 |
| FRED–Treasury | 240 | 224 | 0.1727 |
| Treasury–Treasury | 120 | 120 | 0.2542 |

The correlation matrices were also regenerated as enhanced heatmaps to improve readability.

**Result:** PASS — 8/8 checks.

---

## 4. Additional Diagnostic Visualizations

Six diagnostic visualizations were available in the final output inventory:

1. FRED missingness heatmap.
2. Treasury missingness heatmap.
3. Economic feature coverage.
4. FRED observation age versus availability age.
5. Treasury availability age.
6. Economic distribution comparison.

The robust-scaled distribution comparison excluded USREC because its IQR was zero. This was a visualization-specific exclusion only.

USREC remained in the underlying dataset and descriptive analysis.

All six diagnostic plots were successfully generated and validated.

---

## 5. Final Validation

The final validation was executed after all additional diagnostic visualizations had been generated.

**Output:**

`diagnostics/economic_eda_final_validation.csv`

| Validation Category | Result |
|---|---:|
| Required analytical CSV files | PASS |
| Dataset structure | PASS |
| CSV row counts | PASS |
| Correlation matrix dimensions | PASS |
| Correlation coefficient ranges | PASS |
| Distribution plots | PASS |
| Time-series plots | PASS |
| Correlation heatmaps | PASS |
| Diagnostic plots | PASS |

### Final Validation Results

| Metric | Result |
|---|---:|
| Total checks | 51 |
| Passed checks | 51 |
| Failed checks | 0 |
| Final status | PASS |

All required analytical outputs and diagnostic visualizations were present.

No source data was modified.

---

## 6. Methodological Limitations and Considerations

The following limitations must remain documented for subsequent stages:

1. **Availability and point-in-time integrity:** Economic values must continue to be aligned using their actual availability information, not merely their observation dates.

2. **Repeated observations:** Monthly and lower-frequency economic series are repeated across daily sessions. These repeated values must not be interpreted as independent daily releases.

3. **Missing values:** Initial missing periods were preserved. No imputation was performed during EDA.

4. **USREC:** The NBER recession indicator is retrospective and must remain excluded from predictive features.

5. **Distributional extremes:** Large values, skewness, and outliers require further investigation but are not automatic grounds for deletion.

6. **Correlation interpretation:** Correlations were calculated using levels. Common trends, repeated observations, and formula-derived features may influence the results.

7. **Causality:** Correlation does not establish causality or predictive value.

8. **Feature engineering:** Stationarity, transformations, differences, lags, and redundancy reduction were not performed in this stage.

9. **Predictive execution timing:** Any future trading signal must respect the information availability timeline and execution constraints.

---

## 7. Output Inventory

All outputs are stored under:

`data/processed/eda/economic/`

| Directory | Contents |
|---|---|
| `summaries/` | Feature classification, coverage, descriptive statistics |
| `diagnostics/` | Missingness, freshness, temporal diagnostics, final validation |
| `distributions/` | Distribution analysis |
| `time_series/` | Time-series summaries |
| `correlations/` | Pearson, Spearman, pairwise counts, and pair summaries |
| `plots/` | Distribution, time-series, and correlation visualizations |
| `plots/diagnostic/` | Additional diagnostic visualizations |
| `reports/` | Stage documentation |

The final validation record is:

`data/processed/eda/economic/diagnostics/economic_eda_final_validation.csv`

---

## 8. Final Stage Decision

**Stage 04 — Economic Exploratory Data Analysis**

**Status: APPROVED — COMPLETE**

The stage completed its analytical objectives, generated the required outputs, passed all 51 final validation checks, and preserved the integrity of the underlying source data.

The economic dataset is now documented and ready for the subsequent Cross-Asset EDA stage.

No predictive features, model inputs, or trading decisions were finalized during this stage.

**Next Stage:** Stage 05 — Cross-Asset Exploratory Data Analysis.
