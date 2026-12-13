# US Stock Universe — Stage Summary

## Objective

Construct a broad universe of US-listed securities from multiple sources, consolidate the collected records, and classify securities according to their type and suitability for the planned quantitative trading strategies.

## Data Collection

The initial universe was constructed using:

- Nasdaq Listed securities
- Other Listed securities
- SEC Company Tickers

| Metric | Result |
|---|---:|
| Total Records | 13,309 |
| Unique Symbols | 13,308 |
| Cross-Source Duplicates | 0 |
| SEC Matched Records | 7,093 |

## Classification Results

| Category | Records |
|---|---:|
| Eligible Stock Candidates | 5,445 |
| ETFs | 5,832 |
| Closed-End / Investment Funds | 311 |
| REITs | 63 |
| Royalty Trusts | 7 |
| Excluded Securities | 1,597 |
| Manual Review | 119 |

## Current Status

The initial data collection, consolidation, security classification, and eligibility assignment stages have been completed.

The resulting **5,445 stock candidates** represent the preliminary universe and have not yet undergone historical data validation or liquidity filtering.

## Next Stage

### Stock Universe Validation & Data Quality Filtering

The next stage will focus on ticker validation, historical data coverage, missing-data analysis, and liquidity evaluation to determine the final trading universe used in the subsequent strategy-development stages.
