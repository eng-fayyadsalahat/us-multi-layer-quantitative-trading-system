# US Treasury Daily Treasury Statement (DTS)
## Data Collection, Quality Assessment, and Feature Engineering Preparation

### 1. Overview

As part of the US Multi-Layer Quantitative Trading project, the US Treasury Daily Treasury Statement (DTS) was selected as an additional economic data source.

The objective is to capture information about the US Treasury's operating cash position, deposits, and withdrawals, and investigate whether these variables can provide useful economic context for market analysis and trading strategies.

This source also expands the project's data coverage beyond Yahoo Finance and FRED.

### 2. Data Source and Collection

The data was collected from the official US Treasury Fiscal Data API.

Two datasets were downloaded:

1. **Operating Cash Balance**
   - Contains Treasury operating cash balance information.
   - Includes Treasury General Account (TGA) balances and related cash accounts.

2. **Deposits and Withdrawals of Operating Cash**
   - Contains daily Treasury deposits and withdrawals.
   - Includes transaction categories, account types, and daily, monthly, and fiscal-year amounts.

The collection period was:

- Start date: December 1, 2021
- End date: November 30, 2026
- Unique reporting dates: 1,252

### 3. Data Collection Results

Both datasets were downloaded successfully.

| Dataset | Records | Columns | Unique Dates |
|---|---:|---:|---:|
| Operating Cash Balance | 4,912 | 16 | 1,252 |
| Deposits and Withdrawals | 222,986 | 17 | 1,252 |
| **Total** | **227,898** | — | **1,252** |

The downloaded files were stored under:

`data/raw/economic/treasury_dts/`

The collection process also generated a download report and dataset manifest.

### 4. Data Quality Assessment

A dedicated validation script, `audit_treasury_dts.py`, was developed to examine:

- File availability and structure.
- Date ranges and date validity.
- Exact duplicate records.
- Composite-key uniqueness.
- Missing key fields.
- Numeric data quality.
- Missing, invalid, and infinite numeric values.
- TGA closing balance availability.

#### 4.1 Operating Cash Balance

| Quality Check | Result |
|---|---:|
| Total rows | 4,912 |
| Unique dates | 1,252 |
| Repeated dates | 3,660 |
| Exact duplicate rows | 0 |
| Duplicate composite keys | 0 |
| Missing numeric values | 4,624 |
| Status | Success |

The repeated dates are expected because multiple account types and balance records are reported for the same date. They do not represent duplicate records.

The 4,624 missing numeric values were investigated and found to be related to a structural change in the Treasury DTS reporting format.

#### 4.2 Deposits and Withdrawals

| Quality Check | Result |
|---|---:|
| Total rows | 222,986 |
| Unique dates | 1,252 |
| Repeated dates | 221,734 |
| Exact duplicate rows | 0 |
| Duplicate composite keys | 0 |
| Missing numeric values | 0 |
| Status | Success |

The large number of repeated dates is expected because the dataset contains multiple transactions and categories for each reporting date.

The initial audit identified 2,312 missing values in `transaction_catg`. Further investigation showed that these values belong exclusively to the two aggregate account types:

- Treasury General Account Total Deposits: 1,156 records.
- Treasury General Account Total Withdrawals: 1,156 records.

These records represent daily aggregate totals rather than individual transaction categories. Therefore, the missing category values are structurally expected and do not indicate missing transaction amounts.

The audit rules were updated accordingly.

### 5. TGA Closing Balance Investigation

An important issue was identified in the `operating_cash_balance` dataset.

The `close_today_bal` field was missing for all 1,156 TGA closing balance records.

Investigation of the official Treasury documentation revealed that the DTS reporting structure changed on April 18, 2022.

Following this change, the closing balance is reported in `open_today_bal` for records where:

`account_type = Treasury General Account (TGA) Closing Balance`

The extraction logic was therefore corrected to use `open_today_bal` as the authoritative TGA closing balance field.

The resulting validation was:

| Check | Result |
|---|---:|
| TGA closing balance records | 1,156 |
| Unique dates | 1,156 |
| Missing closing balances | 0 |
| Duplicate dates | 0 |
| First available date | 2022-04-18 |
| Last available date | 2026-11-27 |
| Status | Success |

This resolved the apparent missing-balance issue without modifying the original source files.

### 6. Aggregate Transaction Analysis

The deposits and withdrawals dataset contains both detailed transaction records and aggregate daily records.

To prevent double counting, the feature engineering process will use only the aggregate account types:

- `Treasury General Account Total Deposits`
- `Treasury General Account Total Withdrawals`

The selected numeric field is:

`transaction_today_amt`

The monthly and fiscal-year cumulative fields will not be summed as daily transactions.

The inspection confirmed:

| Aggregate Account Type | Records | Transaction Type |
|---|---:|---|
| Total Deposits | 1,156 | Deposits |
| Total Withdrawals | 1,156 | Withdrawals |

The daily net flow will be calculated as:

`Net_TGA_Flow = Total_Deposits - Total_Withdrawals`

Detailed transaction records will remain available in the raw dataset but will not be added to the aggregate totals.

### 7. Final Quality Audit Results

After correcting the audit logic, the final results were:

| Metric | Result |
|---|---:|
| Datasets audited | 2 |
| Successful datasets | 2 |
| Warnings | 0 |
| Failed datasets | 0 |
| Total records | 227,898 |
| Exact duplicate rows | 0 |
| Duplicate composite keys | 0 |
| Missing numeric values | 4,624 |

The remaining missing numeric values are understood and documented as a consequence of the DTS reporting structure.

Both datasets passed the revised quality audit.

### 8. Planned Treasury Features

The next processing stage is to construct a daily Treasury feature dataset.

The planned features include:

| Feature | Description |
|---|---|
| `TGA_Closing_Balance` | Daily TGA closing balance |
| `TGA_Daily_Change` | Daily change in TGA balance |
| `TGA_Pct_Change` | Daily percentage change |
| `TGA_Change_5D` | Five-observation balance change |
| `TGA_Change_20D` | Twenty-observation balance change |
| `TGA_Change_5D_Pct` | Five-observation percentage change |
| `TGA_Change_20D_Pct` | Twenty-observation percentage change |
| `Total_Deposits` | Daily aggregate Treasury deposits |
| `Total_Withdrawals` | Daily aggregate Treasury withdrawals |
| `Net_TGA_Flow` | Daily net Treasury cash flow |
| `Net_TGA_Flow_5D` | Five-observation cumulative net flow |
| `Net_TGA_Flow_20D` | Twenty-observation cumulative net flow |
| `Deposits_5D` | Five-observation cumulative deposits |
| `Withdrawals_5D` | Five-observation cumulative withdrawals |
| `Deposits_20D` | Twenty-observation cumulative deposits |
| `Withdrawals_20D` | Twenty-observation cumulative withdrawals |

### 9. Temporal Integrity and Look-Ahead Bias Prevention

A key consideration is the timing of Treasury data availability.

The Treasury DTS documentation identifies `record_date` as the publication date. The statement is generally available by 4 PM on the following business day.

Consequently, the publication date must not automatically be treated as an intraday observation date on which the information was available before market trading.

The planned integration process will:

- Preserve the original Treasury publication date.
- Respect the actual availability of published information.
- Use only previously available Treasury observations when constructing market features.
- Avoid using same-day information before it could reasonably have been accessed.
- Align Treasury features with the US trading calendar using a conservative temporal rule.

This is particularly important for preventing look-ahead bias in backtesting and model evaluation.

### 10. Files and Scripts

The main files produced during this stage include:

**Raw data:**
- `data/raw/economic/treasury_dts/operating_cash_balance.csv`
- `data/raw/economic/treasury_dts/deposits_withdrawals_operating_cash.csv`

**Scripts:**
- `scripts/download_treasury_dts.py`
- `scripts/audit_treasury_dts.py`

**Quality reports:**
- `data/processed/economic/treasury_dts_download_report.csv`
- `data/processed/economic/treasury_dts_manifest.json`
- `data/processed/economic/treasury_dts_quality_audit.csv`
- `data/processed/economic/treasury_dts_quality_summary.json`
- `data/processed/economic/treasury_dts_numeric_audit.csv`
- `data/processed/economic/treasury_dts_key_audit.csv`
- `data/processed/economic/treasury_tga_closing_balance_audit.csv`

The feature engineering script is prepared as:

- `scripts/build_treasury_features.py`

Its expected output files are:

- `data/processed/economic/treasury_daily_features.csv`
- `data/processed/economic/treasury_features_audit.json`

These feature outputs are pending execution and validation.

### 11. Conclusion

The US Treasury DTS data collection and quality assessment stages have been completed successfully.

Both source datasets passed the corrected quality audit, with no exact duplicate rows, no duplicate composite keys, and no remaining audit warnings.

The TGA closing balance field was correctly identified despite the historical reporting structure change. Daily aggregate deposits and withdrawals were also identified and validated for subsequent feature construction.

The source is now ready for the feature engineering stage, followed by careful temporal alignment with market data.

The raw data has been preserved without unnecessary deletion or imputation.
