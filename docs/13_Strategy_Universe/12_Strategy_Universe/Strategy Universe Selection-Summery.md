# Strategy Universe Selection
## Executive Summary

**Stage:** 12 — Strategy Universe Selection  
**Status:** APPROVED  
**Target Universe:** 400 stocks  
**Selection Date:** 2026-11-30

---

## Objective

Create a dedicated, high-liquidity stock universe for subsequent quantitative strategy development.

The objective was to reduce the broad stock universe to 400 unique companies while prioritizing liquidity, data quality, and sector coverage.

## Selection Method

The final selection was based on:

- Validated and eligible stocks.
- Positive 63-day average dollar volume.
- SEC SIC-based sector classification.
- Company-level deduplication using CIK.
- Liquidity ranking using `Latest_ADV_63D`.

Unclassified CTVA was excluded and replaced by MET.

## Final Dataset

Output directory:

`data/processed/strategy_universe/`

| Metric | Result |
|---|---:|
| Selected stocks | 400 |
| Unique companies | 400 |
| Historical rows | 485,864 |
| Unique dates | 1,254 |
| Columns | 484 |
| Parquet size | 321,938,557 bytes |
| Unclassified stocks | 0 |

## Sector Coverage

All 11 ETF-aligned sectors are represented.

| Sector | Stocks |
|---|---:|
| Information Technology | 101 |
| Industrials | 91 |
| Financials | 49 |
| Health Care | 40 |
| Consumer Discretionary | 34 |
| Energy | 22 |
| Materials | 22 |
| Utilities | 14 |
| Consumer Staples | 10 |
| Real Estate | 9 |
| Communication Services | 8 |
| **Total** | **400** |

Sector classification uses a custom SEC SIC mapping and should not be interpreted as official GICS classification.

## Generated Files

1. `strategy_universe.parquet` — independent historical dataset for the selected stocks.
2. `strategy_universe_symbols.csv` — selected symbols and company metadata.
3. `strategy_universe_audit.json` — selection methodology, validation results, and file checksums.

## Quality Assurance

All final checks passed:

- Exact source/output row count agreement.
- All 400 selected symbols present.
- Exact historical Date-Symbol key coverage.
- Per-symbol row count agreement.
- No missing or unexpected keys.
- No duplicate Date-Symbol records.
- No null key values.
- Correct 484-column output schema.
- CSV and Parquet symbol lists match.

## Important Research Consideration

The universe was selected using liquidity information available at the end of the dataset (2026-11-30).

Using this fixed universe in historical backtests can introduce look-ahead and survivorship/selection bias.

A separate **Point-in-Time Strategy Universe** stage is planned to improve historical membership handling without rebuilding the original data pipeline or recalculating existing features.

## Final Status

**APPROVED — Strategy Universe Selection completed successfully.**

The independent 400-stock dataset is ready for subsequent strategy development, subject to appropriate point-in-time universe handling during historical evaluation.
