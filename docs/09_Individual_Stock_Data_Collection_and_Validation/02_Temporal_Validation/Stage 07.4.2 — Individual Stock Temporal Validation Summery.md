# Stage 07.4.2 — Individual Stock Temporal Validation

## Objective

Validate the temporal integrity of the V3 individual-stock historical dataset against the approved SPY trading calendar and the official stock universe.

## Inputs

- Stock universe: `data/processed/stocks/us_stock_universe_master.csv`
- Trading calendar: `data/processed/market/trading_calendar.csv`
- Download log: `data/raw/stocks/historical_v3/logs/stock_download_results.csv`
- Historical data: `data/raw/stocks/historical_v3/batches/` and `fallback/`

The validation covered 5,445 universe symbols, 1,254 trading sessions, and 95 historical source files.

## Implementation

Validation was performed using:

`scripts/validate_stock_trading_dates.py`

The generated outputs are stored in:

`data/processed/stocks/stock_data_v3/temporal_validation/`

The audit is stored in:

`data/processed/stocks/stock_data_v3/audits/stock_trading_date_validation_audit.json`

## Results

| Metric | Result |
|---|---:|
| Total source rows | 5,798,033 |
| Valid positive Close observations | 5,798,032 |
| Symbols with valid historical data | 5,437 |
| Symbols without usable data | 8 |
| Missing trading sessions | 25 |
| Invalid dates | 0 |
| Out-of-calendar observations | 0 |
| Out-of-range observations | 0 |
| Duplicate symbol-date records | 0 |
| Chronology violations | 0 |
| Download-log row-count mismatches | 0 |

Of the 5,437 symbols with valid historical data, 5,422 achieved 100% completeness within their active periods. The remaining 15 symbols account for the 25 documented missing sessions.

## Documented Exceptions

- Eight symbols have no usable positive closing-price observations: `CRMT, DSGR, HZO, PSNL, SST, SVA, SXTP, TGHL`.
- Fifteen symbols have 25 missing SPY trading sessions within their active periods.
- CBSH contains one invalid closing-price row dated November 30, 2026. Its valid observations cover 1,253 expected sessions, resulting in 100% active-period completeness.

These exceptions are documented and were not silently modified or filled.

## Independent Review

Independent reconstruction was performed in:

`notebooks/08_stock_data/01_temporal_validation/stock_temporal_independent_review.ipynb`

The review confirmed the raw observation counts, symbol coverage, missing sessions, and temporal checks. All 14 aggregate audit metrics matched the independent reconstruction.

A SHA-256 integrity check covered 106 files and found no added, removed, or modified files during the review window.

## Final Assessment

**Independent Review: PASS WITH DOCUMENTED EXCEPTIONS**

The dataset passed the defined temporal integrity checks, with the exceptions documented above.

This result does not establish price quality, liquidity, or strategy eligibility.

**Formal Stage Approval: Pending User Approval.**
