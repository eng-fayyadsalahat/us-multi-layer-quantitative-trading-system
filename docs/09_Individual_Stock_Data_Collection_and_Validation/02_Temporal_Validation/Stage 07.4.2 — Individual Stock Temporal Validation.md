# Stage 07.4.2 — Individual Stock Temporal Validation

## 1. Objective

This stage independently validates the temporal integrity of the newly downloaded US individual-stock historical dataset (V3).

The primary objective is to verify that historical stock observations are correctly aligned with the approved SPY trading calendar and that the dataset contains no invalid dates, duplicate symbol-date records, out-of-calendar observations, out-of-range observations, or chronological inconsistencies.

This stage focuses exclusively on temporal validation. It does not establish price-data quality, liquidity suitability, or eligibility for future trading strategies.

## 2. Input Data

The validation uses the following inputs:

- **Stock universe:** `data/processed/stocks/us_stock_universe_master.csv`
- **Approved trading calendar:** `data/processed/market/trading_calendar.csv`
- **Download execution log:** `data/raw/stocks/historical_v3/logs/stock_download_results.csv`
- **Primary historical data:** `data/raw/stocks/historical_v3/batches/`
- **Fallback historical data:** `data/raw/stocks/historical_v3/fallback/`

The stock universe contains 5,445 unique symbols.

The approved SPY trading calendar contains 1,254 sessions, covering December 1, 2021, through November 30, 2026.

The historical dataset consists of 73 primary batch files and 22 fallback files, for a total of 95 source files.

## 3. Validation Implementation

The temporal validation was implemented in:

`scripts/validate_stock_trading_dates.py`

The script evaluates the downloaded stock observations against the approved trading calendar and the original stock universe.

The validation covers:

- Date parsing and invalid dates.
- Trading dates outside the approved SPY calendar.
- Observations outside the requested historical period.
- Duplicate `Original_Symbol` and `Date` combinations.
- Chronological ordering violations.
- Missing SPY trading sessions within each symbol's active historical period.
- Reconciliation between downloaded records and the execution log.
- Coverage of all symbols in the approved stock universe.

For completeness calculations, only observations with valid, positive `Close` values are counted. Each symbol's expected trading sessions are determined using its first and last valid closing-price dates.

Missing sessions are reported separately and do not automatically cause a temporal validation failure.

## 4. Validation Outputs

The script generated the following files under:

`data/processed/stocks/stock_data_v3/temporal_validation/`

| Output | Description |
|---|---|
| `stock_trading_date_validation.csv` | Per-symbol temporal validation summary |
| `stock_missing_trading_sessions.csv` | Missing SPY trading sessions within active periods |
| `stock_duplicate_trading_dates.csv` | Duplicate symbol-date records |
| `stock_invalid_dates.csv` | Records with invalid dates |
| `stock_out_of_calendar_dates.csv` | Dates not present in the approved trading calendar |
| `stock_out_of_range_dates.csv` | Dates outside the requested historical period |
| `stock_chronology_violations.csv` | Chronological ordering violations |

The audit file is:

`data/processed/stocks/stock_data_v3/audits/stock_trading_date_validation_audit.json`

## 5. Aggregate Validation Results

The validation processed 5,798,033 historical source rows across 95 files.

| Metric | Result |
|---|---:|
| Universe symbols | 5,445 |
| Symbols represented in historical source files | 5,437 |
| Symbols with valid positive Close observations | 5,437 |
| Symbols without usable historical data | 8 |
| Total valid Close observations | 5,798,032 |
| Invalid date rows | 0 |
| Out-of-calendar rows | 0 |
| Out-of-range rows | 0 |
| Duplicate symbol-date records | 0 |
| Chronology violations | 0 |
| Missing SPY sessions within active periods | 25 |
| Download-log row-count mismatches | 0 |

The resulting status distribution was:

| Validation Status | Symbols |
|---|---:|
| `TEMPORAL_CHECKS_PASS` | 5,437 |
| `NO_USABLE_DATA` | 8 |
| **Total** | **5,445** |

All symbols from the approved universe were accounted for in the validation summary.

## 6. Historical Coverage Analysis

Among the 5,437 symbols with valid closing-price observations:

- 5,422 symbols have 100% session completeness within their respective active periods.
- 15 symbols have at least one missing trading session.
- A total of 25 expected sessions are missing.
- The minimum observed completeness is approximately 99.4395%.
- The maximum observed completeness is 100%.

The 25 missing sessions are distributed across the following 15 symbols:

`CASK, COSM, DFSC, ENLV, JZ, MKDW, NCT, OMEX, PBK, VABK, AIRI, EMBJ, GNS, TOPS, USBC`.

These observations are documented in `stock_missing_trading_sessions.csv`.

The missing sessions are retained as documented coverage exceptions rather than being silently filled or treated as invalid dates.

## 7. Documented Exceptions

### 7.1 Symbols Without Usable Historical Data

Eight symbols returned no usable positive closing-price observations:

`CRMT, DSGR, HZO, PSNL, SST, SVA, SXTP, TGHL`.

These symbols remain accounted for in the original 5,445-symbol universe. Their absence of usable historical observations is documented and does not represent an unexplained universe mismatch.

### 7.2 CBSH Invalid Closing-Price Observation

The independent reconstruction identified one source row for CBSH with:

- Date: November 30, 2026
- `Close`: NaN
- `Adj Close`: NaN
- `Volume`: 1,405,121

CBSH contains 1,254 source rows but only 1,253 valid positive closing-price observations.

Its first valid date is December 1, 2021, and its last valid date is November 27, 2026. Therefore, its expected active-period session count is 1,253, and its valid-session completeness is 100%.

The invalid closing-price row is excluded from the valid observation count and does not constitute a date-validation violation.

### 7.3 Missing Trading Sessions

The 25 missing sessions are coverage exceptions. They are not classified as invalid dates, out-of-calendar records, or duplicate observations.

Their presence should remain visible in subsequent data-quality assessments.

## 8. Independent Review

An independent review was performed in:

`notebooks/08_stock_data/01_temporal_validation/stock_temporal_independent_review.ipynb`

The notebook independently reconstructed the temporal validation results from the raw historical files rather than relying exclusively on the generated summary and audit.

The review included:

1. Reference-data inspection.
2. Raw-file and schema inspection.
3. Independent reconstruction of historical observations.
4. Independent completeness calculations.
5. Reconciliation with the generated validation outputs.
6. Download-log reconciliation.
7. Date-range and chronology verification.
8. Inspection of CBSH and the eight no-data symbols.
9. Independent audit reconciliation.
10. Source-file integrity verification.

### Independent Reconciliation

The independent reconstruction confirmed:

- 5,798,033 total source rows.
- 5,798,032 valid positive Close observations.
- 5,437 symbols with valid historical observations.
- 8 symbols without usable data.
- 25 missing trading sessions.
- Zero invalid dates.
- Zero out-of-calendar observations.
- Zero out-of-range observations.
- Zero duplicate symbol-date records.
- Zero chronology violations.

All 14 aggregate audit metrics matched the independently reconstructed results.

The completeness comparison initially identified differences caused by rounding precision in the generated summary. After comparing both values at the same four-decimal precision, all 5,437 symbol-level completeness values matched.

The independent reconstruction also confirmed that the 25 missing-session records matched exactly.

### Source Integrity Verification

A SHA-256 baseline was established for 106 files:

- 73 primary batch files.
- 22 fallback files.
- 3 reference files.
- 7 temporal validation output files.
- 1 audit JSON file.

The final integrity check found:

| Integrity Check | Result |
|---|---:|
| Files in baseline | 106 |
| Files in final verification | 106 |
| Added files | 0 |
| Removed files | 0 |
| Changed files | 0 |

The final manifest matched the baseline:

`7b2d2efd054cb38c6bac2161d40c58e3e5f75b8cfe2f853640fbea22f1652039`

This confirms that the inspected files remained unchanged during the independent review window.

## 9. Scope and Limitations

This stage validates temporal integrity and historical session coverage only.

It does not validate:

- Price correctness or economic plausibility.
- OHLC relationships or adjusted-price consistency.
- Corporate-action treatment.
- Trading volume quality.
- Liquidity or tradability.
- Survivorship-bias limitations in the current stock universe.
- Eligibility for pairs trading, sector rotation, or other strategies.

The status `TEMPORAL_CHECKS_PASS` must therefore not be interpreted as full approval of a stock's historical price data.

The eight symbols without usable data and the 25 missing sessions remain documented exceptions for subsequent stages.

## 10. Final Assessment

The independent review result is:

**PASS WITH DOCUMENTED EXCEPTIONS**

The temporal validation results were independently reconstructed and reconciled with the generated audit. No invalid dates, out-of-calendar observations, out-of-range observations, duplicate symbol-date records, or chronology violations were identified.

The remaining exceptions are explicitly documented:

- Eight symbols without usable historical observations.
- Twenty-five missing trading sessions across 15 symbols.
- One invalid closing-price observation for CBSH.

**Formal Stage Approval: Pending User Approval.**

Stage 07.4.2 is ready for formal approval, subject to acceptance of the documented exceptions. Price-quality validation remains a separate subsequent stage.
