# Stage 00 — EDA Setup and Dataset Overview
## Detailed Technical Report

### 1. Stage Overview

**Stage:** 00 — EDA Setup and Dataset Overview  
**Project:** US Quantitative Trading — Sector Rotation, Market Timing, and Pairs Trading  
**Status:** COMPLETED — INITIAL EDA SETUP  
**Primary Dataset:** `stock_market_economic_daily.parquet`

This stage established the Exploratory Data Analysis (EDA) environment, verified the availability and structure of the integrated dataset, classified its variables, and conducted an initial investigation of dataset coverage and selected data-quality characteristics.

The purpose was to prepare a reliable foundation for subsequent market, sector, individual-stock, economic, and cross-asset analysis.

This stage does not represent the completion of the overall EDA process. Detailed analysis and data-treatment decisions remain scheduled for subsequent stages.

### 2. EDA Directory Structure

The following notebook directories were created and verified:

```text
notebooks/10_exploratory_data_analysis/
├── 00_eda_setup/
├── 01_market_eda/
├── 02_sector_eda/
├── 03_individual_stock_eda/
├── 04_economic_eda/
├── 05_cross_asset_eda/
└── 06_eda_final_review/
```

The corresponding output directories were also created:

```text
data/processed/eda/
├── summaries/
├── diagnostics/
├── correlations/
├── distributions/
├── time_series/
└── reports/
```

A total of 13 directories were successfully created and verified.

### 3. Source Dataset Verification

The primary integrated Parquet dataset was located and inspected successfully.

**Dataset:**

`data/processed/integration/stock_market_economic/stock_market_economic_daily.parquet`

| Attribute | Result |
|---|---:|
| Total rows | 5,798,033 |
| Total columns | 315 |
| Parquet row groups | 95 |
| File size | Approximately 310.18 MB |
| Trading sessions | 1,254 |
| Universe symbols | 5,445 |
| Symbols with stock records | 5,437 |
| Unique dates | 1,254 |

The dataset covers:

- Start date: 2021-12-01
- End date: 2026-11-30

The eight universe symbols without usable historical stock records remain documented in the upstream validation results. They were not removed from the original stock universe.

### 4. Dataset Column Classification

The 315 columns were classified into four functional groups.

| Category | Number of Columns |
|---|---:|
| Individual Stock Price and Volume | 6 |
| Market and Sector ETFs | 135 |
| Economic Features | 171 |
| Identifiers | 3 |
| **Total** | **315** |

#### 4.1 Individual Stock Data

The six stock-level variables are:

- Open
- High
- Low
- Close
- Adj Close
- Volume

#### 4.2 Market and Sector ETF Data

The integrated dataset contains 15 ETFs:

**Market ETFs:**
- SPY
- QQQ
- IWM
- DIA

**Sector ETFs:**
- XLB
- XLC
- XLE
- XLF
- XLI
- XLK
- XLP
- XLRE
- XLU
- XLV
- XLY

Each ETF contributes nine fields, including OHLC prices, adjusted close, volume, dividends, capital gains, and stock splits.

Total: 135 columns.

#### 4.3 Economic Data

The economic dataset contains 171 columns:

- 150 FRED-related columns covering 15 economic series and their associated temporal and vintage metadata.
- 21 Treasury-related features and availability metadata.

USREC remains available as a reference variable but is excluded from predictive eligibility according to the upstream data-integration policy.

#### 4.4 Identifier Columns

- Date
- Original_Symbol
- YFinance_Ticker

### 5. Dataset Coverage Overview

The initial overview confirmed:

| Metric | Result |
|---|---:|
| Universe symbols | 5,445 |
| Symbols represented in dataset | 5,437 |
| Trading sessions | 1,254 |
| Average stock records per session | 4,623.63 |
| Minimum records per session | 4,089 |
| Maximum records per session | 5,437 |

The dataset preserves actual available stock records rather than constructing a complete Cartesian product of every stock and every trading session.

Consequently, shorter historical coverage and missing active-period observations remain visible for subsequent investigation.

### 6. Initial Stock Price Statistics

The initial descriptive statistics identified the following ranges:

| Variable | Missing Values | Minimum | Maximum |
|---|---:|---:|---:|
| Open | 0 | 0.01 | 2.49255 × 10¹³ |
| High | 0 | 0.01 | 3.169771 × 10¹³ |
| Low | 0 | 0.008 | 2.436115 × 10¹³ |
| Close | 1 | 0.01 | 2.501956 × 10¹³ |
| Adj Close | 1 | -182.600006 | 2.501956 × 10¹³ |
| Volume | 0 | 0 | 1,895,250,000 |

These statistics revealed substantial extreme values and unusual adjusted-price observations.

Importantly, these findings are diagnostic indicators. They do not independently establish the cause of the observations or justify automatic deletion.

### 7. Extreme Price Investigation — WHLR

The initial extreme-price investigation identified WHLR as a particularly unusual case.

#### 7.1 Source Reconciliation

The original stock source was:

`batch_0044.csv.gz`

The source file and integrated Parquet records were compared.

| Check | Result |
|---|---:|
| Source records | 1,254 |
| Integrated records | 1,254 |
| Matching records | 1,254 |
| Source-only records | 0 |
| Integrated-only records | 0 |
| Field-level mismatches | 0 |

All six stock fields were matched exactly:

- Open
- High
- Low
- Close
- Adj Close
- Volume

This established that the extreme values were already present in the original downloaded source and were not introduced during the integration process.

#### 7.2 Trading Activity Diagnostics

| Metric | Result |
|---|---:|
| Total observations | 1,254 |
| Zero-volume observations | 971 |
| Zero-volume percentage | 77.43% |
| Positive-volume observations | 283 |
| Negative-volume observations | 0 |
| Maximum volume | 16,739,525 |

#### 7.3 Extreme Price Scale

| Diagnostic | Observations |
|---|---:|
| Close above 1,000 | 1,167 |
| Close above 10,000 | 1,144 |
| Close above 100,000 | 1,056 |
| Close above 1 million | 981 |
| Close above 1 billion | 764 |

Among the 981 observations with Close above one million, 954 had zero trading volume.

#### 7.4 Return Diagnostics

Using Close prices:

| Metric | Result |
|---|---:|
| Valid daily returns | 1,253 |
| Median daily return | -1.757% |
| Mean daily return | -1.392% |
| Minimum daily return | -82.57% |
| Maximum daily return | 301.94% |
| Absolute returns above 20% | 95 |

These observations indicate that WHLR requires special consideration before using its price history in return-based analysis.

The underlying cause has not been established, and no unsupported explanation is assigned to these observations.

### 8. EDA Data Quality Exception Register

A preliminary exception register was created:

`data/processed/eda/diagnostics/eda_data_quality_exception_register.csv`

An accompanying audit file was generated:

`data/processed/eda/diagnostics/eda_data_quality_exception_audit.json`

WHLR was registered with the following status:

`EDA_EXCLUDED_PENDING_REVIEW`

The documented scope is:

- Price-based EDA
- Return-based analysis

The register records the supporting diagnostics, source reconciliation result, OHLC consistency result, and confirmation that neither raw nor integrated data was modified.

The verification results were:

| Verification | Result |
|---|---|
| CSV verification | PASS |
| JSON verification | PASS |
| Source reconciliation | PASS |
| OHLC consistency | PASS |
| Raw data modified | NO |
| Integrated dataset modified | NO |
| Permanent universe exclusion | NO |

This is a preliminary analytical exception, not a permanent stock-universe exclusion decision.

### 9. Data Treatment Policy

No corrective transformation or permanent exclusion was performed during this stage.

The following principles remain in effect:

1. Preserve raw stock source files.
2. Preserve the integrated Parquet dataset.
3. Do not modify historical prices without independently supported evidence.
4. Document unusual observations and their evidence.
5. Complete the broader EDA before defining final stock eligibility rules.
6. Apply any future eligibility decisions consistently across feature engineering, model training, and backtesting.

The purpose of EDA is to understand the data before deciding how it should be treated.

### 10. Final Stage Assessment

The following activities were completed:

- EDA directory structure creation and verification.
- Source dataset discovery and metadata inspection.
- Dataset schema classification.
- Initial coverage and descriptive statistics.
- Identification of extreme stock-price observations.
- WHLR source-to-integration reconciliation.
- WHLR trading activity and return diagnostics.
- Preliminary EDA exception register creation and verification.
- Confirmation that raw and integrated datasets remained unchanged.

**Final Stage Status: COMPLETED — INITIAL EDA SETUP**

The stage successfully established the EDA environment and produced an initial understanding of the integrated dataset.

However, this does not constitute final approval of stock eligibility, price corrections, outlier treatment, or the overall EDA process.

### 11. Next Steps

The next EDA stages are:

1. `01_market_eda` — Market-Level Exploratory Data Analysis.
2. `02_sector_eda` — Sector-Level Exploratory Data Analysis.
3. `03_individual_stock_eda` — Individual Stock Exploratory Data Analysis.
4. `04_economic_eda` — Economic Data Exploratory Data Analysis.
5. `05_cross_asset_eda` — Cross-Asset Exploratory Data Analysis.
6. `06_eda_final_review` — Consolidated EDA Review and Conclusions.

Data-treatment and stock-eligibility decisions will be made after the relevant analytical evidence has been collected.
