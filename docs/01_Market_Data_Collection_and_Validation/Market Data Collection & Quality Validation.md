# Market Data Collection & Quality Validation

## 1. Overview

The objective of this stage was to collect reliable market data for the US Multi-Layer Quantitative Trading project and validate its quality, consistency, and suitability for subsequent analysis and strategy development.

The collected dataset covers broad-market ETFs and sector ETFs, which will be used as the foundation for:

- Market trend and market regime analysis.
- Market timing signals.
- Sector rotation analysis.
- Relative sector performance.
- Market-aware pair selection.
- Benchmark comparison and strategy evaluation.

The data was collected using Yahoo Finance through `yfinance`, covering the period from December 1, 2021, to November 30, 2026.

---

## 2. Data Sources and Universe

The market dataset consists of 15 ETFs divided into two groups.

### 2.1 Broad-Market ETFs

| Ticker | Description | Purpose |
|---|---|---|
| SPY | S&P 500 ETF | Market benchmark and reference trading calendar |
| QQQ | Nasdaq-100 ETF | Technology and growth-oriented market exposure |
| IWM | Russell 2000 ETF | Small-cap market exposure |
| DIA | Dow Jones Industrial Average ETF | Large-cap industrial market exposure |

### 2.2 Sector ETFs

| Ticker | Sector |
|---|---|
| XLK | Technology |
| XLF | Financials |
| XLE | Energy |
| XLV | Healthcare |
| XLI | Industrials |
| XLY | Consumer Discretionary |
| XLP | Consumer Staples |
| XLU | Utilities |
| XLB | Materials |
| XLRE | Real Estate |
| XLC | Communication Services |

**Total instruments: 15 ETFs (4 broad-market + 11 sector ETFs).**

The combination of broad-market and sector ETFs allows the project to analyze overall market conditions and relative strength or weakness across sectors.

---

## 3. Data Collection Methodology

Market data was downloaded individually for each ticker using `yfinance`.

### Collection Configuration

| Parameter | Value |
|---|---|
| Data Provider | Yahoo Finance via `yfinance` |
| Data Frequency | Daily |
| Start Date | 2021-12-01 |
| End Date | 2026-12-01 (exclusive) |
| Actual Last Date | 2026-11-30 |
| Auto Adjust | Disabled |
| Corporate Actions | Enabled |
| Number of ETFs | 15 |
| Retry Mechanism | Enabled |

Each ticker was downloaded independently to provide better control over failures, retries, and data validation.

`auto_adjust=False` was used to preserve the original OHLC prices and adjusted closing price separately, allowing flexibility in future return calculations and backtesting decisions.

---

## 4. Data Storage Structure

The downloaded data was organized into separate directories for broad-market and sector ETFs.

```text
data/
├── raw/
│   └── market/
│       ├── market_etfs/
│       │   ├── SPY.csv
│       │   ├── QQQ.csv
│       │   ├── IWM.csv
│       │   └── DIA.csv
│       │
│       └── sector_etfs/
│           ├── XLK.csv
│           ├── XLF.csv
│           ├── XLE.csv
│           ├── XLV.csv
│           ├── XLI.csv
│           ├── XLY.csv
│           ├── XLP.csv
│           ├── XLU.csv
│           ├── XLB.csv
│           ├── XLRE.csv
│           └── XLC.csv
│
└── processed/
    └── market/
        ├── market_data_download_report.csv
        ├── market_data_manifest.json
        ├── market_data_quality_audit.csv
        ├── market_trading_calendar_audit.csv
        └── market_data_quality_summary.json
```

Raw market data is preserved independently from processed audit reports to maintain reproducibility and traceability.

---

## 5. Dataset Size and Coverage

The collection process completed successfully for all selected instruments.

| Metric | Result |
|---|---:|
| Total ETFs | 15 |
| Broad-Market ETFs | 4 |
| Sector ETFs | 11 |
| Rows per ETF | 1,254 |
| Total Observations | 18,810 |
| First Date | 2021-12-01 |
| Last Date | 2026-11-30 |
| Successful Downloads | 15 / 15 |
| Failed Downloads | 0 |

All ETFs cover the same intended date range and contain the same number of observations.

---

## 6. Data Quality Validation

A dedicated audit was performed to assess data completeness, structural integrity, price validity, volume integrity, and trading-calendar consistency.

### 6.1 Completeness Checks

The following were examined:

- Missing values across all columns.
- Missing Close prices.
- Missing Adjusted Close prices.
- Missing Volume values.

### 6.2 Trading-Date Integrity

The audit examined:

- Duplicate trading dates.
- Duplicate records.
- Unique trading dates.
- First and last date consistency across ETFs.

### 6.3 Price Integrity

The following checks were performed:

- Non-positive prices.
- High values lower than Open or Close.
- High values lower than Low.
- Low values higher than Open or Close.
- Invalid OHLC relationships.

### 6.4 Volume Integrity

The following were examined:

- Negative trading volume.
- Zero-volume trading sessions.

### 6.5 Trading Calendar Validation

Each ETF's trading dates were compared against SPY as the reference trading calendar.

The audit examined:

- Dates present in an ETF but absent from SPY.
- SPY dates missing from individual ETFs.
- Whether the complete trading calendar matched SPY.

---

## 7. Quality Audit Results

The audit produced the following results:

| Quality Check | Result |
|---|---:|
| Files Audited | 15 |
| Total Rows | 18,810 |
| Same Number of Rows Across ETFs | Yes |
| Same Start Date | Yes |
| Same End Date | Yes |
| Trading Calendars Match SPY | Yes |
| Duplicate Dates | 0 |
| Duplicate Rows | 0 |
| Missing Values | 0 |
| Invalid OHLC Records | 0 |
| Non-Positive Prices | 0 |
| Negative Volume | 0 |
| Zero-Volume Days | 0 |

### Interpretation

The audit did not identify any of the tested data-quality issues.

All 15 ETFs have:

- Complete records over the collected period.
- Consistent trading-date coverage.
- Valid OHLC relationships.
- Positive prices.
- Non-negative volume.
- No duplicate observations.
- No missing values.

The calendar comparison confirmed that all ETFs follow the same trading calendar as SPY during the collected period.

These results indicate that the collected market dataset is structurally consistent and suitable for downstream analysis.

> This audit confirms the integrity of the data according to the implemented checks. It does not independently verify every market price against an exchange-level source.

---

## 8. Final Data Quality Decision

### Status: PASSED — READY FOR NEXT STAGE

The market dataset passed all implemented validation checks.

No data-cleaning actions, row removals, or ticker exclusions were required for this dataset.

The data is approved for use in:

- Feature engineering.
- Market indicators.
- Market regime analysis.
- Sector relative-strength analysis.
- Sector rotation.
- Trading strategy signals.
- Benchmark construction and comparison.

---

## 9. Next Stage

The next stage is **Economic Data Collection & Validation**.

This stage will introduce economic and financial indicators to complement market price data and provide broader market context.

Planned data sources:

- Federal Reserve Economic Data (FRED).
- US Treasury Fiscal Data.

The collected economic data will later be used to build economic features and market-context signals while taking data availability and release dates into consideration to avoid look-ahead bias.
