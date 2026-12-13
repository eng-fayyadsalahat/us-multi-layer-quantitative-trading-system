# Stock Universe Preparation – Stage Summary

## Overview

This stage covered the classification, historical validation, data quality assessment, liquidity analysis, integration, and preparation of the US stock universe.

The initial dataset contained 13,309 security records collected from Nasdaq Trader and SEC sources.

## 1. Classification

The collected securities were classified into different security types.

| Category | Records |
|---|---:|
| Common Stock Candidates | 5,445 |
| ETFs | 5,832 |
| Closed-End / Investment Funds | 311 |
| Royalty Trusts | 7 |
| Excluded Securities | 1,597 |
| Requiring Review | 119 |

The 5,445 common-stock candidates were retained for further validation.

## 2. Historical Data Validation

Five years of daily historical data were collected from Yahoo Finance.

SPY was used as the reference trading calendar to calculate historical data completeness.

| Metric | Result |
|---|---:|
| Initial Candidates | 5,445 |
| Tickers with Historical Data | 5,423 |
| Valid Tickers | 5,403 |
| Limited-History Tickers | 20 |
| No-Data Tickers | 22 |
| Average Completeness | 99.9982% |
| Tickers with 100% Completeness | 5,396 |

No liquidity or historical coverage exclusion thresholds were applied.

## 3. Data Quality and Liquidity

The validation process checked missing prices and volume, duplicate dates, invalid prices, negative volume, zero-volume days, and OHLC consistency.

Key findings:

- 78 missing observations for each of Close, Adjusted Close, and Volume.
- No duplicate dates.
- No non-positive closing prices.
- No negative volume values.
- No invalid OHLC relationships.
- 101,252 zero-volume days across the collected data.

A total of 1,240 stocks had at least one zero-volume day.

Liquidity was assessed using average and median daily dollar volume. Median dollar volume was retained as an important indicator for future tradability analysis.

No stocks were removed based on liquidity.

## 4. Dataset Integration and Audit

The validation, data quality, and liquidity reports were merged into the original candidate dataset using `Original_Symbol`.

All 5,445 records matched successfully.

The integrated dataset contained 60 columns and preserved all candidate stocks.

Further auditing identified two pairs of exactly duplicated liquidity features and one entirely empty column.

Exchange metadata was also standardized using SEC information with listing-source fallback.

## 5. Final Master Dataset

The final preparation process:

- Removed two confirmed duplicate liquidity columns.
- Removed the completely empty `Exclusion_Reason` column.
- Created `Canonical_Exchange`.
- Preserved original exchange metadata and source traceability.
- Retained all 5,445 candidate stocks.

Final dataset:

`data/processed/us_stock_universe_master.csv`

| Metric | Final Result |
|---|---:|
| Stocks | 5,445 |
| Columns | 58 |
| Unique Symbols | 5,445 |
| Missing Canonical Exchange | 0 |
| Removed Stocks | 0 |

## Conclusion

The US stock universe has been successfully classified, validated, integrated, and prepared.

The resulting master dataset provides a structured foundation for the next stage of the project: collecting US market and sector data and developing market regime and sector rotation features.

**Important:** The master dataset represents preliminary candidates, not a final tradable universe. Liquidity, historical coverage, and execution suitability will be evaluated according to each strategy's requirements. The current-listing-based universe also does not fully eliminate survivorship bias.
