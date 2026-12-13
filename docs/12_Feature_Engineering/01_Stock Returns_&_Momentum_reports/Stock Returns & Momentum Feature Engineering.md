# Stock Returns & Momentum Feature Engineering
## Detailed Technical Report

**Project stage:** 12.1 — Stock Returns & Momentum  
**Status:** FORMALLY APPROVED  
**Approval:** User-approved on 2026-12-06  
**Implementation status:** Completed  
**Validation status:** PASS

---

## 1. Executive Overview

This stage generated six stock-level return and momentum features from the adjusted closing price (`Adj Close`) in the integrated stock-market-economic dataset. Processing was performed incrementally by complete symbol histories and written to partitioned Parquet batch files.

The production run preserved every input row and all original input columns. It added six `float64` feature columns, resulting in 5,798,033 rows and 321 columns across 5,437 symbols.

The production output passed the final structural, integrity, checksum, audit, and feature-finiteness checks. The stage was formally approved by the user.

## 2. Scope

### Included
- One-day stock return.
- Momentum over 5, 20, 63, 126, and 252 trading sessions.
- Per-symbol chronological calculations.
- Streaming processing of complete symbol histories.
- Incremental Parquet output and checkpointing.
- Audit of invalid or unavailable derived feature values.
- Read-only final output validation.

### Excluded
- Volatility and risk features.
- Liquidity and trading-activity features.
- Market, sector, cross-sectional, economic, and Treasury feature engineering beyond the already integrated source columns.
- Target construction and model training.
- Merging all feature-engineering batches into one consolidated file.

## 3. Input Dataset

**Input file**

`data/processed/integration/stock_market_economic/stock_market_economic_daily.parquet`

| Property | Value |
|---|---:|
| Rows | 5,798,033 |
| Columns | 315 |
| Unique symbols | 5,437 |
| Unique dates | 1,254 |
| Parquet row groups | 95 |
| Approximate source size | 0.303 GB |

The input is an unbalanced panel: symbols have different history lengths. This is expected and was preserved rather than forcing every symbol to have a complete history.

The source dataset was treated as read-only. No source rows were intentionally removed, and original source columns were retained in the output.

## 4. Feature Definitions

All calculations use `Adj Close` and are performed independently within each symbol, in chronological order.

| Feature | Definition | Lookback |
|---|---|---:|
| `Return_1D` | `Adj Close[t] / Adj Close[t-1] - 1` | 1 session |
| `Momentum_5D` | `Adj Close[t] / Adj Close[t-5] - 1` | 5 sessions |
| `Momentum_20D` | `Adj Close[t] / Adj Close[t-20] - 1` | 20 sessions |
| `Momentum_63D` | `Adj Close[t] / Adj Close[t-63] - 1` | 63 sessions |
| `Momentum_126D` | `Adj Close[t] / Adj Close[t-126] - 1` | 126 sessions |
| `Momentum_252D` | `Adj Close[t] / Adj Close[t-252] - 1` | 252 sessions |

The windows are measured in trading observations within each symbol's available history, not calendar days.

No future observations are used. The calculations do not cross symbol boundaries. Initial observations without sufficient lookback are unavailable by construction.

## 5. Production Processing Architecture

The production implementation was designed for bounded memory use and restartability.

Key settings:
- Source read batch size: 10,000 rows.
- Output commit size: 200 completed symbols per batch.
- One complete symbol history processed at a time.
- A symbol buffer retained across source read-batch boundaries.
- Incremental Parquet writing.
- Checkpoint updates only after successful output and audit/manifest persistence.
- Final partial output batch flushed at end-of-file.
- Existing committed symbols skipped during a resumed run after production-state reconciliation.

The engine processed complete symbol histories rather than treating arbitrary row chunks as independent histories. This preserves the required lookback context even when a symbol spans multiple input read batches.

The original integrated Parquet file was not modified.

## 6. Invalid and Unavailable Derived Values

During production, zero adjusted prices in some histories caused undefined ratios or non-finite derived values. The source values were retained unchanged.

The approved temporary handling policy was:

`TEMP_FEATURE_VALUE = 1e-12`

Within the six derived feature columns only, NaN, positive infinity, and negative infinity were replaced with this temporary sentinel. The original source columns were not altered.

### Critical downstream caveat

`1e-12` is a temporary computational placeholder. It is **not** a genuine return, momentum value, economic zero, or meaningful financial signal. It must not be interpreted as a valid observation during exploratory analysis, feature distribution analysis, or model training.

The audit records must be used in downstream preparation to identify these placeholders and apply an explicit missing-data policy, such as masking, excluding affected feature observations/rows where appropriate, or another justified treatment. The placeholder must not silently enter model training as a real numeric value.

This policy also means that the replacement counts include expected warm-up observations at the beginning of symbol histories, not only data errors.

## 7. Production Results

The production run completed successfully.

| Metric | Result |
|---|---:|
| Output Parquet batches | 28 |
| Symbols processed | 5,437 |
| Output rows | 5,798,033 |
| Output columns | 321 |
| Original columns retained | 315 |
| New feature columns | 6 |
| Final checkpoint status | `COMPLETED` |

The first 27 output batches contained 200 symbols each. The final batch contained 37 symbols.

All source rows were preserved: the output row count equals the input row count.

## 8. Feature Audit Summary

The audit contains one record per symbol per feature: 5,437 × 6 = 32,622 records.

| Feature | Symbols with audit records | Replaced values |
|---|---:|---:|
| `Return_1D` | 5,437 | 5,940 |
| `Momentum_5D` | 5,437 | 27,683 |
| `Momentum_20D` | 5,437 | 109,082 |
| `Momentum_63D` | 5,437 | 341,127 |
| `Momentum_126D` | 5,437 | 675,952 |
| `Momentum_252D` | 5,437 | 1,322,178 |
| **Total** | **32,622 records** | **2,481,962** |

The 32,622 figure is the number of audit records, not the number of affected symbols. Each symbol contributes six feature-level audit records.

The replacement totals are substantially influenced by expected lookback warm-up periods. They should not be described as 2,481,962 source-data errors.

## 9. Final Validation

The read-only final validation passed the recorded checks:

- 28 output Parquet batches discovered.
- 28 corresponding manifests discovered.
- Output row count: 5,798,033.
- Unique symbols: 5,437.
- Output column count: 321.
- All recorded SHA256 checksums matched their manifests.
- Output schema verified.
- Audit files matched their corresponding manifests.
- No temporary output files remained.
- All six feature columns contained zero NaN, infinity, or other non-finite values after the temporary replacement policy.
- Checkpoint status was `COMPLETED`.

**Overall final validation: PASS.**

The checksum values themselves are stored in the batch manifests; this report does not reproduce or abbreviate individual hashes.

## 10. Output Organization

Production artifacts are stored separately from theory-testing artifacts.

**Production output root**

`data/processed/feature_engineering/stock_returns_momentum/`

The output remains as 28 Parquet batches with corresponding manifests, feature-audit sidecars, and checkpoint state. The batches were intentionally not merged into one large file at this stage.

**Theory-testing artifacts**

`data/processed/feature_engineering/theory_testing/stock_returns_momentum/`

The theory-testing and production outputs remain separate.

## 11. Limitations and Follow-up Requirements

1. The temporary `1e-12` values require explicit downstream handling before model training.
2. The audit should be retained and consulted during feature cleaning and model-dataset construction.
3. The unbalanced panel and variable history lengths must remain visible in subsequent feature calculations.
4. Corporate actions and unusual price movements should not be automatically classified as invalid solely because they are large.
5. Consolidation of feature batches is deferred to the planned Feature Integration & Validation stage.
6. This stage does not imply completion of all stock-specific feature engineering.

## 12. Final Decision

**Stage 12.1 — Stock Returns & Momentum Feature Engineering is FORMALLY APPROVED.**

The production process completed, final validation passed, audit and manifest artifacts were verified, and the user explicitly approved the stage on 2026-12-06.

The next planned substage is **Stage 12.2 — Volatility & Risk Feature Engineering**. It should begin as a separate substage and preserve the same source-data integrity, temporal-ordering, memory-management, auditability, and no-lookahead principles.
