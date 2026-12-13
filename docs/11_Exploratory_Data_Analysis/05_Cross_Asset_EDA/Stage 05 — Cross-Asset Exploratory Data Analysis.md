# Stage 05 — Cross-Asset Exploratory Data Analysis
**Status: APPROVED — COMPLETE**

## 1. Objective

The objective of this stage was to investigate historical relationships between individual US stocks, market and sector ETFs, and economic indicators.

The analysis focused on:

- Individual stock returns versus market and sector ETF returns.
- Relationships between daily economic-feature changes and subsequent ETF returns.
- Directional differences following positive and negative economic-feature changes.
- Robustness of directional comparisons using alternative statistical measures.
- Temporal alignment and data availability considerations.

This stage is exploratory and descriptive. It does not perform predictive model training, portfolio construction, strategy optimization, or trading execution.

## 2. Input Dataset

The primary source was the approved integrated dataset:

`data/processed/integration/stock_market_economic/stock_market_economic_daily.parquet`

| Attribute | Value |
|---|---:|
| Rows | 5,798,033 |
| Columns | 315 |
| Row groups | 95 |
| File size | Approximately 0.303 GB |
| Trading sessions | 1,254 |
| Stock symbols with observations | 5,437 |
| Candidate universe | 5,445 |
| Market and sector ETFs | 15 |
| Economic features | 171 |

The integrated dataset contains individual stock prices, ETF data, FRED historical economic information, and Treasury-derived features.

The eight universe symbols without usable historical observations remained documented in the upstream data-quality records.

## 3. Methodology

### 3.1 Source Ordering and Processing

The source dataset was inspected before processing.

The full ordering validation covered all 5,798,033 rows and established:

- 5,437 distinct stock-symbol groups.
- Zero symbol reappearances.
- Zero within-symbol date-ordering violations.
- Zero duplicate symbol-date keys.
- Zero null symbols or dates.
- Two global alphabetical-order transitions that did not follow strict alphabetical ordering.

The two alphabetical-order exceptions did not prevent symbol-by-symbol streaming because individual symbol groups remained contiguous and internally chronological.

### 3.2 Individual Stock Daily Returns

Daily returns were calculated from adjusted closing prices.

For each stock:

- Simple return: `(P_t / P_(t-1)) - 1`
- Log return: `ln(P_t / P_(t-1))`

A return was considered valid only when both adjusted closing prices were finite and positive and the observations represented adjacent approved SPY trading sessions.

No missing prices were imputed.

Output:

`data/processed/eda/cross_asset/time_series/stock_daily_returns.parquet`

Key results:

| Metric | Result |
|---|---:|
| Rows processed | 5,798,033 |
| Rows generated | 5,798,033 |
| Symbols | 5,437 |
| Valid daily returns | 5,790,354 |
| Invalid price transitions | 2,227 |
| Non-adjacent session transitions | 15 |
| Out-of-calendar observations | 0 |

Independent reconciliation against 11 representative symbols passed all 5 checks.

### 3.3 ETF Daily Returns

Daily adjusted-price returns were calculated for all 15 market and sector ETFs.

Output:

`data/processed/eda/cross_asset/time_series/etf_daily_returns.parquet`

Results:

- 1,254 trading sessions.
- 15 ETFs.
- 1,253 valid daily returns per ETF.
- Zero missing calendar dates.
- Zero out-of-calendar dates.
- 86,951,685 repeated ETF-value comparisons with zero mismatches.

Independent ETF return reconciliation passed 19/19 checks.

### 3.4 Economic Daily Features

A daily economic-feature table was constructed using the integrated source.

Output:

`data/processed/eda/cross_asset/time_series/economic_daily_features.parquet`

| Attribute | Value |
|---|---:|
| Trading sessions | 1,254 |
| Columns | 172 |
| FRED value features | 15 |
| Treasury value features | 16 |
| Total economic value features | 31 |
| Predictive feature candidates | 30 |

USREC was retained as a reference indicator and excluded from predictive-feature comparisons.

Economic feature reconciliation passed 8/8 checks, covering all 171 economic columns and their missingness patterns.

No economic values were imputed. Point-in-time availability information was preserved, and no future-availability violations were detected.

### 3.5 Individual Stock versus ETF Correlations

Pearson and Spearman correlations were calculated using valid stock and ETF daily returns, rather than price levels.

Output:

`data/processed/eda/cross_asset/correlations/stock_etf_correlations.csv`

| Metric | Result |
|---|---:|
| Expected stock-ETF pairs | 81,555 |
| Generated pairs | 81,555 |
| Valid pairs | 81,165 |
| Insufficient-history pairs | 390 |
| Duplicate pairs | 0 |

The mean Pearson correlation across stocks was highest for IWM (0.3174) and lowest for XLE (0.1261).

The mean Spearman correlation was highest for IWM (0.3542) and lowest for XLE (0.1189).

Examples of strong positive relationships included XOM-XLE, COP-XLE, and CVX-XLE.

These correlations describe historical co-movement. They do not establish causality, cointegration, or a tradable relationship.

### 3.6 Economic Feature Change Events

The analysis identified changes in daily economic-feature values.

The event register contained:

| Metric | Result |
|---|---:|
| Total observed change events | 24,059 |
| FRED change events | 5,828 |
| Treasury change events | 18,231 |
| Eligible events | 24,038 |
| Excluded events | 21 |
| Predictive features | 30 |
| ETFs | 15 |

These records represent daily feature-value changes, not necessarily independent economic publications.

This distinction is particularly important for Treasury rolling and derived features, which may change across sessions without a new independent publication.

The event date represents the SPY session on which the daily snapshot value changed. Availability checks were applied to prevent using a feature before its recorded availability.

### 3.7 Economic Changes versus Next-Session ETF Returns

The analysis associated eligible economic-feature changes with ETF returns over the following SPY trading session.

Output:

`data/processed/eda/cross_asset/correlations/economic_event_next_session_etf_correlations.csv`

The analysis included:

- 30 predictive economic features.
- 15 ETFs.
- 450 feature-ETF combinations.
- 24,038 eligible change events.

All 450 combinations passed the structural status checks.

The results are descriptive associations. No statistical significance tests, multiple-comparison corrections, or causal identification procedures were performed.

### 3.8 Directional Economic Event Study

Economic-feature changes were divided into positive and negative directions.

| Metric | Result |
|---|---:|
| Eligible directional events | 24,038 |
| Positive changes | 12,218 |
| Negative changes | 11,820 |
| Directional summary records | 900 |
| Status OK | 870 |
| Low-sample records | 30 |

The comparison examined differences in mean next-session ETF returns conditional on the direction of the economic-feature change.

Examples of larger positive differences included:

- UNRATE–QQQ: +0.6748 percentage points.
- DFF–XLK: +0.6279 percentage points.
- UNRATE–XLK: +0.6112 percentage points.

Examples of larger negative differences included:

- M2SL–XLK: -1.2438 percentage points.
- M2SL–XLY: -1.2420 percentage points.
- UNRATE–XLE: -1.1270 percentage points.

These are historical sample differences, not estimates of causal economic effects or guaranteed future relationships.

### 3.9 Robustness and Sensitivity Analysis

Directional comparisons were evaluated using:

- Mean return difference.
- Median return difference.
- Trimmed mean return difference.
- Sign consistency across the three measures.
- Minimum sample-size conditions.

For the stricter minimum of 20 observations in each direction:

| Metric | Result |
|---|---:|
| Original comparisons | 450 |
| Comparisons meeting minimum-20 condition | 375 |
| Features represented | 25 |
| ETFs | 15 |

Sign consistency among the 375 eligible comparisons:

| Comparison | Consistent | Percentage |
|---|---:|---:|
| Mean vs Median | 293/375 | 78.13% |
| Mean vs Trimmed Mean | 329/375 | 87.73% |
| All three measures | 280/375 | 74.67% |

The results indicate that the directional sign was more consistent between the mean and trimmed mean than between the mean and median.

This is a robustness diagnostic, not evidence of statistical significance or predictive stability.

## 4. Visualization Suite

Seven visualizations were generated and technically validated.

| Visualization | Output |
|---|---|
| Stock-ETF Pearson correlation distribution | `stock_etf_pearson_correlation_distribution.png` |
| Stock-ETF Spearman correlation distribution | `stock_etf_spearman_correlation_distribution.png` |
| Economic event Pearson heatmap | `economic_event_next_session_pearson_heatmap.png` |
| Economic event Spearman heatmap | `economic_event_next_session_spearman_heatmap.png` |
| Positive-negative return difference heatmap | `economic_event_positive_negative_return_difference_heatmap.png` |
| Directional robustness heatmaps | `economic_event_directional_robustness_heatmaps.png` |
| Directional sign consistency heatmap | `economic_event_directional_sign_consistency_heatmap.png` |

All seven files passed existence, PNG signature, dimensions, and file-size validation.

The inventory is stored at:

`data/processed/eda/cross_asset/diagnostics/cross_asset_visualization_inventory.csv`

## 5. Final Validation

The analytical final review passed:

**61/61 checks — zero failures.**

The visualization inventory passed:

**6/6 checks — zero failures.**

The final review confirmed expected artifact availability, structural consistency, duplicate-key checks, audit readability, and cross-stage record counts.

It did not independently recalculate every underlying return or correlation analysis.

## 6. Important Limitations

1. Correlation does not imply causation or cointegration.
2. The economic-event analysis is descriptive and does not establish predictive power.
3. No p-values, confidence intervals, or multiple-testing corrections were calculated.
4. Some directional comparisons have relatively small sample sizes.
5. Daily date-level availability does not provide intraday release timestamps.
6. Treasury-derived rolling features can change daily and should not be interpreted as independent publication events.
7. Extreme individual-stock observations and previously documented data-quality exceptions were retained rather than silently removed.
8. The analysis does not constitute a backtest or trading strategy.
9. Any later predictive model must independently address feature timing, signal lagging, execution assumptions, and out-of-sample validation.

## 7. Reproducibility and Project Delivery

The stage outputs, notebooks, diagnostics, and plots are retained within the project directory.

The project does not need to distribute every intermediate dataset or generated image as part of its final presentation. A future user can reproduce the stage by obtaining the required source inputs and running the documented workflow in the appropriate environment.

The final delivery should preserve the scripts, notebooks, dependency information, methodology, and audit records needed to reproduce the results.

## 8. Final Status

**APPROVED — COMPLETE**

- Analytical final review: PASS (61/61).
- Visualization validation: PASS (6/6).
- Seven visualizations generated and validated.
- No source-data modifications.
- No predictive model or trading strategy claimed.
- Known limitations and exceptions documented.

Stage 05 — Cross-Asset Exploratory Data Analysis is formally approved and complete.
