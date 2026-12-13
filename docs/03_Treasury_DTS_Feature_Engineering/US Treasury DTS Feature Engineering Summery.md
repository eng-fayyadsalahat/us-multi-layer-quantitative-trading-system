# US Treasury DTS – Feature Engineering Summary

### Objective

Transform validated US Treasury Daily Treasury Statement (DTS) data into structured daily economic features for integration with US stock and market datasets.

### Input Data

Two official Treasury datasets were used:

- Operating Cash Balance.
- Deposits and Withdrawals of Operating Cash.

The resulting feature dataset covers April 18, 2022, through November 27, 2026.

### Processing

The pipeline extracted:

- Daily TGA closing balances using `open_today_bal`.
- Aggregate daily Treasury deposits.
- Aggregate daily Treasury withdrawals.
- Net Treasury cash flow.

Aggregate transaction records were used exclusively to prevent double counting.

### Generated Features

A total of 16 features were created, covering:

- TGA closing balance and daily changes.
- Five- and twenty-observation balance changes.
- Daily deposits and withdrawals.
- Net Treasury cash flow.
- Rolling deposit, withdrawal, and net-flow indicators.

### Final Dataset

**Output:** `data/processed/economic/treasury_daily_features.csv`

| Metric | Result |
|---|---:|
| Observations | 1,156 |
| Columns | 17 |
| Treasury features | 16 |
| Duplicate dates | 0 |
| Infinite values | 0 |
| Calculation mismatches | 0 |
| Validation status | Success |

Expected missing values at the beginning of rolling calculations were preserved.

### Bias Prevention

The original publication date was retained. A conservative temporal alignment procedure will be applied during market integration to ensure that no Treasury information is used before it becomes available.

### Final Status

**Treasury data collection: Completed.**

**Quality audit: Passed.**

**Feature engineering: Completed successfully.**

**Next stage: Temporal alignment and integration with US market data.**
