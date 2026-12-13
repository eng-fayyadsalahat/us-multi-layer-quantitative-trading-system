# Stage 17.1 — Strategy 1 Target Engineering

**Strategy:** Strategy 1 — Sector Rotation  
**Stage Status:** COMPLETED & APPROVED  
**Primary Objective:** Engineer forward-looking individual-stock attractiveness targets for model training.

---

## 1. Executive Overview

Stage 17.1 established the target-engineering methodology for Strategy 1.

The strategy predicts the future attractiveness of individual stocks rather than directly predicting sector returns or sector ETF performance.

The resulting stock-level predictions will subsequently be aggregated to derive sector attractiveness. Therefore, sector attractiveness is an outcome of the individual-stock predictions, not an independently trained target in this stage.

Two cross-sectional attractiveness targets were engineered:

- 21-session forward investment attractiveness — primary target.
- 63-session forward investment attractiveness — secondary target.

Both targets use execution-aligned forward investment returns calculated from Adjusted Close prices.

The final target dataset was saved, reloaded, and successfully verified.

## 2. Strategy Design and Target Philosophy

### 2.1 Individual-Stock Prediction

The model is designed to estimate the attractiveness of each individual stock using information available at the prediction date.

The intended model inputs include:

- Individual-stock price and derived features.
- Sector and industry classifications.
- Market and economic features.
- Other approved stock-level features.

The model predicts stock attractiveness. Sector attractiveness is subsequently derived by aggregating the predictions of stocks belonging to each sector.

No independent sector prediction target was constructed.

### 2.2 Benchmark Exclusion

The benchmark is completely excluded from Stage 17.1.

It was not used in:

- Target construction.
- Forward-return calculations.
- Stock attractiveness ranking.
- Sector attractiveness aggregation.
- Target dataset columns.

Benchmark comparison is reserved for the later strategy-performance evaluation stage.

## 3. Source Data

### 3.1 Approved Source Dataset

Input:

`data/final_datasets/sector_rotation/sector_rotation_dataset.parquet`

Source characteristics:

| Property | Value |
|---|---:|
| Rows | 279,513 |
| Available Columns | 487 |
| Unique Stocks | 233 |
| Unique Dates | 1,254 |
| Date Range | 2021-12-01 to 2026-11-30 |

The target-engineering process used individual-stock observations and did not modify the approved source dataset.

### 3.2 Sector and Industry Mapping

Mapping source:

`data/processed/pit_strategy_universe/company_sector_map.parquet`

Mapping validation:

- 400 mapping records.
- 400 unique symbols.
- All 233 stock symbols matched successfully.
- No missing sector classifications.
- No missing industry classifications.

The strategy universe contains 233 stocks across 11 sectors.

Sector coverage:

| Sector | Stocks |
|---|---:|
| Technology | 57 |
| Financial Services | 41 |
| Industrials | 28 |
| Healthcare | 25 |
| Consumer Cyclical | 21 |
| Consumer Defensive | 12 |
| Communication Services | 12 |
| Utilities | 11 |
| Energy | 11 |
| Basic Materials | 8 |
| Real Estate | 7 |
| **Total** | **233** |

**Classification limitation:** The available sector and industry mapping represents current classifications rather than a fully historical point-in-time classification. This limitation should be considered when interpreting historical sector-level results.

## 4. Price Basis and Return Methodology

Two price fields were distinguished according to their intended purpose.

### 4.1 Close

`Close` represents the unadjusted closing price.

It is retained for price-movement analysis and price-return calculations.

### 4.2 Adjusted Close

`Adj Close` accounts for applicable corporate actions, including dividends and stock splits.

It is used for investment-return calculations and attractiveness target construction.

The distinction is:

| Purpose | Price Field |
|---|---|
| Price movement analysis | Close |
| Price return | Close |
| Investment return | Adj Close |
| Investment attractiveness | Adj Close |
| Target construction | Adj Close |

No Open prices were used in the return calculations.

Adjusted Close is the available historical investment-return basis in this dataset. Its historical values may reflect retrospective adjustment conventions; the dataset should not be described as a fully point-in-time adjusted-price history.

## 5. Execution-Aligned Forward Returns

The target methodology accounts for the fact that predictions are generated after the current trading session closes.

The timing convention is:

1. Observe information available after the close of session `t`.
2. Generate the stock attractiveness prediction.
3. Enter at the next trading session's closing price.
4. Exit at the closing price after the specified holding horizon.

For a horizon of `h` sessions:

\[
R_{i,t,h} =
\frac{AdjClose_{i,t+h+1}}
{AdjClose_{i,t+1}} - 1
\]

Where:

- \(i\) represents an individual stock.
- \(t\) represents the signal date.
- \(h\) is the holding-period horizon.
- Entry is at the next session's close.
- Exit is at the close after `h` holding-period intervals.

This convention avoids assuming execution at the same closing price used to generate the signal.

### 5.1 Session Continuity

The market calendar contained 1,254 sessions.

| Validation | Result |
|---|---:|
| Stocks Audited | 233 |
| Expected Active-Period Sessions | 279,513 |
| Observed Sessions | 279,513 |
| Missing Active-Period Sessions | 0 |
| Active-Period Continuity | 100% |

All 233 stocks had complete session continuity within their observed active histories.

Stocks with later listing or data-start dates were not treated as having missing observations before their first available date.

## 6. Forward Return Diagnostics

Execution-aligned returns were calculated using both Close and Adjusted Close.

### 6.1 Price Return — Close

| Horizon | Valid Observations | Mean | Median | Standard Deviation | Positive Returns |
|---|---:|---:|---:|---:|---:|
| 5D | 278,115 | 0.4410% | 0.2624% | 10.6057% | 52.50% |
| 21D | 274,387 | 1.8496% | 0.8689% | 16.1431% | 53.72% |
| 63D | 264,601 | 6.1993% | 2.4338% | 32.2201% | 56.24% |

### 6.2 Investment Return — Adjusted Close

| Horizon | Valid Observations | Mean | Median | Standard Deviation | Positive Returns |
|---|---:|---:|---:|---:|---:|
| 5D | 278,115 | 0.4738% | 0.3011% | 10.6028% | 52.88% |
| 21D | 274,387 | 1.9888% | 1.0340% | 16.1375% | 54.44% |
| 63D | 264,601 | 6.6305% | 2.9612% | 32.1968% | 57.62% |

The results confirm that the adjusted investment-return series differs from the unadjusted price-return series.

Adjusted Close was therefore selected as the basis for investment attractiveness targets.

## 7. Cross-Horizon Attractiveness Consistency

Daily cross-sectional attractiveness ranks were compared using Spearman rank correlation.

| Horizon Comparison | Mean Daily Spearman Correlation | Median |
|---|---:|---:|
| 5D vs. 21D | 0.4369 | 0.4476 |
| 5D vs. 63D | 0.2395 | 0.2489 |
| 21D vs. 63D | 0.5207 | 0.5448 |

The 21D and 63D horizons demonstrate stronger ranking consistency than comparisons involving the 5D horizon.

This supports using:

- 21D as the primary target.
- 63D as the secondary target.
- 5D as a diagnostic horizon rather than a primary model target.

## 8. Target Construction

### 8.1 Cross-Sectional Percentile Ranking

For each signal date, valid execution-aligned forward investment returns were ranked across the available stocks.

The resulting percentile ranks represent the relative attractiveness of each stock compared with the other stocks available on the same date.

The target values lie within:

\[
0 < Target \leq 1
\]

Higher values indicate stronger relative forward investment performance.

### 8.2 Primary Target — 21 Sessions

Column:

`Target_Stock_Attractiveness_21D`

Definition:

The cross-sectional percentile rank of each stock's 21-session execution-aligned forward investment return.

Validation:

| Metric | Result |
|---|---:|
| Valid Observations | 274,387 |
| Missing Observations | 5,126 |
| Minimum | 0.004292 |
| Maximum | 1.000000 |
| Mean | 0.502245 |
| Median | 0.502222 |
| Unique Values | 4,366 |
| Dates with Valid Targets | 1,232 |

**Role:** Primary model target.

### 8.3 Secondary Target — 63 Sessions

Column:

`Target_Stock_Attractiveness_63D`

Definition:

The cross-sectional percentile rank of each stock's 63-session execution-aligned forward investment return.

Validation:

| Metric | Result |
|---|---:|
| Valid Observations | 264,601 |
| Missing Observations | 14,912 |
| Minimum | 0.004292 |
| Maximum | 1.000000 |
| Mean | 0.502249 |
| Median | 0.502222 |
| Unique Values | 4,360 |
| Dates with Valid Targets | 1,190 |

**Role:** Secondary evaluation target.

Missing target values occur primarily where sufficient future sessions are unavailable. They are preserved as missing values rather than artificially imputed.

## 9. Extreme Return Analysis

Large forward returns and losses were investigated before finalizing the target methodology.

### 9.1 Extreme Observations

| Threshold | 21D | 63D |
|---|---:|---:|
| Returns above +50% | 3,290 | 12,278 |
| Returns above +100% | 613 | 3,759 |
| Returns below -50% | 285 | 1,885 |
| Returns below -70% | 12 | 253 |

Extreme observations were retained because large price movements can represent genuine company-specific or corporate-event behavior.

### 9.2 Ranking Robustness

Original daily cross-sectional ranks were compared with ranks obtained after clipping returns at each date's 1st and 99th percentiles.

Results:

- Mean and median Spearman correlations were approximately 0.999998.
- Mean and median Top-10 overlap were 100%.

The clipping exercise did not materially change the ranking results.

**Decision:** Preserve original adjusted forward returns without winsorization, clipping, or removing extreme-return observations solely because of their magnitude.

## 10. Stock-to-Sector Attractiveness Aggregation

Sector attractiveness is derived from the individual-stock attractiveness predictions.

No independent sector prediction target is created.

### 10.1 Aggregation Method

The selected aggregation method is the equal-weighted mean of available stock-level attractiveness scores within each sector.

\[
SectorScore_{s,t} =
\frac{1}{N_{s,t}}
\sum_{i \in s} StockScore_{i,t}
\]

Where:

- \(s\) is the sector.
- \(t\) is the prediction date.
- \(N_{s,t}\) is the number of available stocks in the sector.
- \(StockScore_{i,t}\) is the individual-stock attractiveness score.

This method gives each available stock equal influence within its sector and avoids mechanically favoring larger sectors because they contain more stocks.

### 10.2 Sector Coverage

| Metric | Result |
|---|---:|
| Sectors | 11 |
| Dates with Sector Coverage | 1,232 |
| Mean Total Stocks per Date | 222.72 |
| Minimum Total Stocks per Date | 213 |
| Maximum Total Stocks per Date | 233 |

All 11 sectors were represented on every date included in the sector aggregation diagnostics.

### 10.3 Mean vs. Median Aggregation

The ranking produced by mean aggregation was compared with the ranking produced by median aggregation.

| Metric | Result |
|---|---:|
| Dates Compared | 1,232 |
| Mean Spearman Correlation | 0.932002 |
| Median Spearman Correlation | 0.945455 |
| Minimum Correlation | 0.596812 |
| Maximum Correlation | 1.000000 |

The two approaches generally produced similar sector rankings, although differences occurred on some dates.

**Decision:** Use equal-weighted mean aggregation as the primary sector-scoring method. Median aggregation remains a diagnostic alternative.

## 11. Final Target Dataset

### 11.1 Output Location

`data/final_datasets/dataset_to_train/strategy_1_sector_rotation/`

### 11.2 Saved File

`strategy_1_target_dataset.parquet`

The saved dataset contains six columns:

| Column | Description |
|---|---|
| `Date` | Signal date |
| `Original_Symbol` | Individual stock identifier |
| `Sector` | Sector classification |
| `Industry` | Industry classification |
| `Target_Stock_Attractiveness_21D` | Primary target |
| `Target_Stock_Attractiveness_63D` | Secondary target |

The dataset contains target information and its required identifiers/classifications, not the complete model feature set.

### 11.3 Audit File

`strategy_1_target_dataset_audit.json`

The audit file records dataset metadata, target statistics, file size, and SHA256 information.

### 11.4 Final Dataset Statistics

| Property | Value |
|---|---:|
| Rows | 279,513 |
| Columns | 6 |
| Unique Stocks | 233 |
| Unique Dates | 1,254 |
| File Size | 995,268 bytes |
| Duplicate Date-Symbol Rows | 0 |

**SHA256:**

`42bd8dc2357f3462f9f6e69496a068fae3d86c7486fffc61222d0993f80fdd83`

## 12. Final Integrity Verification

The saved Parquet file was reloaded and compared with the in-memory target dataset.

All checks passed:

| Validation | Result |
|---|---|
| Parquet Readability | PASS |
| JSON Audit Readability | PASS |
| Shape Verification | PASS |
| Schema Verification | PASS |
| Exact Data Match | PASS |
| Duplicate Date-Symbol Check | PASS |
| Target Range Validation | PASS |
| SHA256 Verification | PASS |
| Benchmark Exclusion | PASS |

No source dataset was modified.

## 13. Important Considerations for Subsequent Model Training

The target dataset contains forward-looking labels. These labels must never be included as model input features.

Subsequent training and evaluation must respect chronological ordering.

Because the 21-session forward labels overlap across nearby signal dates, the training-validation-test design must apply an appropriate purge or embargo of at least 21 trading sessions at relevant boundaries.

If the 63-session target is used in a separate training or evaluation process, the corresponding boundary treatment must account for its 63-session forward horizon.

The feature set must contain only information available at the prediction date.

The approved target dataset must remain unchanged unless a formally approved revision is required.

## 14. Final Stage Status

Stage 17.1 — Strategy 1 Target Engineering is:

**COMPLETED & APPROVED**

The following work was completed:

- Individual-stock forward investment-return diagnostics.
- Execution-aligned return methodology.
- Close versus Adjusted Close assessment.
- Cross-horizon attractiveness analysis.
- Primary and secondary target construction.
- Extreme-return impact analysis.
- Stock-to-sector aggregation diagnostics.
- Final target dataset creation.
- Audit JSON creation.
- Saved-file integrity and SHA256 verification.

The target dataset is ready to be joined with the approved Strategy 1 feature dataset in the subsequent model-preparation stage.

---

**End of Stage 17.1 Detailed Report**
