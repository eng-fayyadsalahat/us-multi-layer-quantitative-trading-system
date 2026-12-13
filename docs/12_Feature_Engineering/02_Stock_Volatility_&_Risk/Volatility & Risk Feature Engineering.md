# Stage 12.2 — Volatility & Risk Feature Engineering

## 1. Stage Status

**Status: APPROVED FOR DOCUMENTATION**  
**Final review: PASS (10/10 checks)**

This stage generated nine rolling volatility and downside-risk features from the integrated daily stock dataset. Production processing completed for all 5,437 symbols and preserved all 5,798,033 input rows.

## 2. Objective

The objective was to add historical measures of return variability, downside variability, and price drawdown while preserving the integrated source data and avoiding look-ahead leakage.

## 3. Input Dataset

| Property | Result |
|---|---:|
| Input file | `data/processed/integration/stock_market_economic/stock_market_economic_daily.parquet` |
| Rows | 5,798,033 |
| Original columns | 315 |
| Unique symbols | 5,437 |

The production workflow processed each symbol's observations in chronological order. All source rows were retained.

## 4. Engineered Features

Nine features were added.

### 4.1 Rolling Volatility

- `Volatility_5D`
- `Volatility_20D`
- `Volatility_63D`
- `Volatility_126D`
- `Volatility_252D`

These features are the sample standard deviation (`ddof=1`) of daily returns over the corresponding trailing window. The calculation uses complete windows and is not annualized.

Daily returns were recalculated from source `Adj Close` values:

\[
r_t = \frac{AdjClose_t}{AdjClose_{t-1}} - 1
\]

A return is considered valid only when both adjusted-close observations are finite and strictly positive. Invalid pairs produce an undefined return.

### 4.2 Downside Volatility

- `Downside_Volatility_20D`
- `Downside_Volatility_63D`

For each window, non-negative returns contribute zero and negative returns retain their values. The feature is the root mean square of these downside-return values:

\[
DownsideVolatility_t =
\sqrt{\frac{1}{N}\sum_{i=1}^{N}\min(r_i,0)^2}
\]

A complete window of valid returns is required. This is a downside root-mean-square measure, not the sample standard deviation of the negative-return subset.

### 4.3 Maximum Drawdown

- `Max_Drawdown_20D`
- `Max_Drawdown_63D`

For each trailing price window, the calculation tracks the running maximum price and measures each observation's decline from that running peak:

\[
Drawdown_i = \frac{Price_i}{RunningPeak_i} - 1
\]

The feature is the minimum drawdown within the window. A complete window of finite, strictly positive adjusted-close values is required.

## 5. Processing Design

The production workflow used streaming Parquet reads and processed one symbol history at a time. When a symbol continued across a read-batch boundary, its observations were retained and combined before feature calculation.

Output was written incrementally into Parquet batches, with a configured target of 200 symbols per output batch. The completed output contains 28 Parquet files.

The workflow:
- preserved all input rows;
- retained the original 315 columns and their data types;
- appended the nine engineered features as `float64`;
- did not overwrite or modify the integrated input file;
- wrote a production manifest with file-level SHA-256 checksums.

## 6. Production Results

| Metric | Result |
|---|---:|
| Processed symbols | 5,437 |
| Processed rows | 5,798,033 |
| Original columns | 315 |
| Added features | 9 |
| Output columns | 324 |
| Parquet output batches | 28 |
| Missing output files | 0 |
| Checksum mismatches | 0 |

## 7. Missing-Value Audit

Undefined feature values were retained as `NaN`; no arbitrary imputation or row deletion was performed.

| Feature | NaN count |
|---|---:|
| `Volatility_5D` | 29,407 |
| `Volatility_20D` | 110,791 |
| `Volatility_63D` | 342,793 |
| `Volatility_126D` | 677,555 |
| `Volatility_252D` | 1,323,655 |
| `Downside_Volatility_20D` | 110,791 |
| `Downside_Volatility_63D` | 342,793 |
| `Max_Drawdown_20D` | 105,370 |
| `Max_Drawdown_63D` | 337,424 |

NaNs can arise from rolling-window warm-up, missing or invalid adjusted-close observations, or windows that do not meet the calculation's validity requirements. In particular, the longer lookback windows naturally produce more warm-up missing values.

For returns, non-positive adjusted-close values are not used in valid return pairs. For drawdown, every price in the relevant window must be finite and strictly positive. The source observations themselves remain in the output.

## 8. Validation and Final Review

The production validation reported `PASS`. The subsequent final review passed all 10 checks:

1. Original 315 columns preserved in their original order.
2. Original column data types preserved.
3. Exactly nine new feature columns appended.
4. Input and output row counts match.
5. Symbol count matches.
6. Exactly 28 output batches recorded.
7. Production validation audit reports `PASS`.
8. No infinite values in the engineered features.
9. NaN counts recorded for all nine features.
10. All output-file checksums match the production manifest.

Final dimensions: **5,798,033 rows × 324 columns**.

## 9. Runtime Warning

A NumPy `RuntimeWarning: invalid value encountered in divide` appeared during the drawdown calculation for windows containing invalid values. The implementation marks windows containing non-finite or non-positive prices as invalid. The final output audit found zero infinite values, and the final structural and checksum review passed.

The warning is documented rather than concealed. The final review did not independently recompute every feature value; it verified the recorded production outputs, schema, counts, audit results, and checksums.

## 10. Limitations and Downstream Considerations

- Volatility values are not annualized.
- All windows are measured in observed trading-session rows, not calendar days.
- Rolling features require complete valid windows; early observations and invalid windows remain `NaN`.
- `Downside_Volatility` is the RMS of negative-part returns, with non-negative returns set to zero. It should not be interpreted as the standard deviation of only negative observations.
- `Max_Drawdown` is calculated from the running peak within each trailing window.
- Downstream model preparation must define an explicit policy for `NaN` values. This stage did not impute or remove them.
- The features are historical and trailing; downstream use must preserve the temporal ordering and avoid introducing future information.

## 11. Output Artifacts

Production output directory:

`data/processed/feature_engineering/volatility_risk/`

Key artifacts:
- `batch_*.parquet` — 28 output data batches.
- `stage_config.json` — stage configuration.
- `production_manifest.json` — production summary and file checksums.
- `validation_audit.json` — production validation results.
- `final_review.json` — final review checks and status.

## 12. Conclusion

Stage 12.2 successfully added nine volatility and risk features while preserving the complete integrated dataset. Production processing covered all 5,437 symbols and 5,798,033 rows. The output contains 324 columns, all 10 final review checks passed, and the stage was approved by the user for documentation.
