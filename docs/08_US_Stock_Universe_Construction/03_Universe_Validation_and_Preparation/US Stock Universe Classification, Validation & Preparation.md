# US Stock Universe Classification, Validation & Preparation

## 1. Overview

This stage focused on transforming the initially collected US securities universe into a structured, validated, and analysis-ready stock master dataset.

The process covered four main activities:

1. Security classification and preliminary eligibility assessment.
2. Historical market data collection and ticker validation.
3. Data quality and liquidity assessment.
4. Dataset integration, auditing, and master dataset preparation.

The objective was to preserve a broad stock universe while identifying data limitations and preparing a reliable foundation for subsequent market analysis, sector rotation, and quantitative trading strategies.

A key design decision was to avoid prematurely excluding stocks based on liquidity, historical coverage, or data availability. These factors will be evaluated later according to the requirements of each trading strategy.

---

## 2. Stock Universe Classification

### 2.1 Input Dataset

The classification process used the previously collected stock universe:

`data/processed/us_stock_universe_raw.csv`

Initial dataset statistics:

| Metric | Value |
|---|---:|
| Total records | 13,309 |
| Unique symbols | 13,308 |
| Missing symbols | 1 |
| SEC matched records | 7,093 |
| SEC unmatched records | 6,216 |

The dataset combined security listings from Nasdaq Trader and company information from the SEC.

### 2.2 Classification Methodology

A classification script was developed to identify security types using available listing information, company names, and ticker-specific exceptions.

The classification process distinguished between:

- Common stocks and different classes of common equity.
- Ordinary shares and registered shares.
- ADRs and ADSs.
- REITs and equity-related real estate securities.
- Royalty trusts.
- Closed-end and investment funds.
- ETFs.
- Preferred stocks.
- Warrants, rights, and units.
- Debt securities.
- ETNs and structured products.
- Other securities requiring manual review.

Special ticker lists and exception rules were incorporated to reduce incorrect classification.

Importantly, ADRs, different common-stock classes, and REITs were not automatically excluded from the candidate universe.

### 2.3 Eligibility Policy

Each security was assigned one of four preliminary eligibility statuses:

| Status | Description |
|---|---|
| Eligible | Potential candidates for the primary stock universe |
| Separate | Securities retained in separate datasets |
| Exclude | Securities outside the intended common-equity universe |
| Review | Securities requiring additional investigation |

The classification policy was intentionally conservative.

For example, warrants, rights, units, preferred stocks, and debt securities were excluded from the primary common-stock candidate list. ETFs, closed-end funds, and royalty trusts were retained separately.

### 2.4 Classification Results

| Output Category | Records |
|---|---:|
| Common Stock Candidates | 5,445 |
| ETFs | 5,832 |
| Closed-End / Investment Funds | 311 |
| Royalty Trusts | 7 |
| Excluded Securities | 1,597 |
| Securities Requiring Review | 119 |
| **Total Classified Records** | **13,309** |

The primary candidate dataset contained 5,445 securities.

These securities were considered preliminary candidates, not confirmed tradable stocks.

Some classification categories, particularly closed-end funds and REITs, were based partly on name patterns and explicit ticker exceptions. Therefore, their classification should be treated as preliminary rather than as a definitive legal security classification.

### 2.5 Classification Outputs

The classification process generated:

- `us_stock_universe_classified.csv`
- `us_common_stock_candidates.csv`
- `us_etf_universe.csv`
- `us_closed_end_funds.csv`
- `us_royalty_trusts.csv`
- `us_reit_universe.csv`
- `excluded_securities.csv`
- `securities_requiring_review.csv`

---

## 3. Historical Stock Data Validation

### 3.1 Objective

The next stage evaluated the historical data availability of the 5,445 common-stock candidates.

Yahoo Finance was used to collect five years of daily historical market data.

The validation process evaluated:

- Ticker availability.
- Historical trading coverage.
- Missing market observations.
- Price and volume validity.
- Duplicate dates.
- OHLC consistency.
- Trading liquidity.

No minimum liquidity or historical coverage threshold was applied to remove stocks at this stage.

### 3.2 Data Collection Configuration

| Parameter | Configuration |
|---|---|
| Data Source | Yahoo Finance |
| Historical Period | 5 years |
| Data Frequency | Daily |
| Reference Calendar | SPY |
| Initial Candidates | 5,445 |
| Primary Ticker Format | Original Yahoo Finance ticker |
| Fallback Format | Replace `.` with `-` |

A separate reference trading calendar based on SPY was used to evaluate historical completeness.

This avoided treating dates outside a stock's actual listing period as missing observations.

For each ticker, completeness was calculated between its first and last valid trading observations.

The calculation was:

`Data Completeness (%) = Valid Close Observations / Expected Reference Trading Sessions × 100`

Pre-listing and post-last-trading dates were excluded from the denominator.

### 3.3 Historical Validation Results

| Metric | Result |
|---|---:|
| Initial Candidates | 5,445 |
| Tickers with Historical Data | 5,423 |
| Valid Tickers | 5,403 |
| Limited-History Tickers | 20 |
| Tickers with No Data | 22 |
| Average Data Completeness | 99.9982% |
| Median Data Completeness | 100% |
| Tickers with 100% Completeness | 5,396 |

The distinction between valid tickers and tickers with historical data is important.

The 5,403 valid tickers include 20 tickers classified as having limited historical coverage. A total of 5,423 tickers returned historical data.

The 22 tickers without historical data were retained in the overall stock universe.

### 3.4 Historical Data Storage

Historical data was stored in compressed CSV batches to avoid creating an unnecessarily large single file.

The directory structure was:

`data/raw/stocks/historical_v2/`

It contained separate batch and fallback data files.

This structure allows historical data to be reused in subsequent processing stages without repeatedly downloading the entire universe.

---

## 4. Data Quality Assessment

### 4.1 Quality Checks

The validation process examined the following conditions:

| Check | Purpose |
|---|---|
| Missing Close | Identify missing closing prices |
| Missing Adjusted Close | Identify missing adjusted prices |
| Missing Volume | Identify missing trading volume |
| Duplicate Dates | Detect duplicate daily observations |
| Non-Positive Close | Identify invalid closing prices |
| Negative Volume | Detect invalid volume values |
| Zero Volume | Identify sessions with no reported trading volume |
| Invalid OHLC | Check price consistency |

### 4.2 Data Quality Results

| Metric | Result |
|---|---:|
| Missing Close Observations | 78 |
| Missing Adjusted Close Observations | 78 |
| Missing Volume Observations | 78 |
| Duplicate Dates | 0 |
| Non-Positive Close Observations | 0 |
| Negative Volume Observations | 0 |
| Invalid OHLC Observations | 0 |
| Zero-Volume Days | 101,252 |

The number of missing price and volume observations was relatively small compared with the collected historical dataset.

No duplicate dates, non-positive closing prices, negative volume values, or invalid OHLC relationships were detected.

Zero-volume observations required additional investigation because they were concentrated among a subset of stocks.

### 4.3 Zero-Volume Investigation

A separate investigation examined stocks with zero-volume trading sessions.

A total of 1,240 stocks had at least one zero-volume day.

Their zero-volume distribution was:

| Metric | Result |
|---|---:|
| Stocks with Zero-Volume Days | 1,240 |
| Average Zero-Volume Days | 81.65 |
| Median Zero-Volume Days | 25 |
| 75th Percentile | 96 |
| 90th Percentile | 232 |
| 95th Percentile | 346 |
| Maximum | 1,023 |

The stocks were grouped into liquidity-related categories:

| Category | Stocks | Share of Stocks |
|---|---:|---:|
| No Zero-Volume Days | 4,183 | 77.13% |
| Low (0–5%) | 639 | 11.78% |
| Moderate (5–20%) | 254 | 4.68% |
| High (20–50%) | 285 | 5.26% |
| Very High (>50%) | 62 | 1.14% |

The investigation showed that zero-volume observations were concentrated in a relatively small group of securities.

Some stocks exhibited high average dollar volume despite a zero median dollar volume. This demonstrated that average liquidity alone could be misleading due to highly skewed trading activity.

Consequently, median daily dollar volume was retained as an important liquidity measure for future tradability assessment.

No stocks were removed based on zero-volume observations at this stage.

---

## 5. Liquidity Assessment

Liquidity was measured using two dollar-volume indicators:

- Average Daily Dollar Volume.
- Median Daily Dollar Volume.

The calculation was based on:

`Dollar Volume = Close × Volume`

The median daily dollar volume was particularly useful for identifying stocks whose trading activity was inconsistent or dominated by a small number of unusually active sessions.

The median across the collected stocks was:

| Metric | Median Across Stocks |
|---|---:|
| Average Daily Dollar Volume | $5,956,473.36 |
| Median Daily Dollar Volume | $2,913,985.93 |

These values describe the cross-sectional distribution of the stock-level liquidity metrics. They are not the average or median of all individual daily observations combined.

No liquidity exclusion threshold was applied.

Liquidity will be evaluated later when determining which stocks are suitable for each strategy, considering trading frequency, transaction costs, position sizes, and execution assumptions.

---

## 6. Dataset Integration

### 6.1 Objective

After historical validation and liquidity assessment, the resulting reports were integrated into a single dataset.

The original candidate dataset was used as the base table:

`data/processed/us_common_stock_candidates.csv`

The following datasets were merged using `Original_Symbol`:

- `stock_validation_results.csv`
- `stock_data_quality_report.csv`
- `stock_liquidity_report.csv`

A left join was used to preserve every original candidate.

One-to-one merge validation was applied to avoid accidental row multiplication.

### 6.2 Integration Results

| Dataset | Rows | Matched Records |
|---|---:|---:|
| Base Candidate Dataset | 5,445 | — |
| Validation Results | 5,445 | 5,445 |
| Data Quality Report | 5,445 | 5,445 |
| Liquidity Report | 5,445 | 5,445 |

The merged dataset contained:

| Metric | Result |
|---|---:|
| Total Rows | 5,445 |
| Total Columns | 60 |
| Unique Symbols | 5,445 |
| Unmatched Records | 0 |
| Removed Stocks | 0 |

The integration preserved all candidate stocks and all source information.

The resulting file was:

`data/processed/us_stock_universe_validated.csv`

A merge audit file was also generated:

`data/processed/stock_universe_merge_audit.json`

---

## 7. Unified Dataset Audit

A separate audit was performed on the integrated dataset.

The audit examined:

- Column inventory and data types.
- Missing values.
- Duplicate rows and symbols.
- Validation status distribution.
- Stocks without historical data.
- Stocks with limited historical coverage.
- Zero-volume percentages.

### 7.1 Validation Status Distribution

| Status | Stocks | Percentage |
|---|---:|---:|
| Valid | 5,403 | 99.23% |
| No Data | 22 | 0.40% |
| Limited History | 20 | 0.37% |
| **Total** | **5,445** | **100%** |

### 7.2 Missing-Value Investigation

The audit initially identified missing values in several columns.

Further investigation showed that many missing values were related to the original source structure rather than failed data collection.

For example:

- Nasdaq-specific listing fields were populated only for records originating from the corresponding Nasdaq Trader listing file.
- `SEC_Exchange` was missing for 33 securities.
- Historical dates and liquidity metrics were missing for the 22 securities without historical data.
- `Exclusion_Reason` was entirely empty in the preliminary eligible candidate dataset.

These findings were considered before preparing the final master dataset.

### 7.3 Exchange Metadata Investigation

Three exchange-related sources were compared:

- `Listing_Exchange`
- `Exchange`
- `SEC_Exchange`

The SEC exchange distribution was:

| Exchange | Stocks |
|---|---:|
| Nasdaq | 3,376 |
| NYSE | 2,029 |
| TXSE | 6 |
| CBOE | 1 |
| Missing | 33 |

A canonical exchange field was created by prioritizing standardized SEC exchange information and using listing metadata as a fallback.

The final distribution was:

| Canonical Exchange | Stocks |
|---|---:|
| NASDAQ | 3,385 |
| NYSE | 2,053 |
| Texas Exchange | 6 |
| CBOE | 1 |
| **Total** | **5,445** |

All 33 securities with missing SEC exchange information were assigned an exchange using the available listing metadata.

The final dataset contained no missing canonical exchange values.

A cross-tabulation confirmed that all non-missing SEC exchange values were mapped consistently.

---

## 8. Master Dataset Preparation

### 8.1 Confirmed Duplicate Features

The audit identified two pairs of duplicated liquidity features:

| Original Feature | Duplicate Feature |
|---|---|
| `Average_Daily_Dollar_Volume` | `Average_Daily_Dollar_Volume_liquidity` |
| `Median_Daily_Dollar_Volume` | `Median_Daily_Dollar_Volume_liquidity` |

Both pairs were confirmed to be exactly identical.

For each pair:

- Both columns contained 5,423 non-null values.
- Maximum absolute difference was zero.
- The columns were identical across the dataset.

Only the duplicate suffixed columns were removed from the prepared master dataset.

The original validated dataset remained unchanged.

### 8.2 Empty Column Removal

The `Exclusion_Reason` column contained no non-null values across the 5,445 candidate records.

It was therefore removed from the prepared analytical dataset.

### 8.3 Canonical Exchange Creation

A unified field named `Canonical_Exchange` was created.

The process:

1. Standardized SEC exchange names.
2. Used SEC information whenever available.
3. Applied listing-source fallback mappings when SEC information was missing.
4. Preserved the original exchange-source columns for traceability.

### 8.4 Final Master Dataset

The prepared dataset was saved as:

`data/processed/us_stock_universe_master.csv`

Final results:

| Metric | Before Preparation | After Preparation |
|---|---:|---:|
| Rows | 5,445 | 5,445 |
| Columns | 60 | 58 |
| Unique Symbols | 5,445 | 5,445 |
| Missing Canonical Exchange | Not available | 0 |

No stocks were removed during master dataset preparation.

The two removed columns were confirmed duplicates, and the third removed column was entirely empty.

---

## 9. Final Output Files

The main outputs from this stage include:

### Classification

- `us_stock_universe_classified.csv`
- `us_common_stock_candidates.csv`
- `us_etf_universe.csv`
- `us_closed_end_funds.csv`
- `us_royalty_trusts.csv`
- `us_reit_universe.csv`
- `excluded_securities.csv`
- `securities_requiring_review.csv`

### Historical Validation and Quality

- `stock_validation_results.csv`
- `valid_stock_candidates.csv`
- `invalid_stock_tickers.csv`
- `stock_data_quality_report.csv`
- `stock_liquidity_report.csv`
- `stock_validation_summary.json`

### Integration and Audit

- `us_stock_universe_validated.csv`
- `stock_universe_merge_audit.json`
- `stock_column_inventory.csv`
- `stock_missing_data_report.csv`
- `stock_validation_status_distribution.csv`
- `stocks_without_historical_data.csv`
- `stocks_with_limited_history.csv`
- `stock_universe_final_audit.json`

### Final Master Dataset

- `us_stock_universe_master.csv`

---

## 10. Methodological Decisions and Limitations

Several decisions were made to preserve flexibility and avoid premature filtering.

1. **No early liquidity filtering:** Low-liquidity stocks were retained for further evaluation.
2. **No early historical coverage filtering:** Stocks with limited historical data were retained.
3. **No removal of stocks without data:** The 22 tickers without historical data remain documented in the master universe.
4. **Source traceability:** Original exchange and listing metadata were preserved.
5. **Duplicate removal only after verification:** Features were removed only after exact equality was confirmed.
6. **Separate validation and preparation datasets:** The integrated validated dataset was preserved unchanged.
7. **Preliminary security classification:** Some name-based categories may require further review.
8. **Survivorship bias:** The universe was constructed primarily from currently available listing information. Therefore, this process does not eliminate survivorship bias. Historical delisted and inactive securities may be missing.

The master dataset should therefore be considered a structured candidate universe rather than a complete historical representation of all US-listed securities.

---

## 11. Conclusion

The stock universe preparation stage successfully transformed 13,309 initially collected security records into a structured set of 5,445 preliminary common-stock candidates.

Historical data was collected and evaluated for 5,423 tickers, with high average data completeness. Data quality checks found no duplicate dates, invalid OHLC relationships, non-positive closing prices, or negative volume observations.

A separate liquidity investigation identified a subset of stocks with frequent zero-volume sessions, providing useful information for later tradability assessment.

All validation, quality, and liquidity reports were successfully integrated without losing candidate stocks.

Finally, duplicate features and an entirely empty column were removed from the analytical master dataset, and a canonical exchange field was created.

The final output is a 5,445-row, 58-column master dataset:

`data/processed/us_stock_universe_master.csv`

This dataset provides the foundation for the next project stage: collecting US market and sector data, constructing market regime indicators, and developing the proposed quantitative trading strategies.
