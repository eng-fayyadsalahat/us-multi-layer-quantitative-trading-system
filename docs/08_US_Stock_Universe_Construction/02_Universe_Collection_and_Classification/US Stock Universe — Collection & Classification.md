# US Stock Universe — Collection & Classification

## 1. Project Overview

The objective of this stage is to construct a comprehensive universe of US-listed securities and identify potential candidates for the quantitative trading strategies planned for this project.

Rather than relying on a predefined list of stocks, the process begins with collecting securities from multiple listing sources, consolidating the records, and classifying them according to their security types and suitability for equity-based trading strategies.

This approach provides a broad initial universe while reducing the inclusion of instruments that are not suitable for the planned trading strategies.

---

## 2. Data Sources

The initial universe was constructed using the following sources:

| Source | Description |
|---|---|
| Nasdaq Listed | Securities listed on Nasdaq |
| Other Listed Securities | Securities listed on other US exchanges covered by Nasdaq Trader |
| SEC Company Tickers | Company identifiers, ticker symbols, and exchange information from the SEC |

These sources provide complementary listing and company information, allowing the construction of a consolidated US securities universe.

---

## 3. Initial Data Collection

The collected records were consolidated into a single dataset representing the initial stock universe.

| Metric | Result |
|---|---:|
| Total Records | 13,309 |
| Unique Symbols | 13,308 |
| Missing Symbols | 1 |
| Cross-Source Duplicate Records | 0 |
| SEC Matched Records | 7,093 |
| SEC Unmatched Records | 6,216 |

The initial dataset contained 13,309 records collected from the available listing sources.

The consolidated dataset was examined for duplicate records and missing ticker symbols. No cross-source duplicate records were identified, while one record was found to have a missing symbol.

SEC company information was matched against the collected securities to enrich the dataset with company identifiers and exchange information wherever a match was available.

---

## 4. Security Classification

A rule-based classification system was developed to categorize securities using available listing fields and company/security names.

The classification process prioritizes explicit security characteristics, such as ETF flags and test-security indicators, before applying name-based classification rules.

### Classification Categories

| Security Category | Records |
|---|---:|
| ETF | 5,832 |
| Common Stock | 3,589 |
| Ordinary Shares | 904 |
| Class A/B/C Common Equity | 549 |
| Warrant | 453 |
| Preferred Stock | 453 |
| ADR / ADS | 319 |
| Unit | 311 |
| Closed-End / Investment Fund | 311 |
| Debt Security | 187 |
| Right | 140 |
| Equity - Unspecified | 73 |
| REIT / Equity | 63 |
| Test Security | 36 |
| Fund / Trust - Review | 34 |
| Subordinate Voting Shares | 17 |
| ETN / Structured Product | 12 |
| Depositary Shares - Review | 11 |
| Royalty Trust | 7 |
| Registered Shares | 5 |
| Partnership Interest | 3 |
| **Total** | **13,309** |

### Classification Approach

The classification system incorporates several layers of rules:

**1. Source-provided indicators**
- ETF flag
- Test Issue flag
- NextShares indicator

**2. Security-name pattern matching**

Security names are examined for terms associated with specific instrument types, including:

- Common Stock
- Ordinary Shares
- Preferred Securities
- Warrants
- Rights
- Units
- Bonds
- Notes
- Depositary Shares
- Partnership Interests

**3. Special classification rules**

Additional rules were introduced to identify specific categories that require more careful treatment:

- REIT / Equity
- Royalty Trust
- Closed-End / Investment Fund

These categories use a combination of predefined ticker lists and name-based patterns.

**4. Review categories**

Securities that cannot be confidently classified are retained in review categories rather than being automatically included or excluded.

Examples include:

- Fund / Trust - Review
- Depositary Shares - Review
- Equity - Unspecified

This approach reduces the risk of incorrectly excluding potentially eligible securities.

---

## 5. Eligibility Classification

After determining the security type, each record was assigned an eligibility status indicating how it should be handled within the project.

| Eligibility Status | Description |
|---|---|
| Eligible | Candidate for the primary stock universe |
| Separate | Retained in a separate universe |
| Exclude | Excluded from the primary universe |
| Review | Requires further investigation |

### Eligibility Results

| Status | Records | Percentage |
|---|---:|---:|
| Eligible | 5,445 | 40.90% |
| Separate | 6,148 | 46.19% |
| Exclude | 1,597 | 12.00% |
| Review | 119 | 0.89% |
| **Total** | **13,309** | **100.00%** |

---

## 6. Separate Investment Universes

Certain securities were retained in separate datasets instead of being included in the primary stock candidates dataset.

| Category | Records |
|---|---:|
| ETFs | 5,832 |
| Closed-End / Investment Funds | 311 |
| Royalty Trusts | 7 |
| **Total Separate** | **6,148** |

### ETFs

Exchange-Traded Funds were separated from individual stocks because they represent diversified investment instruments rather than individual operating companies.

They may be useful in future stages for:

- Market timing
- Sector analysis
- Market benchmarking
- Sector rotation strategies

### Closed-End / Investment Funds

Closed-end funds and other identified investment funds were separated to avoid mixing fund-level investment performance with individual company performance.

### Royalty Trusts

Royalty Trusts were isolated due to their distinct business and income structures, which differ from conventional operating companies.

### REITs

REITs were retained as eligible stock candidates while being assigned a separate classification.

This allows real estate equities to remain available for quantitative strategies without losing the ability to analyze them separately.

---

## 7. Output Files

All processed datasets were saved under:

`data/processed/`

| File | Description |
|---|---|
| `us_stock_universe_classified.csv` | Complete universe with security classification and eligibility status |
| `us_common_stock_candidates.csv` | Eligible stock candidates, including REITs |
| `us_etf_universe.csv` | ETF universe |
| `us_closed_end_funds.csv` | Closed-end and investment funds |
| `us_royalty_trusts.csv` | Royalty Trusts |
| `us_reit_universe.csv` | REIT universe |
| `excluded_securities.csv` | Excluded securities |
| `securities_requiring_review.csv` | Securities requiring manual review |

---

## 8. Limitations

Despite completing the initial collection and classification process, the universe is not yet the final trading universe.

The current limitations include:

- Classification relies partially on security names, which may introduce classification errors.
- Some ticker symbols may not be supported by the selected market-data provider.
- Historical data availability varies across securities.
- Some stocks may have insufficient trading liquidity.
- Using current listing data does not fully eliminate survivorship bias.
- Certain fund, trust, and REIT classifications require additional validation.

These limitations will be addressed in the subsequent data-validation and filtering stage.

---

## 9. Conclusion

The initial US stock universe was successfully constructed using multiple listing sources, consolidated into a single dataset, and classified according to security type and trading-universe eligibility.

The classification process identified **5,445 eligible stock candidates**, while maintaining separate datasets for ETFs, closed-end funds, and royalty trusts.

This universe represents the initial candidate pool for the project. The next stage will focus on validating ticker symbols, historical data coverage, data quality, and liquidity before establishing the final trading universe.

---

## 10. Next Stage

### Stock Universe Validation & Data Quality Filtering

The next stage will evaluate the eligible stock candidates based on:

- Ticker validity
- Historical data availability
- Data coverage and listing history
- Missing-value analysis
- Trading liquidity
- Data-provider compatibility

The final universe size will be determined by the results of these filters rather than by a predefined target number of stocks.
