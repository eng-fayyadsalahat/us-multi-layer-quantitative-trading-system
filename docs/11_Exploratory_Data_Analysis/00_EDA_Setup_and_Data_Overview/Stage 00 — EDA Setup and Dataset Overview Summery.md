# Stage 00 — EDA Setup and Dataset Overview
## Concise Report

### Stage Status
**COMPLETED — INITIAL EDA SETUP**

### Objective

Establish the EDA environment, verify the integrated dataset, classify its variables, and conduct an initial assessment of data coverage and selected quality characteristics.

### Dataset Overview

| Metric | Result |
|---|---:|
| Rows | 5,798,033 |
| Columns | 315 |
| Parquet Row Groups | 95 |
| Stock Universe | 5,445 |
| Symbols with Historical Records | 5,437 |
| Trading Sessions | 1,254 |
| Date Range | 2021-12-01 to 2026-11-30 |

### Column Classification

| Category | Columns |
|---|---:|
| Individual Stock Data | 6 |
| Market and Sector ETF Data | 135 |
| Economic Data | 171 |
| Identifiers | 3 |
| **Total** | **315** |

### Completed Activities

- Created and verified the EDA notebook and output directory structures.
- Verified the integrated Parquet dataset and its schema.
- Classified stock, ETF, economic, and identifier variables.
- Reviewed dataset coverage and initial descriptive statistics.
- Identified extreme stock-price observations.
- Investigated WHLR and reconciled its source records against the integrated dataset.
- Examined WHLR trading activity, price scale, and daily returns.
- Created and verified the preliminary EDA Data Quality Exception Register.

### WHLR Exception Summary

| Diagnostic | Result |
|---|---:|
| Zero-volume observations | 971 / 1,254 |
| Close observations above 1 million | 981 |
| Extreme Close observations with zero volume | 954 |
| Absolute daily returns above 20% | 95 |
| Source-to-integration reconciliation | PASS |
| OHLC consistency | PASS |

WHLR was registered as `EDA_EXCLUDED_PENDING_REVIEW` for price-based EDA and return-based analysis.

No raw or integrated data was modified, and no permanent universe exclusion was applied.

### Data Integrity

- Raw stock data preserved.
- Integrated Parquet dataset preserved.
- No price corrections performed.
- No permanent stock exclusions applied.
- Unusual observations documented for subsequent review.

### Conclusion

Stage 00 successfully established the EDA environment and completed the initial dataset overview and selected diagnostic investigations.

The results provide the foundation for the remaining EDA stages. Final data-treatment decisions and stock-eligibility rules are deferred until the broader analysis is complete.

**Next Stage:** `01_market_eda` — Market-Level Exploratory Data Analysis.
