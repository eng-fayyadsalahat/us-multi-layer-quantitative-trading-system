# Stage 07.4.1 — Market ETF Source Validation
## Detailed Technical Report

### 1. Overview

This stage establishes and validates the historical daily market and sector ETF datasets used in the US quantitative trading project.

The objective is to collect a consistent set of market and sector reference instruments, verify their historical date coverage, and establish a reliable market trading calendar for subsequent data integration.

The stage covers 15 ETFs divided into two groups:

- Broad market ETFs.
- Sector ETFs.

The validation focuses on source-file integrity, schema consistency, date coverage, trading-calendar alignment, and basic OHLCV structural checks.

### 2. Objectives

The main objectives were:

1. Collect historical daily data for the selected market and sector ETFs.
2. Use a consistent historical period and data retrieval configuration.
3. Establish a common trading calendar.
4. Verify that all ETF datasets cover the expected trading sessions.
5. Detect duplicate dates and missing or unexpected trading dates.
6. Validate the basic structure and numeric integrity of the OHLCV data.
7. Preserve the downloaded source files for subsequent integration and independent review.

### 3. ETF Universe

The selected universe contains 15 ETFs.

#### 3.1 Broad Market ETFs

```python
MARKET_ETFS = [
    "SPY",
    "QQQ",
    "IWM",
    "DIA"
]
```

These instruments represent broad US equity market exposure and different market segments.

#### 3.2 Sector ETFs

```python
SECTOR_ETFS = [
    "XLB",
    "XLC",
    "XLE",
    "XLF",
    "XLI",
    "XLK",
    "XLP",
    "XLRE",
    "XLU",
    "XLV",
    "XLY"
]
```

These instruments provide sector-level reference data for subsequent sector rotation and market-aware strategy research.

### 4. Data Acquisition Configuration

The ETF historical datasets were collected using Yahoo Finance through the `yfinance` interface.

The acquisition configuration used:

| Parameter | Configuration |
|---|---|
| Frequency | Daily |
| Start date | 2021-12-01 |
| End date | 2026-12-01, exclusive |
| Last included date | 2026-11-30 |
| `auto_adjust` | False |
| `actions` | True |

The acquisition retained both adjusted and unadjusted price information returned by the source, together with the available OHLCV fields.

The use of `auto_adjust=False` preserves the distinction between raw OHLC prices and adjusted closing prices.

### 5. Raw Data Organization

The raw ETF files were stored separately by instrument category.

```text
data/
└── raw/
    └── market/
        ├── market_etfs/
        │   ├── SPY.csv
        │   ├── QQQ.csv
        │   ├── IWM.csv
        │   └── DIA.csv
        │
        └── sector_etfs/
            ├── XLB.csv
            ├── XLC.csv
            ├── XLE.csv
            ├── XLF.csv
            ├── XLI.csv
            ├── XLK.csv
            ├── XLP.csv
            ├── XLRE.csv
            ├── XLU.csv
            ├── XLV.csv
            └── XLY.csv
```

The original downloaded datasets were retained as raw source files.

### 6. Trading Calendar Construction

A common trading calendar was established using SPY historical trading dates.

Output:

`data/processed/market/trading_calendar.csv`

Calendar characteristics:

| Attribute | Result |
|---|---:|
| Trading sessions | 1,254 |
| Start date | 2021-12-01 |
| End date | 2026-11-30 |
| Unique dates | 1,254 |

The calendar serves as the reference date index for subsequent market, economic, and stock data alignment.

Using one approved calendar provides a consistent temporal reference across the project.

### 7. Independent Source Validation

An independent review was performed using:

`notebooks/08_market_data/01_etf_source_review/etf_source_independent_review.ipynb`

The review examined all 15 downloaded ETF files.

The validation included:

- File availability.
- Expected data schema.
- Date parsing.
- Unique trading dates.
- Historical date boundaries.
- Trading-session coverage.
- Consistency with the approved SPY trading calendar.
- Numeric data validation.
- Basic OHLC consistency checks.
- Volume validation.

The review was conducted against the raw source files rather than relying exclusively on the original acquisition process.

### 8. Validation Results

All 15 ETF datasets passed the independent validation.

| Metric | Result |
|---|---:|
| Total ETF instruments | 15 |
| Market ETFs | 4 |
| Sector ETFs | 11 |
| Trading sessions per ETF | 1,254 |
| Total ETF observations | 18,810 |
| Duplicate-date violations | 0 |
| Calendar alignment failures | 0 |
| Schema validation failures | 0 |
| Failed independent checks | 0 |

Each ETF contained exactly 1,254 unique trading dates over the approved historical period.

All datasets shared the same expected date range and aligned with the approved SPY trading calendar.

The independent review recorded:

- 24 checks passed.
- 0 checks failed.

### 9. Audit and Reproducibility

The independent validation audit was stored at:

`data/processed/market/audits/etf_source_independent_review.json`

The audit provides a persistent record of the validation results.

The approved trading calendar is retained separately from the raw ETF source files.

This separation ensures that the original downloaded datasets remain distinct from the derived reference calendar.

### 10. Implementation and Review Artifacts

**Raw market ETF files:**

`data/raw/market/market_etfs/`

**Raw sector ETF files:**

`data/raw/market/sector_etfs/`

**Approved trading calendar:**

`data/processed/market/trading_calendar.csv`

**Independent review notebook:**

`notebooks/08_market_data/01_etf_source_review/etf_source_independent_review.ipynb`

**Independent review audit:**

`data/processed/market/audits/etf_source_independent_review.json`

### 11. Scope Boundaries and Limitations

This stage validates the source datasets and their temporal consistency.

It does not perform:

- Final market and economic data integration.
- Individual stock historical data validation.
- Sector rotation feature engineering.
- Market regime model training.
- Trading strategy simulation.
- Portfolio optimization.

The validation confirms the structural and temporal integrity of the downloaded ETF datasets within the defined scope. It does not establish that every market price is economically correct or free from all possible vendor-level errors.

### 12. Final Status

**Stage:** 07.4.1 — Market ETF Source Validation

**Status:** APPROVED

**Independent Review:** PASS

**Validation Results:** 24 passed, 0 failed

**ETF Universe:** 15 instruments

**Trading Calendar:** 1,254 sessions

The stage successfully established a validated collection of market and sector ETF datasets and an approved common trading calendar for subsequent market and economic integration workflows.
