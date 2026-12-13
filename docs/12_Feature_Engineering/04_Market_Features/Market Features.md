# Stage 12.4 — Market Features
## Detailed Technical Report

**Project:** US Quantitative Trading & Machine Learning  
**Stage:** 12.4 — Market Features  
**Status:** APPROVED — COMPLETE  
**Benchmark:** SPY  
**Notebook:** `notebook/12_feature_engineering/04_market_features_production.ipynb`

---

## 1. Executive Overview

Stage 12.4 developed and integrated eight market-level features derived from the SPY adjusted closing price.

The features represent broad market returns, momentum, volatility, and drawdown. They provide market-condition information that can be aligned with individual stock observations for subsequent quantitative analysis and model development.

The production pipeline processed the complete integrated dataset using streaming Parquet operations.

All production, structural, audit, mathematical reconciliation, semantic, and final data-integrity validations passed.

The user formally approved this stage.

## 2. Input Dataset

**Source:**

`data/processed/integration/stock_market_economic/stock_market_economic_daily.parquet`

| Attribute | Value |
|---|---:|
| Total rows | 5,798,033 |
| Unique symbols | 5,437 |
| Unique trading dates | 1,254 |
| Original columns | 315 |
| Date range | 2021-12-01 to 2026-11-30 |
| Storage format | Parquet |

The source is a stock-level panel in which each trading date appears across multiple stock observations.

The SPY benchmark price is represented by:

`SPY_Adj_Close`

Because the same market price is repeated across stock rows for a given date, the benchmark series was extracted as a unique date-level dataset before calculating market features.

Source inspection confirmed that SPY prices were consistent across stock observations for every date.

## 3. Feature Scope

Eight market features were produced.

| Feature | Definition |
|---|---|
| `Market_Return_1D` | One-session SPY adjusted-price return |
| `Market_Momentum_5D` | Five-session SPY momentum |
| `Market_Momentum_20D` | Twenty-session SPY momentum |
| `Market_Momentum_63D` | Sixty-three-session SPY momentum |
| `Market_Volatility_20D` | Twenty-session rolling standard deviation of SPY daily returns |
| `Market_Volatility_63D` | Sixty-three-session rolling standard deviation of SPY daily returns |
| `Market_Drawdown_20D` | Current SPY price relative to its trailing twenty-session maximum |
| `Market_Drawdown_63D` | Current SPY price relative to its trailing sixty-three-session maximum |

### 3.1 Return

Daily market return:

`Market_Return_1D = (SPY_Adj_Close_t / SPY_Adj_Close_(t-1)) - 1`

### 3.2 Momentum

For a window of N trading sessions:

`Market_Momentum_ND = (SPY_Adj_Close_t / SPY_Adj_Close_(t-N)) - 1`

Windows: 5, 20, and 63 sessions.

### 3.3 Volatility

Rolling volatility is calculated as the sample standard deviation of daily SPY returns:

`Market_Volatility_ND = Rolling_Std(Return_1D, N)`

Configuration:

- Sample standard deviation (`ddof=1`).
- Complete rolling windows.
- Not annualized.

Windows: 20 and 63 sessions.

### 3.4 Drawdown

`Market_Drawdown_ND = (SPY_Adj_Close_t / Rolling_Max(SPY_Adj_Close, N)) - 1`

Windows: 20 and 63 sessions.

The rolling maximum includes the current observation and the preceding observations within the specified window.

## 4. Calculation and Data Handling

The following configuration was used:

| Parameter | Value |
|---|---|
| Benchmark | SPY |
| Price column | `SPY_Adj_Close` |
| Date column | `Date` |
| Symbol column | `Original_Symbol` |
| Momentum windows | 5, 20, 63 |
| Volatility windows | 20, 63 |
| Drawdown windows | 20, 63 |
| Volatility `ddof` | 1 |
| Annualized volatility | False |
| Preserve NaN | True |

Additional handling rules:

- Dates were sorted before calculation.
- Benchmark prices were required to be finite and strictly positive.
- Infinite feature values were converted to missing values.
- Warm-up NaNs were retained.
- No artificial imputation was applied.
- No original source columns were modified.
- All original stock observations were preserved.

The calculations use current and historical observations only. No future observations are required by the rolling feature definitions.

## 5. Production Architecture

Production notebook:

`notebook/12_feature_engineering/04_market_features_production.ipynb`

Output directory:

`data/processed/feature_engineering/market_features/`

The production pipeline used streaming Parquet processing.

| Parameter | Value |
|---|---:|
| Input batch size | 10,000 rows |
| Output symbol batch size | 200 |
| Total output batches | 28 |
| Total processed rows | 5,798,033 |
| Total processed symbols | 5,437 |
| Execution time | 1.84 minutes |

Complete symbol observations were buffered across input batch boundaries before output generation.

Market features were joined to stock observations using `Date`, preserving the original row order and stock-level panel structure.

### 5.1 Output Structure

The output contains:

- 28 Parquet batch files.
- 28 batch-level audit JSON files.
- One production manifest.
- The stage configuration JSON.

Total output schema:

**315 original columns + 8 market features = 323 columns.**

## 6. Validation Results

### 6.1 Production Preflight

Result: **PASS**

Confirmed:

- Integrated source exists.
- Stage configuration exists.
- 1,254 unique market dates are available.
- Eight expected features are defined.
- No unexpected production files existed before execution.

### 6.2 Streaming Production

Result: **COMPLETED**

| Metric | Result |
|---|---:|
| Input rows | 5,798,033 |
| Output rows | 5,798,033 |
| Symbols | 5,437 |
| Output batches | 28 |
| Input columns | 315 |
| Output columns | 323 |
| Runtime | 1.84 minutes |

No row loss occurred.

### 6.3 Structural and Audit Validation

Result: **PASS**

All 28 Parquet batches passed:

- Schema validation.
- Row-count reconciliation.
- Symbol-count reconciliation.
- SHA-256 checksum verification.
- Batch audit consistency.
- Manifest consistency.
- Output inventory validation.

No missing or unexpected output files were detected.

### 6.4 Independent Mathematical Reconciliation

Result: **PASS**

The SPY market features were independently recalculated from the original integrated source.

The independent reference was compared against every production row.

| Metric | Result |
|---|---:|
| Original source rows scanned | 5,798,033 |
| Unique SPY dates | 1,254 |
| Production rows verified | 5,798,033 |
| Feature comparisons | 46,384,264 |
| Maximum absolute difference | 0 |

All eight features matched the independent reference exactly.

| Feature | Maximum Absolute Difference |
|---|---:|
| Market_Return_1D | 0 |
| Market_Momentum_5D | 0 |
| Market_Momentum_20D | 0 |
| Market_Momentum_63D | 0 |
| Market_Volatility_20D | 0 |
| Market_Volatility_63D | 0 |
| Market_Drawdown_20D | 0 |
| Market_Drawdown_63D | 0 |

### 6.5 Semantic Validation

Result: **PASS**

All 28 batches passed semantic checks.

| Feature | NaN Count | Minimum | Maximum |
|---|---:|---:|---:|
| Market_Return_1D | 4,089 | -0.058543 | 0.105019 |
| Market_Momentum_5D | 20,454 | -0.114961 | 0.082843 |
| Market_Momentum_20D | 82,084 | -0.120376 | 0.157566 |
| Market_Momentum_63D | 260,033 | -0.174014 | 0.264240 |
| Market_Volatility_20D | 82,084 | 0.003417 | 0.034359 |
| Market_Volatility_63D | 260,033 | 0.005365 | 0.021454 |
| Market_Drawdown_20D | 77,967 | -0.137247 | 0.000000 |
| Market_Drawdown_63D | 255,876 | -0.205612 | 0.000000 |

Confirmed:

- No positive infinity.
- No negative infinity.
- Volatility values are non-negative.
- Drawdown values are non-positive.
- Warm-up NaNs are preserved.
- All feature rows are accounted for.

The missing values are expected from rolling-window initialization and the first daily-return observation. They were not imputed.

### 6.6 Final Data Integrity

Result: **PASS**

All 28 output batches passed:

- Original column data types preserved.
- New market feature columns use `float64`.
- No null `Date` or `Original_Symbol` keys.
- No duplicate `Symbol-Date` pairs.
- Chronological observations within each symbol.
- No symbol split across output batches.
- Global row count preserved.
- Global symbol count preserved.
- Global date count preserved.

Final dataset:

| Attribute | Value |
|---|---:|
| Rows | 5,798,033 |
| Symbols | 5,437 |
| Dates | 1,254 |
| Original columns | 315 |
| New features | 8 |
| Total columns | 323 |

## 7. Final Output

Production directory:

`data/processed/feature_engineering/market_features/`

Expected artifacts:

- `market_features_batch_001.parquet` through `market_features_batch_028.parquet`
- `market_features_batch_001_audit.json` through `market_features_batch_028_audit.json`
- `production_manifest.json`
- `stage_config.json`

## 8. Final Assessment

Stage 12.4 successfully generated and integrated eight SPY-based market features into the complete stock-level dataset.

All structural, numerical, semantic, audit, and data-integrity validations passed.

The independent reconciliation covered 46,384,264 feature values and reported zero numerical difference.

No original observations or source columns were removed or modified.

**Final Status: APPROVED — COMPLETE**

The stage is formally approved and ready for downstream feature-engineering work.
