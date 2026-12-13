# Stage 12.5 — Sector Features
## Detailed Technical Report

**Status:** APPROVED — COMPLETED  
**Stage:** 12.5  
**Project:** US Quantitative Trading & Machine Learning  
**Production Notebook:** `notebook/12_feature_engineering/05_sector_features_production.ipynb`

---

## 1. Objective

The objective of Stage 12.5 was to engineer sector-level market features using sector exchange-traded funds (ETFs) as proxies for the eleven major US equity market sectors.

The resulting features capture:

- Daily sector returns.
- Medium- and long-term sector momentum.
- Sector volatility and drawdown.
- Sector performance relative to the broad market.
- Relative sector strength compared with the market benchmark.

All features were calculated at the date level and subsequently attached to every stock observation belonging to the corresponding date.

The implementation preserved the original integrated dataset and all stock observations.

## 2. Input Data

**Source file:**

`data/processed/integration/stock_market_economic/stock_market_economic_daily.parquet`

| Attribute | Value |
|---|---:|
| Rows | 5,798,033 |
| Columns | 315 |
| Parquet row groups | 95 |
| Unique symbols | 5,437 |
| Unique dates | 1,254 |
| Date range | 2021-12-01 to 2026-11-30 |
| Source size | 325,247,355 bytes |

The integrated dataset contains the adjusted closing prices of the sector ETFs and SPY, repeated across stock observations for each trading date.

The production workflow extracted and validated unique date-level price series before calculating sector features.

## 3. Sector Universe

Eleven sector ETFs were used:

| ETF | Sector |
|---|---|
| XLK | Technology |
| XLF | Financials |
| XLE | Energy |
| XLV | Health Care |
| XLI | Industrials |
| XLY | Consumer Discretionary |
| XLP | Consumer Staples |
| XLU | Utilities |
| XLB | Materials |
| XLRE | Real Estate |
| XLC | Communication Services |

**Benchmark:** SPY

SPY was used as the broad-market benchmark for excess returns, relative momentum, and relative strength calculations.

No stock-to-sector classification or individual stock-sector assignment was required in this stage.

## 4. Source Price Validation

The source validation covered all 1,254 trading dates for SPY and the eleven sector ETFs.

Results:

- No missing adjusted closing prices.
- No non-finite prices.
- No non-positive prices.
- No conflicting prices across stock observations belonging to the same date.
- All twelve date-level price series contained exactly 1,254 observations.

The validated date-level price matrix had dimensions:

`1,254 dates × 12 price series`

This established a consistent basis for sector feature calculations.

## 5. Feature Engineering

Twelve features were calculated for each sector ETF.

With eleven sectors, the stage produced:

**11 × 12 = 132 new features.**

### 5.1 Daily Return

`<ETF>_Return_1D`

Calculated as the one-day percentage change in the sector ETF adjusted closing price:

\[
Return_{1D,t} = \frac{P_t}{P_{t-1}} - 1
\]

### 5.2 Momentum

`<ETF>_Momentum_5D`  
`<ETF>_Momentum_20D`  
`<ETF>_Momentum_63D`

Calculated as:

\[
Momentum_{nD,t} = \frac{P_t}{P_{t-n}} - 1
\]

Windows: 5, 20, and 63 trading days.

### 5.3 Volatility

`<ETF>_Volatility_20D`  
`<ETF>_Volatility_63D`

Calculated as rolling sample standard deviation of daily sector returns.

Configuration:

- `ddof = 1`
- Complete rolling windows required.
- Volatility was not annualized.
- Warm-up values remained NaN.

### 5.4 Drawdown

`<ETF>_Drawdown_20D`  
`<ETF>_Drawdown_63D`

Calculated using the trailing rolling maximum adjusted closing price:

\[
Drawdown_{nD,t} =
\frac{P_t}{\max(P_{t-n+1},...,P_t)} - 1
\]

Drawdown values are expected to be non-positive.

### 5.5 Excess Return

`<ETF>_Excess_Return_1D`

Calculated as:

\[
ExcessReturn_{1D,t}
=
SectorReturn_{1D,t} - SPYReturn_{1D,t}
\]

This measures the sector's daily return relative to the broad market.

### 5.6 Relative Momentum

`<ETF>_Relative_Momentum_20D`  
`<ETF>_Relative_Momentum_63D`

Calculated as:

\[
RelativeMomentum_{nD,t}
=
SectorMomentum_{nD,t} - SPYMomentum_{nD,t}
\]

This captures the difference between sector and market cumulative returns over the same lookback window.

### 5.7 Relative Strength

`<ETF>_Relative_Strength_20D`

Calculated as:

\[
RelativeStrength_{20D,t}
=
\frac{1 + SectorMomentum_{20D,t}}
{1 + SPYMomentum_{20D,t}} - 1
\]

This measures the sector's compounded performance relative to SPY.

It is intentionally different from the relative momentum feature, which uses a simple difference between cumulative returns.

Invalid or zero denominators are guarded against, and unavailable values remain NaN.

## 6. Feature Configuration and Calculation Policy

The production configuration used:

| Parameter | Configuration |
|---|---|
| Benchmark | SPY |
| Price field | Adjusted Close |
| Return window | 1 day |
| Momentum windows | 5, 20, 63 days |
| Volatility windows | 20, 63 days |
| Drawdown windows | 20, 63 days |
| Relative momentum windows | 20, 63 days |
| Volatility `ddof` | 1 |
| Annualized volatility | False |
| Preserve NaN | True |
| Prevent future leakage | True |

All calculations used historical observations only.

No future observations were used in rolling calculations, and no forward-looking information was introduced.

Warm-up NaN values were preserved rather than imputed.

## 7. Production Architecture

**Output directory:**

`data/processed/feature_engineering/sector_features/`

**Primary output:**

`sector_features.parquet`

The production workflow used a streaming architecture based on PyArrow Parquet batch iteration.

Key implementation characteristics:

1. The source dataset was processed incrementally using `ParquetFile.iter_batches()`.
2. Date-level sector features were calculated separately from stock-level observations.
3. A date lookup aligned the engineered features with each input batch.
4. All original source columns were preserved.
5. The 132 sector features were appended to each corresponding stock observation.
6. Output was written incrementally rather than materializing the entire integrated dataset in memory.
7. Batch-level JSON audit records were generated.
8. A production manifest and configuration file were saved.

### Production Artifacts

| Artifact | Description |
|---|---|
| `sector_features.parquet` | Final engineered dataset |
| `production_config.json` | Production parameters and configuration |
| `production_manifest.json` | Production metadata and integrity information |
| `batch_audits/` | Individual batch audit JSON files |

## 8. Production Results

| Metric | Result |
|---|---:|
| Output rows | 5,798,033 |
| Unique symbols | 5,437 |
| Unique dates | 1,254 |
| Original columns | 315 |
| New sector features | 132 |
| Final columns | 447 |
| Output batches | 58 |
| Batch audit files | 58 |
| Missing date rows | 0 |
| Output file size | 448,471,639 bytes |
| Runtime | 1.82 minutes |

All original rows were preserved.

The output schema contained the original 315 columns followed by the 132 sector features.

Original source column types were preserved, and the newly generated features used `float64`.

## 9. Validation and Quality Assurance

Validation was performed through independent checks across the production workflow.

### 9.1 Source and Configuration Validation

**Result: PASS**

- Source file availability and schema verified.
- Required ETF and SPY columns verified.
- All eleven sectors configured.
- Expected feature count confirmed at 132.

### 9.2 Price Source Consistency

**Result: PASS**

- All 1,254 dates validated.
- No missing, non-finite, or non-positive ETF/SPY prices.
- No date-level price conflicts across stock observations.

### 9.3 Independent Mathematical Reconciliation

**Result: PASS**

The 132 sector features were independently recalculated using a separate NumPy-based reference implementation.

| Metric | Result |
|---|---:|
| Features reconciled | 132 |
| Finite comparisons | 161,601 |
| Maximum absolute difference | 7.28583859910259e-17 |
| Tolerance | rtol=1e-10, atol=1e-12 |

All 132 features passed the independent reconciliation.

### 9.4 Semantic Validation

**Result: PASS**

The semantic checks verified:

- Excess return identities.
- Relative momentum identities.
- Relative strength calculations.
- Non-negative volatility.
- Non-positive drawdown.
- Valid return and relative-strength bounds.
- Expected warm-up NaN patterns.
- Absence of infinite values.

All eleven sectors passed the semantic checks.

### 9.5 Production Structural and Audit Validation

**Result: PASS**

All 58 output batches passed structural and audit checks.

Verified:

- Row counts.
- Schema and column ordering.
- Original data types.
- New feature data types.
- Batch numbering and status.
- Audit row totals.
- Manifest consistency.
- SHA256 checksum consistency.
- Absence of unexpected output files.

### 9.6 Full Independent Production Reconciliation

**Result: PASS**

Every output row and all 132 sector features were compared against the independently calculated date-level reference.

| Metric | Result |
|---|---:|
| Output rows checked | 5,798,033 |
| Features checked | 132 |
| Total values checked | 765,340,356 |
| Finite comparisons | 749,160,346 |
| Matching NaN values | 16,180,010 |
| Missing reference dates | 0 |
| Value mismatches | 0 |
| Maximum absolute difference | 0 |
| Maximum relative difference | 0 |

All 132 features matched the independent reference exactly.

### 9.7 Temporal Integrity

**Result: PASS**

- All 5,798,033 rows checked.
- 5,437 unique symbols.
- 1,254 unique dates.
- No null keys.
- No duplicate symbol-date pairs.
- No chronology violations.
- Source and output symbol coverage matched.
- Source and output date coverage matched.

### 9.8 Cross-Stock Daily Consistency

**Result: PASS**

Because sector features are calculated at the date level, every stock observation for the same date must contain identical sector feature values.

The final validation checked all:

\[
1,254 \times 132 = 165,528
\]

date-feature combinations.

Results:

- No dates without output rows.
- No mixed finite/NaN combinations.
- No inconsistent daily feature values across stocks.
- No infinite values.

This confirmed that date-level sector features were consistently propagated across all stock observations.

## 10. Data Integrity and Preservation

The implementation preserved:

- All 5,798,033 source rows.
- All 5,437 stock symbols.
- All 1,254 trading dates.
- All original 315 columns.
- Original source column ordering and data types.

No source rows were removed, and the original integrated dataset was not modified.

No arbitrary imputation was applied to sector features.

## 11. Output Integrity

**Output SHA256:**

`67974d59c731e824a43cdb21cd8de7707865dd4773461284e52977b90db29acf`

The output checksum matched the checksum recorded in the production manifest.

## 12. Final Assessment

Stage 12.5 successfully generated 132 sector-level features across eleven US equity sectors.

The production dataset contains 5,798,033 rows and 447 columns, with all original data preserved.

All production, mathematical, semantic, structural, temporal, and cross-stock consistency checks passed.

The full independent reconciliation reported zero value mismatches across 765,340,356 checked feature values.

**Final Status: APPROVED — COMPLETED**

Stage 12.5 is formally approved and ready to serve as an input to subsequent feature engineering stages.
