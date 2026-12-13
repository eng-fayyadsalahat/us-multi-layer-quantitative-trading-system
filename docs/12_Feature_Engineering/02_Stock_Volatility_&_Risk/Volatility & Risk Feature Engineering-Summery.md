# Executive Summary — Stage 12.2: Volatility & Risk Feature Engineering

**Status: APPROVED**  
**Final review: PASS (10/10)**

## Objective

Add trailing measures of stock-return volatility, downside volatility, and maximum drawdown to the integrated daily dataset without modifying source data or removing observations.

## Results

| Metric | Result |
|---|---:|
| Symbols processed | 5,437 |
| Rows preserved | 5,798,033 |
| Original columns | 315 |
| New features | 9 |
| Final columns | 324 |
| Parquet output batches | 28 |
| Infinite feature values | 0 |
| Final review checks passed | 10/10 |

## Features Added

**Rolling volatility:** `Volatility_5D`, `Volatility_20D`, `Volatility_63D`, `Volatility_126D`, `Volatility_252D`

**Downside volatility:** `Downside_Volatility_20D`, `Downside_Volatility_63D`

**Maximum drawdown:** `Max_Drawdown_20D`, `Max_Drawdown_63D`

Volatility uses sample standard deviation of daily returns (`ddof=1`) and is not annualized. Downside volatility is the root mean square of negative-part returns. Maximum drawdown is the lowest decline from the running peak within each trailing price window.

## Data Handling

- Returns were recalculated from source `Adj Close`; prior-stage sentinel values were not reused.
- Return pairs require finite, strictly positive adjusted-close values.
- Drawdown windows require all prices to be finite and strictly positive.
- Incomplete or invalid windows remain `NaN`; no arbitrary imputation or row deletion was applied.
- All original rows and columns were preserved.

## Validation

The final review passed all 10 checks, including schema preservation, exact feature count, row and symbol counts, batch count, audit status, zero infinite values, complete NaN accounting, and SHA-256 checksum verification.

A NumPy invalid-division warning occurred during drawdown calculations for invalid windows. It is documented in the detailed report; the final output audit found no infinite feature values.

## Artifacts

Output directory: `data/processed/feature_engineering/volatility_risk/`

Key audit files: `production_manifest.json`, `validation_audit.json`, and `final_review.json`.

**Conclusion:** Stage 12.2 is complete and approved. The resulting dataset contains 5,798,033 rows and 324 columns.
