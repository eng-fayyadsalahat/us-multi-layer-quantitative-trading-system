# Stage 07.4.1 — Market ETF Source Validation

## Overview

This stage collected and independently validated historical daily data for 15 US market and sector ETFs.

The objective was to establish consistent market reference datasets and an approved trading calendar for subsequent quantitative research and data integration.

## ETF Universe

**Market ETFs:**

SPY, QQQ, IWM, DIA

**Sector ETFs:**

XLB, XLC, XLE, XLF, XLI, XLK, XLP, XLRE, XLU, XLV, XLY

## Data Configuration

| Parameter | Value |
|---|---|
| Source | Yahoo Finance |
| Frequency | Daily |
| Start date | 2021-12-01 |
| End date | 2026-12-01 (exclusive) |
| Last included date | 2026-11-30 |
| `auto_adjust` | False |
| `actions` | True |

## Trading Calendar

The approved SPY-based trading calendar contains 1,254 unique sessions from December 1, 2021, through November 30, 2026.

Output:

`data/processed/market/trading_calendar.csv`

## Validation Results

| Metric | Result |
|---|---:|
| ETF instruments | 15 |
| Market ETFs | 4 |
| Sector ETFs | 11 |
| Sessions per ETF | 1,254 |
| Total observations | 18,810 |
| Independent checks passed | 24 |
| Independent checks failed | 0 |

All 15 ETF datasets passed the independent schema, date, calendar alignment, and basic OHLCV structural checks.

## Main Artifacts

- Raw market ETFs: `data/raw/market/market_etfs/`
- Raw sector ETFs: `data/raw/market/sector_etfs/`
- Trading calendar: `data/processed/market/trading_calendar.csv`
- Independent review: `notebooks/08_market_data/01_etf_source_review/etf_source_independent_review.ipynb`
- Audit: `data/processed/market/audits/etf_source_independent_review.json`

## Final Status

**APPROVED — Stage 07.4.1 completed successfully.**

The project now has a validated set of market and sector ETF datasets and an approved trading calendar ready for subsequent integration workflows.
