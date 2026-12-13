# Stage 12.3 — Liquidity & Trading Activity Feature Engineering

## 1. Stage Overview

**Stage:** 12.3 — Liquidity & Trading Activity  
**Status:** APPROVED  
**Project:** US Quantitative Trading & Machine Learning  
**Production Notebook:** `notebook/12_feature_engineering/03_liquidity_trading_activity_production.ipynb`

**Input Dataset:**
`data/processed/integration/stock_market_economic/stock_market_economic_daily.parquet`

**Output Directory:**
`data/processed/feature_engineering/liquidity_trading_activity/`

This stage introduces ten liquidity and trading-activity features designed to measure trading volume, dollar trading activity, relative trading intensity, and price-impact-based illiquidity.

The implementation follows the project's established production principles:

- Streaming data processing.
- Per-symbol chronological calculations.
- No future information leakage.
- Preservation of all original observations.
- No modification of source data.
- No arbitrary imputation of missing feature values.
- Incremental Parquet output and JSON audit generation.

The stage was explicitly approved after successful production execution and validation.

---

## 2. Input Dataset

The integrated input dataset contains:

| Property | Value |
|---|---:|
| Total rows | 5,798,033 |
| Total columns | 315 |
| Unique symbols | 5,437 |
| Trading sessions | 1,254 |
| Required input columns | 5 |

Required columns:

- `Date`
- `Original_Symbol`
- `Close`
- `Adj Close`
- `Volume`

### 2.1 Streaming Preflight

Before production processing, the dataset was scanned to verify its ordering and structure.

Results:

| Check | Result |
|---|---|
| Rows scanned | 5,798,033 |
| Contiguous symbol groups | 5,437 |
| Symbol groups contiguous | PASS |
| Dates chronological within symbols | PASS |

The preflight confirmed that each symbol's observations were grouped contiguously and chronologically.

This allowed the processing pipeline to maintain the complete history of the current symbol without loading the entire dataset into memory.

---

## 3. Feature Engineering Methodology

Ten features were generated across four categories.

### 3.1 Average Trading Volume

Generated features:

- `Average_Volume_5D`
- `Average_Volume_20D`
- `Average_Volume_63D`

These features represent the rolling arithmetic mean of daily trading volume.

For a window of length \(w\):

\[
AverageVolume_t^{(w)}
=
\frac{1}{w}
\sum_{i=0}^{w-1} Volume_{t-i}
\]

Windows:

- 5 trading sessions.
- 20 trading sessions.
- 63 trading sessions.

A complete valid rolling window is required.

Volume observations must be finite and non-negative.

### 3.2 Average Dollar Trading Volume

Generated features:

- `Average_Dollar_Volume_5D`
- `Average_Dollar_Volume_20D`
- `Average_Dollar_Volume_63D`

Daily dollar volume is defined as:

\[
DollarVolume_t = Close_t \times Volume_t
\]

The rolling average is:

\[
AverageDollarVolume_t^{(w)}
=
\frac{1}{w}
\sum_{i=0}^{w-1} DollarVolume_{t-i}
\]

The implementation uses:

- `Close` for price.
- `Volume` for trading volume.
- Complete rolling windows.

The dollar-volume calculation requires a finite, strictly positive Close price and valid non-negative Volume.

### 3.3 Relative Volume

Generated features:

- `Relative_Volume_20D`
- `Relative_Volume_63D`

Relative volume measures current trading activity compared with the average trading volume of previous sessions.

\[
RelativeVolume_t^{(w)}
=
\frac{Volume_t}
{AverageVolume_{t-1}^{(w)}}
\]

The denominator uses the preceding \(w\) sessions and explicitly excludes the current session.

This design avoids including the current observation in its own comparison baseline.

Consequently:

- The feature is backward-looking.
- No future observations are used.
- A complete prior-session window is required.
- The previous average must be strictly positive.

### 3.4 Amihud Illiquidity

Generated features:

- `Amihud_Illiquidity_20D`
- `Amihud_Illiquidity_63D`

The Amihud measure estimates price impact relative to dollar trading activity.

Daily return is calculated using Adjusted Close:

\[
Return_t =
\frac{AdjClose_t}{AdjClose_{t-1}} - 1
\]

Daily Amihud observation:

\[
Amihud_t =
\frac{|Return_t|}
{Close_t \times Volume_t}
\]

Rolling Amihud feature:

\[
Amihud_t^{(w)}
=
\frac{1}{w}
\sum_{i=0}^{w-1} Amihud_{t-i}
\]

The implementation uses:

- Adjusted Close for daily return calculation.
- Close multiplied by Volume for dollar trading volume.
- Absolute daily returns.
- Complete rolling windows.
- Raw, unscaled Amihud values.

The resulting feature represents the average absolute price movement per unit of dollar trading activity.

---

## 4. Data Validity and Missing-Value Policy

The following validity conditions were applied:

| Variable | Validity Requirement |
|---|---|
| Volume | Finite and non-negative |
| Close | Finite and strictly positive |
| Adjusted Close | Finite and strictly positive |
| Dollar Volume | Finite and strictly positive |
| Relative Volume denominator | Finite and strictly positive |

### 4.1 Missing Values

Rolling calculations require complete valid windows.

Therefore, unavailable feature values remain `NaN`.

Missing values may result from:

- Rolling-window warm-up periods.
- Insufficient historical observations.
- Invalid source values.
- Zero or unavailable dollar volume.
- Missing or invalid prior Adjusted Close.
- Non-positive relative-volume denominators.

No arbitrary imputation was performed.

### 4.2 Infinite Values

A final safeguard replaces positive and negative infinity in derived features with `NaN`.

The final output validation confirmed zero infinite values across all ten features.

### 4.3 Source Data Preservation

The original source columns and observations were preserved.

No source rows were removed, and no original source values were modified.

---

## 5. Temporal Integrity and Leakage Prevention

All calculations were performed independently for each stock symbol.

The implementation follows these rules:

1. Each symbol is processed chronologically.
2. Rolling windows represent observed trading sessions rather than calendar days.
3. Rolling calculations use trailing observations.
4. Relative Volume uses previous sessions only.
5. No future observations are incorporated.
6. All original rows remain in the output.

These rules preserve the temporal integrity required for subsequent quantitative modeling.

---

## 6. Production Processing Architecture

The production pipeline uses streaming processing to control memory consumption.

### 6.1 Input Reading

The input Parquet dataset is read incrementally using:

`ParquetFile.iter_batches`

Configured read batch size:

`READ_BATCH_SIZE = 10,000`

The entire integrated dataset is never loaded into one DataFrame.

### 6.2 Symbol Buffering

Because symbol groups were confirmed contiguous, the pipeline maintains a buffer for the current symbol.

If a symbol extends across multiple input batches, its observations are accumulated until the complete symbol history is available.

Features are calculated only after the symbol's history has been assembled.

### 6.3 Incremental Output

Completed symbols are accumulated in bounded output groups.

Configured output size:

`OUTPUT_STOCK_BATCH_SIZE = 200`

Every 200 completed symbols, the pipeline:

- Writes the accumulated output to Parquet.
- Saves corresponding audit records to JSON.
- Releases intermediate objects.
- Invokes garbage collection.

The final remaining symbols are written as the last output batch.

### 6.4 Memory Management

The implementation avoids retaining the entire dataset or all completed symbols in memory.

Memory usage is controlled through:

- Incremental input reading.
- Current-symbol buffering.
- Bounded output accumulation.
- Incremental Parquet writing.
- Incremental audit persistence.
- Explicit object cleanup and garbage collection.

**Memory consideration:** The complete history of the current symbol remains buffered until processing is complete. This stage does not impose a hard maximum buffer size for an individual symbol.

---

## 7. Production Results

The production execution completed successfully.

| Metric | Result |
|---|---:|
| Input rows read | 5,798,033 |
| Output rows written | 5,798,033 |
| Symbols processed | 5,437 |
| Output Parquet batches | 28 |
| Audit JSON files | 28 |
| Original columns | 315 |
| New feature columns | 10 |
| Total output columns | 325 |
| Processing status | COMPLETED |

All 5,437 symbols were processed.

The output row count exactly matches the input row count.

---

## 8. Validation Results

### 8.1 Output Structure Validation

**Result: PASS**

- 28 Parquet output files found.
- 28 audit JSON files found.
- 5,798,033 output rows.
- 5,437 unique symbols.
- Input and output row counts match.

### 8.2 Feature Value Validation

**Result: PASS**

All ten generated features were scanned across the output.

No positive or negative infinity values were detected.

#### Feature NaN Counts

| Feature | NaN Count |
|---|---:|
| Average_Volume_5D | 21,745 |
| Average_Volume_20D | 103,157 |
| Average_Volume_63D | 335,254 |
| Average_Dollar_Volume_5D | 232,281 |
| Average_Dollar_Volume_20D | 403,538 |
| Average_Dollar_Volume_63D | 704,978 |
| Relative_Volume_20D | 128,042 |
| Relative_Volume_63D | 351,960 |
| Amihud_Illiquidity_20D | 410,361 |
| Amihud_Illiquidity_63D | 711,392 |

These values were retained as missing rather than imputed.

Their presence is consistent with rolling-window requirements and feature-specific validity conditions.

#### Infinity Validation

All ten features contained:

\[
InfinityCount = 0
\]

### 8.3 Source Schema Preservation

**Result: PASS**

The output schema was checked against the original input schema.

Results:

- All 315 original columns preserved.
- Original column order preserved.
- Original source data types preserved.
- Exactly ten new feature columns appended.
- Total output columns: 325.
- All 28 Parquet batches have consistent schemas.

### 8.4 Audit Reconciliation

**Result: PASS**

The audit records cover all 5,437 unique symbols.

For every feature:

- Audit NaN counts match the independent output scan.
- Audit infinity counts match the independent output scan.

This confirms consistency between the persisted audit records and the generated output.

### 8.5 Independent Mathematical Reconciliation

**Result: PASS — 10/10 features**

An independent mathematical reconciliation was conducted using symbol:

`AACG`

Sample size:

`1,254 rows`

The ten stored features were compared against independently recalculated values using the original source observations.

Comparison tolerances:

- Relative tolerance: `1e-10`
- Absolute tolerance: `1e-12`
- Matching NaN positions accepted.

All ten features passed:

1. `Average_Volume_5D`
2. `Average_Volume_20D`
3. `Average_Volume_63D`
4. `Average_Dollar_Volume_5D`
5. `Average_Dollar_Volume_20D`
6. `Average_Dollar_Volume_63D`
7. `Relative_Volume_20D`
8. `Relative_Volume_63D`
9. `Amihud_Illiquidity_20D`
10. `Amihud_Illiquidity_63D`

**Validation scope limitation:**

Independent mathematical reconciliation was performed on AACG only, not on all 5,437 symbols.

The full dataset was covered by structural, row-count, symbol-count, schema, infinity, and audit reconciliation checks.

---

## 9. Output Artifacts

Production output directory:

`data/processed/feature_engineering/liquidity_trading_activity/`

Expected generated structure:

```text
liquidity_trading_activity/
│
├── stage_config.json
├── processing_summary.json
│
├── parquet/
│   ├── liquidity_features_001.parquet
│   ├── liquidity_features_002.parquet
│   ├── ...
│   └── liquidity_features_028.parquet
│
└── audit/
    ├── liquidity_audit_001.json
    ├── liquidity_audit_002.json
    ├── ...
    └── liquidity_audit_028.json
```

The Parquet files contain the original 315 columns plus ten engineered features.

The JSON audit files record per-symbol row counts and feature-level NaN and infinity counts.

---

## 10. Limitations and Downstream Considerations

The following considerations should be retained for subsequent stages:

1. Amihud values are stored in raw, unscaled form.
2. Rolling-window NaN values must not be interpreted as zero.
3. Relative Volume uses a prior-session baseline and requires a complete historical window.
4. Invalid source observations are not automatically repaired.
5. Independent mathematical reconciliation covered one symbol only.
6. Downstream modeling should distinguish genuine zero values from unavailable observations.
7. These features are liquidity-related measurements and do not independently establish execution capacity or transaction-cost estimates.

---

## 11. Final Stage Decision

**Stage 12.3 — Liquidity & Trading Activity Feature Engineering: APPROVED**

The production pipeline successfully processed all 5,437 symbols and preserved all 5,798,033 input rows.

The stage passed:

- Streaming preflight.
- Output structure validation.
- Row and symbol preservation.
- Feature infinity checks.
- Source schema preservation.
- Audit reconciliation.
- Independent mathematical reconciliation for all ten features on AACG.

The project owner explicitly approved the stage and authorized its documentation.

**Final Status: APPROVED & DOCUMENTED**
