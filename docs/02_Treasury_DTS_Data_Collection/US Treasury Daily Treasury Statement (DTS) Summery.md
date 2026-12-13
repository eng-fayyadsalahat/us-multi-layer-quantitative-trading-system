# US Treasury DTS – Executive Summary

### Objective
The US Treasury Daily Treasury Statement (DTS) was added as an additional economic data source to expand the project's macroeconomic coverage beyond Yahoo Finance and FRED.

### Data Collection
Two datasets were collected from the official US Treasury Fiscal Data API:

- Operating Cash Balance.
- Deposits and Withdrawals of Operating Cash.

**Collection period:** December 1, 2021 – November 30, 2026.

**Total collected records:** 227,898 across 1,252 unique reporting dates.

### Quality Assessment

Both datasets successfully passed the revised quality audit.

| Metric | Result |
|---|---:|
| Successful datasets | 2 / 2 |
| Failed datasets | 0 |
| Warnings | 0 |
| Exact duplicate rows | 0 |
| Duplicate composite keys | 0 |
| Total records | 227,898 |

The remaining 4,624 missing numeric values were identified as an expected consequence of a Treasury reporting structure change rather than data corruption.

### Important Data Findings

- The TGA closing balance is extracted from `open_today_bal` for the account type `Treasury General Account (TGA) Closing Balance`.
- The corrected TGA balance dataset contains 1,156 unique observations with no missing balances.
- Daily aggregate deposits and withdrawals are available through dedicated account types.
- Only aggregate daily transaction amounts will be used to prevent double counting.

### Planned Features

The next stage will construct Treasury indicators, including:

- TGA closing balance and daily changes.
- Five- and twenty-observation balance changes.
- Total daily deposits and withdrawals.
- Net Treasury cash flow.
- Rolling deposit, withdrawal, and net-flow indicators.

### Bias Prevention

Treasury publication timing will be considered during market integration. Only information available before the relevant trading decision will be used, preventing look-ahead bias.

### Final Status

**Data collection: Completed.**

**Data quality audit: Passed.**

**Feature engineering: Prepared, pending execution and validation.**

The Treasury DTS source is ready for the next processing stage.
