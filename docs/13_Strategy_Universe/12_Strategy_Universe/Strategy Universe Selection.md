# Strategy Universe Selection
## Detailed Technical Report

**Stage:** 12 — Strategy Universe Selection  
**Status:** APPROVED  
**Selection Date:** 2026-11-30  
**Target Universe Size:** 400 stocks  
**Final Selected Stocks:** 400  
**Validation Status:** PASS

---

## 1. Executive Overview

This stage established a dedicated strategy-specific stock universe containing 400 selected US-listed stocks.

The selection process focused on:

- Historical data quality.
- Trading liquidity.
- Company uniqueness.
- Sector classification.
- Positive recent average dollar volume.

The selected universe was extracted from the existing integrated feature dataset without modifying the original dataset or recalculating previously engineered features.

The final output is stored independently under:

`data/processed/strategy_universe/`

The resulting dataset contains 485,864 rows, 400 unique symbols, 1,254 dates, and 484 columns.

All final structural, coverage, and integrity checks passed.

## 2. Selection Objectives

The objectives were to:

1. Reduce the original broad stock universe to a manageable strategy-specific universe.
2. Prioritize highly liquid stocks.
3. Retain stocks with strong historical data completeness.
4. Ensure that every selected company has a sector classification.
5. Avoid selecting multiple tickers representing the same company.
6. Preserve all available historical observations for selected stocks.
7. Create independent production files without modifying existing project datasets.

The target universe size was set to 400 stocks.

## 3. Source Data

### 3.1 Stock Universe Sources

The selection process used the existing stock universe and validation outputs.

The principal selection inputs included:

- Validated stock universe.
- Stock eligibility information.
- Historical liquidity measurements.
- Historical data completeness metrics.
- SEC company identifiers.
- SEC SIC classifications.

### 3.2 Integrated Feature Dataset

The final extraction source was:

`data/processed/feature_engineering/cross_sectional_features/cross_sectional_features_integrated.parquet`

Source characteristics:

| Attribute | Value |
|---|---:|
| Columns | 483 |
| Historical coverage | 1,254 dates |
| Original stock universe | 5,437 symbols |
| Selection period end | 2026-11-30 |

The source dataset was preserved without modification.

## 4. SEC-Based Sector Classification

Company sector classification was obtained through SEC company information and SIC codes.

A custom SIC-to-sector mapping was established to align companies with 11 ETF-based sector groups.

The resulting sector groups were:

| Sector | ETF |
|---|---|
| Information Technology | XLK |
| Financials | XLF |
| Energy | XLE |
| Health Care | XLV |
| Industrials | XLI |
| Consumer Discretionary | XLY |
| Consumer Staples | XLP |
| Utilities | XLU |
| Materials | XLB |
| Real Estate | XLRE |
| Communication Services | XLC |

### Important Classification Limitation

The resulting `SEC_SIC_Sector` field represents a custom heuristic mapping based on SEC SIC classifications.

It is not an official GICS classification.

The classification methodology and its limitations must be considered when interpreting sector-level results.

One initially selected company, CTVA, remained unclassified under the applied mapping and was excluded from the final selection.

MET replaced CTVA.

The final universe contains no unclassified companies.

## 5. Selection Methodology

### 5.1 Candidate Eligibility

The candidate pool was restricted to stocks satisfying the following conditions:

- `Validation_Status_quality = Valid`
- `Eligibility_Status = Eligible`
- Positive `Latest_ADV_63D`
- Available CIK identification
- Classified `SEC_SIC_Sector`

### 5.2 Liquidity Ranking

Candidates were ranked primarily using:

`Latest_ADV_63D`

The selection process prioritized:

1. Higher 63-day average dollar volume.
2. Higher data completeness when required as a ranking tie-breaker.
3. One ticker per company.

The final universe contains the top 400 classified companies after company-level deduplication.

### 5.3 Company Deduplication

The selection process used CIK as the company identifier.

When multiple tickers represented the same company, only the ticker with the highest liquidity was retained.

This ensured:

- 400 selected tickers.
- 400 unique companies.
- No duplicate CIK values.

### 5.4 Excluded Company

CTVA was excluded because it remained unclassified.

MET became the replacement ticker.

## 6. Final Sector Allocation

The final 400-stock universe has the following distribution:

| Sector | ETF | Stocks | Allocation |
|---|---|---:|---:|
| Information Technology | XLK | 101 | 25.25% |
| Industrials | XLI | 91 | 22.75% |
| Financials | XLF | 49 | 12.25% |
| Health Care | XLV | 40 | 10.00% |
| Consumer Discretionary | XLY | 34 | 8.50% |
| Energy | XLE | 22 | 5.50% |
| Materials | XLB | 22 | 5.50% |
| Utilities | XLU | 14 | 3.50% |
| Consumer Staples | XLP | 10 | 2.50% |
| Real Estate | XLRE | 9 | 2.25% |
| Communication Services | XLC | 8 | 2.00% |
| **Total** | | **400** | **100.00%** |

No equal-sector allocation constraint was imposed.

Consequently, the distribution reflects the liquidity ranking and available classified candidates rather than an artificially balanced sector allocation.

## 7. Final Dataset Construction

### 7.1 Output Directory

`data/processed/strategy_universe/`

### 7.2 Generated Files

#### A. Strategy Dataset

`strategy_universe.parquet`

Contains all historical observations for the selected 400 stocks.

| Attribute | Value |
|---|---:|
| Rows | 485,864 |
| Unique symbols | 400 |
| Unique dates | 1,254 |
| Columns | 484 |
| File size | 321,938,557 bytes |

The original 483 columns were preserved.

One additional column was added:

`Strategy_Universe`

Its value is:

`Selected`

for every output row.

#### B. Selected Symbols

`strategy_universe_symbols.csv`

Contains the selected stock list and associated metadata, including:

- Liquidity rank.
- Original symbol.
- Company name.
- CIK.
- SEC SIC code.
- SIC description.
- SEC SIC sector.
- Sector ETF.
- Latest observation date.
- Latest 63-day average dollar volume.
- Data completeness.
- Zero-volume percentage.

The file contains exactly 400 unique symbols.

#### C. Audit Report

`strategy_universe_audit.json`

Contains the selection methodology, output metadata, validation results, sector distribution, and SHA-256 checksums.

## 8. Validation and Integrity Results

The final dataset underwent independent structural and integrity verification.

| Validation | Result |
|---|---|
| Source/output row count | PASS |
| Selected symbol coverage | PASS |
| Per-symbol row count comparison | PASS |
| Exact Date-Symbol key comparison | PASS |
| Missing Date-Symbol keys | 0 |
| Unexpected Date-Symbol keys | 0 |
| Missing symbols | 0 |
| Unexpected symbols | 0 |
| Duplicate Date-Symbol keys | 0 |
| Null key rows | 0 |
| Invalid strategy labels | 0 |
| Symbols CSV uniqueness | PASS |
| CSV-Parquet symbol agreement | PASS |
| Output schema | PASS |

### 8.1 Exact Key Coverage

The final verification compared the complete `(Date, Original_Symbol)` key set between:

- The original integrated feature dataset restricted to the selected stocks.
- The newly generated strategy dataset.

Both missing and unexpected key counts were zero.

### 8.2 Per-Symbol Historical Coverage

The number of rows for every selected symbol was compared between the source and output datasets.

All 400 symbols matched exactly.

No historical observations were removed during extraction.

## 9. SHA-256 Checksums

### Strategy Parquet

```text
8b503ebb9e6a124b05cee6f67dd201e0f074327d10f7075f6f84d1befca7a8e1
```

### Symbols CSV

```text
94bddb7f9224e6234cc15c76085181ed8beb7f16d46bea6897d140e4771c3a0d
```

These checksums provide a reproducibility reference for the generated files.

## 10. Methodological Limitations

### 10.1 End-of-Sample Liquidity Selection

The universe was selected using liquidity information from the latest available date, 2026-11-30.

Therefore, the selected 400-stock list represents an end-of-sample strategy universe.

Applying this fixed list retrospectively to earlier historical periods can introduce selection bias.

### 10.2 Survivorship and Selection Bias

The selected universe is a subset of the current available stock universe.

Historical observations for the selected stocks are preserved, but the selection procedure does not independently reconstruct the full historical membership of the investable US stock universe.

A future point-in-time universe process should account for historical membership, delisted securities, and the information available at each decision date.

### 10.3 Future Point-in-Time Strategy Universe

A separate stage is planned:

`Point-in-Time Strategy Universe`

Its purpose will be to determine historical stock eligibility using information available at each historical date.

This will be an additional processing layer over the strategy dataset and its supporting historical information.

It does not require rebuilding the original integrated dataset or recalculating the existing feature engineering stages.

The current approved dataset remains preserved as the static 400-stock strategy universe.

## 11. Final Deliverables

| Deliverable | Status |
|---|---|
| Approved 400-stock selection | COMPLETE |
| SEC SIC sector classification | COMPLETE |
| Company-level deduplication | COMPLETE |
| Independent strategy Parquet | COMPLETE |
| Strategy symbols CSV | COMPLETE |
| Strategy audit JSON | COMPLETE |
| Structural validation | PASS |
| Historical key coverage validation | PASS |
| SHA-256 generation | COMPLETE |
| User approval | APPROVED |

## 12. Final Conclusion

The Strategy Universe Selection stage successfully produced an independent 400-stock dataset designed for subsequent quantitative strategy development.

The selected universe contains 400 unique companies across all 11 mapped sectors.

The resulting Parquet dataset preserves all 485,864 historical observations corresponding to the selected stocks and retains the complete 483-column integrated feature schema, with one additional strategy membership label.

All final validation checks passed, and the output files were generated with recorded SHA-256 checksums.

**Final Stage Status: APPROVED**

The next development step can build on this dataset without repeating the original data collection, integration, or feature engineering stages.
