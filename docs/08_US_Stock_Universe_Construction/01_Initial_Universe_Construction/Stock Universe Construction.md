# US Multi-Layer Quantitative Trading System
## Detailed Progress Report — Phase 1: Stock Universe Construction

### 1. Introduction

The first development phase of the US Multi-Layer Quantitative Trading System focused on establishing a comprehensive initial universe of securities listed in the United States.

A reliable stock universe is a fundamental requirement for quantitative trading research. The quality and coverage of the selected securities directly affect subsequent market analysis, sector rotation, pairs trading, statistical arbitrage, and machine learning experiments.

The objective of this phase was to collect securities from multiple sources, consolidate their information, enrich company records using SEC metadata, and evaluate the initial dataset's quality before applying eligibility filters.

### 2. Data Collection

Three primary data files were collected.

| Source | File | Records |
|---|---|---:|
| Nasdaq Trader | `nasdaqlisted.txt` | 5,608 |
| Nasdaq Trader | `otherlisted.txt` | 7,701 |
| SEC | `company_tickers_exchange.json` | 10,400 |

#### 2.1 Nasdaq Trader

Two files were downloaded from the official Nasdaq Trader Symbol Directory:

- `nasdaqlisted.txt`: Contains securities listed on Nasdaq.
- `otherlisted.txt`: Contains securities listed on other participating US exchanges.

The files provide information such as:

- Trading symbols.
- Security names.
- Exchange identifiers.
- ETF classification.
- Test issue indicators.
- Additional listing attributes.

The original TXT files were preserved to maintain the raw data layer.

#### 2.2 SEC Company Metadata

The SEC `company_tickers_exchange.json` dataset was collected to enrich the stock universe with additional company information.

Its original structure contains two main elements:

- `fields`: Defines the column names.
- `data`: Contains the corresponding records.

The dataset provides:

- Central Index Key (CIK).
- Company name.
- Ticker symbol.
- Exchange information.

An initial conversion attempt using `pandas.read_json()` resulted in a `ValueError` because the JSON structure does not represent a conventional column-oriented DataFrame.

This was resolved by loading the file using Python's built-in `json` library and constructing the DataFrame explicitly using the `fields` and `data` elements.

### 3. Data Organization

The project adopted a separation between raw source files and processed datasets.

```text
data/
│
├── raw/
│   └── stocks/
│       ├── nasdaqlisted.txt
│       ├── otherlisted.txt
│       └── company_tickers_exchange.json
│
└── processed/
    ├── nasdaqlisted.csv
    ├── otherlisted.csv
    ├── sec_companies.csv
    └── us_stock_universe_raw.csv
```

This organization preserves the original source data while allowing subsequent processing steps to be reproduced independently.

### 4. Data Integration

A Python processing script, `build_stock_universe.py`, was developed to automate the initial integration workflow.

The script performs the following operations:

1. Reads the Nasdaq Trader TXT files.
2. Loads the SEC JSON dataset.
3. Standardizes selected column names.
4. Normalizes ticker symbols for matching.
5. Adds source information to distinguish Nasdaq and Other Listed records.
6. Combines the two Nasdaq Trader datasets.
7. Checks missing symbols and cross-source duplicates.
8. Enriches the combined dataset using SEC information.
9. Creates a separate Yahoo Finance ticker field for future symbol conversion.
10. Exports the resulting datasets into CSV format.

#### SEC Integration Method

The Nasdaq Trader records were used as the primary stock universe.

SEC information was integrated using a left join based on the normalized ticker symbol.

This approach ensures that:

- All original Nasdaq Trader records are preserved.
- SEC metadata is added when a matching ticker exists.
- SEC records are not independently appended to the universe.
- Missing SEC information does not automatically exclude a security.

### 5. Initial Data Quality Assessment

After integration, the resulting dataset contained:

| Metric | Result |
|---|---:|
| Total records | 13,309 |
| Unique symbols | 13,308 |
| Missing symbols | 1 |
| Cross-source duplicate records | 0 |
| SEC matched records | 7,093 |
| SEC unmatched records | 6,216 |

The initial integration did not increase the number of records because SEC was used as an enrichment source rather than an additional universe source.

#### 5.1 Source Distribution

| Source | Records |
|---|---:|
| Nasdaq | 5,608 |
| Other Listed | 7,701 |
| **Total** | **13,309** |

No duplicate ticker symbols were identified between the two Nasdaq Trader sources in the initial combined dataset.

#### 5.2 Missing Symbol

One record was found without a ticker symbol:

- Company: Nano Labs Ltd - Class A Ordinary Shares
- Source: Nasdaq

The record was preserved rather than deleted because its missing symbol requires further investigation.

#### 5.3 SEC Matching Results

A total of 7,093 records were successfully matched with SEC metadata, while 6,216 records had no corresponding SEC match.

Two matched records also had missing SEC exchange information.

This distinction is important: a missing exchange value does not necessarily indicate a failed SEC match.

The SEC exchange distribution included:

| SEC Exchange | Records |
|---|---:|
| Nasdaq | 4,318 |
| NYSE | 2,718 |
| CBOE | 44 |
| TXSE | 11 |
| Missing | 6,218 |

Missing SEC exchange information was retained without attempting to infer or fabricate exchange values.

### 6. Preliminary Security Classification Analysis

The Nasdaq Trader files provide useful indicators for distinguishing ETFs and test issues.

The initial distribution was:

| Security Type | Records |
|---|---:|
| ETF | 5,832 |
| Non-ETF | 7,477 |
| Test Issues | 38 |
| Non-Test Issues | 13,271 |

A cross-tabulation of ETF and Test Issue attributes produced:

| ETF | Test Issue = N | Test Issue = Y | Total |
|---|---:|---:|---:|
| N | 7,441 | 36 | 7,477 |
| Y | 5,830 | 2 | 5,832 |
| **Total** | **13,271** | **38** | **13,309** |

These results provide an initial basis for security classification.

However, non-ETF securities cannot automatically be considered common stocks. The dataset may also contain preferred securities, warrants, units, rights, bonds, notes, and other instruments.

Therefore, no final eligibility decisions have been applied at this stage.

### 7. Important Data Handling Decisions

Several methodological decisions were established during this phase:

**Preservation of original data**

Raw source files remain unchanged to maintain traceability and reproducibility.

**No premature filtering**

Securities have not been removed solely because of missing SEC information or incomplete metadata.

**Separate ETF universe**

ETFs will be retained in a separate dataset because they may be useful for sector analysis, market timing, and benchmark construction.

**Preservation of ADRs**

American Depositary Receipts will not be automatically excluded because they can represent eligible US-listed trading instruments.

**No artificial ticker conversion**

Original ticker symbols will be preserved. Any Yahoo Finance-specific symbol conversion will be handled in a separate field.

**Explicit exclusion records**

Future filtering operations will record both the eligibility status and the reason for exclusion.

### 8. Challenges and Resolutions

| Challenge | Resolution |
|---|---|
| SEC JSON structure incompatible with direct DataFrame loading | Used `json.load()` and constructed the DataFrame using `fields` and `data` |
| Different column names across Nasdaq Trader files | Standardized selected column names |
| Missing SEC metadata | Preserved unmatched records |
| Missing exchange information | Retained missing values without guessing |
| Potential duplicate symbols | Checked cross-source duplicates |
| Different ticker conventions across providers | Preserved original symbols and planned a separate provider-specific ticker field |

### 9. Current Deliverables

The following components have been completed:

- Collection of Nasdaq Trader listing files.
- Collection of SEC company metadata.
- Preservation of raw source files.
- Initial source standardization.
- Integration of Nasdaq and Other Listed records.
- SEC metadata enrichment.
- Initial data quality assessment.
- Preliminary ETF and Test Issue analysis.
- Export of the integrated dataset.

The main output is:

`data/processed/us_stock_universe_raw.csv`

### 10. Remaining Work

The next development phase will focus on security classification and eligibility filtering.

Planned tasks include:

1. Classifying common stocks, ADRs, ETFs, preferred securities, warrants, units, rights, and debt instruments.
2. Separating eligible stock candidates from ETFs and excluded securities.
3. Recording exclusion reasons.
4. Investigating the missing ticker record.
5. Reviewing exchange identifiers and their official mappings.
6. Converting ticker symbols to provider-specific formats where necessary.
7. Collecting historical price and volume data.
8. Applying historical coverage and liquidity filters.

After completing these steps, the project will proceed to market data integration, feature engineering, exploratory data analysis, modeling, and trading strategy development.

### 11. Conclusion

The initial stock universe construction phase successfully consolidated 13,309 records from Nasdaq Trader's two listing datasets and enriched them with SEC company metadata.

The resulting dataset provides a structured foundation for the subsequent quantitative research stages.

Importantly, the initial workflow prioritizes data preservation, traceability, and transparent quality assessment rather than applying premature filtering decisions.

This establishes a reproducible starting point for developing the project's multi-layer quantitative trading strategies.




# US Multi-Layer Quantitative Trading System
## Progress Summary — Phase 1

### Objective

Establish an initial US-listed securities universe by collecting, integrating, and validating listing information from Nasdaq Trader and SEC.

### Data Sources

| Source | Records |
|---|---:|
| Nasdaq Trader — Nasdaq Listed | 5,608 |
| Nasdaq Trader — Other Listed | 7,701 |
| SEC — Company Tickers & Exchanges | 10,400 |

### Completed Work

- Downloaded and preserved the original Nasdaq Trader TXT files.
- Collected SEC company metadata in JSON format.
- Converted and standardized the source datasets.
- Combined Nasdaq and Other Listed securities.
- Enriched the combined dataset with SEC company information.
- Checked missing symbols and cross-source duplicates.
- Evaluated SEC matching coverage.
- Analyzed ETF and Test Issue distributions.
- Exported the preliminary integrated universe.

### Initial Results

| Metric | Result |
|---|---:|
| Total integrated records | 13,309 |
| Unique symbols | 13,308 |
| Missing symbols | 1 |
| Cross-source duplicates | 0 |
| SEC matched records | 7,093 |
| SEC unmatched records | 6,216 |
| ETFs | 5,832 |
| Non-ETFs | 7,477 |
| Test Issues | 38 |

### Main Output

`data/processed/us_stock_universe_raw.csv`

### Important Decisions

- Original source files are preserved.
- SEC is used for metadata enrichment, not as an additional source of universe records.
- Missing SEC information does not automatically disqualify a security.
- ETFs are retained for separate market and sector analysis.
- ADRs are not automatically excluded.
- No final security filtering has been applied yet.

### Next Steps

1. Implement comprehensive security classification.
2. Separate common stock candidates, ETFs, and excluded instruments.
3. Record exclusion reasons.
4. Resolve the missing ticker record.
5. Validate exchange identifiers.
6. Collect historical prices and volume.
7. Apply liquidity and historical coverage filters.

### Current Status

**Phase 1 — Initial Stock Universe Construction: Completed.**

**Phase 2 — Security Classification & Eligibility Filtering: Next.**




