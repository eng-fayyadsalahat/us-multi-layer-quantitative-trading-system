# US Treasury DTS – Feature Engineering

## 1. Overview

Following the successful collection and quality assessment of the US Treasury Daily Treasury Statement (DTS) data, the next stage focused on transforming the raw Treasury datasets into structured daily economic features.

The objective was to extract meaningful indicators describing Treasury General Account (TGA) balances, daily deposits, withdrawals, and changes in Treasury cash flows.

These features will later be integrated with US stock and market data to investigate their potential contribution to market analysis and quantitative trading strategies.

## 2. Input Data

The feature engineering process used two previously validated datasets:

| Source Dataset | Description |
|---|---|
| `operating_cash_balance.csv` | Treasury operating cash balances and TGA information |
| `deposits_withdrawals_operating_cash.csv` | Daily Treasury deposits and withdrawals |

The source data was collected from the official US Treasury Fiscal Data API.

The processing period for the resulting feature dataset was:

- First available date: April 18, 2022
- Last available date: November 27, 2026
- Total observations: 1,156

The TGA closing balance series begins in April 2022 because of the historical reporting structure change identified during the data quality investigation.

## 3. TGA Closing Balance Extraction

The TGA closing balance was extracted using the following account type:

`Treasury General Account (TGA) Closing Balance`

Following the Treasury DTS reporting structure change on April 18, 2022, the closing balance is available in `open_today_bal`, rather than `close_today_bal`.

The feature engineering process therefore used `open_today_bal` as the authoritative closing balance field for these records.

The resulting series contains:

- 1,156 observations.
- 1,156 unique publication dates.
- No missing closing balances.
- No duplicate dates.

## 4. Daily Deposits and Withdrawals

To avoid double counting, the processing pipeline used only the aggregate daily transaction records.

The selected account types were:

- `Treasury General Account Total Deposits`
- `Treasury General Account Total Withdrawals`

The selected amount field was:

`transaction_today_amt`

Monthly and fiscal-year cumulative amounts were excluded from daily aggregation.

Detailed transaction records were not added to the aggregate totals.

### Net Treasury Flow

Daily net Treasury flow was calculated as:

`Net_TGA_Flow = Total_Deposits - Total_Withdrawals`

This indicator represents the difference between aggregate daily deposits and withdrawals.

Positive values indicate deposits exceeding withdrawals, while negative values indicate withdrawals exceeding deposits.

## 5. Feature Engineering

A total of 16 Treasury features were generated, in addition to the publication date.

### 5.1 TGA Balance Features

| Feature | Description |
|---|---|
| `TGA_Closing_Balance` | Daily TGA closing balance |
| `TGA_Daily_Change` | One-observation change in TGA balance |
| `TGA_Pct_Change` | Percentage change in TGA balance |
| `TGA_Change_5D` | Five-observation change in TGA balance |
| `TGA_Change_20D` | Twenty-observation change in TGA balance |
| `TGA_Change_5D_Pct` | Five-observation percentage change |
| `TGA_Change_20D_Pct` | Twenty-observation percentage change |

### 5.2 Treasury Cash Flow Features

| Feature | Description |
|---|---|
| `Total_Deposits` | Aggregate daily Treasury deposits |
| `Total_Withdrawals` | Aggregate daily Treasury withdrawals |
| `Net_TGA_Flow` | Daily net Treasury cash flow |
| `Net_TGA_Flow_5D` | Five-observation cumulative net flow |
| `Net_TGA_Flow_20D` | Twenty-observation cumulative net flow |
| `Deposits_5D` | Five-observation cumulative deposits |
| `Withdrawals_5D` | Five-observation cumulative withdrawals |
| `Deposits_20D` | Twenty-observation cumulative deposits |
| `Withdrawals_20D` | Twenty-observation cumulative withdrawals |

The rolling features were calculated using consecutive Treasury observations rather than calendar-day or stock-market trading-day windows.

## 6. Output Dataset

The final processed dataset was saved as:

`data/processed/economic/treasury_daily_features.csv`

The dataset contains:

| Metric | Result |
|---|---:|
| Total observations | 1,156 |
| Total columns | 17 |
| Date column | Publication_Date |
| Treasury features | 16 |
| First date | 2022-04-18 |
| Last date | 2026-11-27 |

The corresponding validation report was saved as:

`data/processed/economic/treasury_features_audit.json`

## 7. Feature Validation

The final dataset passed the implemented validation checks.

| Validation Check | Result |
|---|---:|
| Dataset status | Success |
| Duplicate publication dates | 0 |
| Infinite numeric values | 0 |
| Net flow calculation mismatch | 0 |
| Total observations | 1,156 |
| Total columns | 17 |

The net flow calculation was independently checked against the difference between total deposits and total withdrawals.

### 7.1 Expected Missing Values

Some features contain missing values at the beginning of the dataset because historical observations are required to calculate changes and rolling windows.

| Feature | Missing Values |
|---|---:|
| `TGA_Daily_Change` | 1 |
| `TGA_Pct_Change` | 1 |
| `TGA_Change_5D` | 5 |
| `TGA_Change_20D` | 20 |
| `TGA_Change_5D_Pct` | 5 |
| `TGA_Change_20D_Pct` | 20 |
| `Net_TGA_Flow_5D` | 4 |
| `Net_TGA_Flow_20D` | 19 |
| `Deposits_5D` | 4 |
| `Withdrawals_5D` | 4 |
| `Deposits_20D` | 19 |
| `Withdrawals_20D` | 19 |

These missing values are expected and result from insufficient historical observations at the beginning of the time series.

They were intentionally preserved rather than filled with artificial values.

## 8. Temporal Integrity and Look-Ahead Bias Prevention

An important consideration for this dataset is the timing of Treasury data availability.

The original publication date was preserved in the `Publication_Date` column.

Treasury DTS information is generally available by 4 PM on the following business day. Therefore, the publication date must not automatically be interpreted as proof that the data was available before that day's market trading decisions.

During the subsequent market integration stage, the pipeline will use a conservative availability rule to ensure that each trading observation receives only Treasury information that was already available before the relevant trading decision.

This step is essential to prevent look-ahead bias in historical simulations and model evaluation.

## 9. Implementation

The feature engineering process was implemented in:

`scripts/build_treasury_features.py`

The script performs the following operations:

1. Loads the validated Treasury source datasets.
2. Extracts daily TGA closing balances.
3. Selects aggregate daily deposits and withdrawals.
4. Calculates net Treasury cash flows.
5. Creates daily and multi-observation features.
6. Validates the resulting dataset.
7. Saves the processed feature dataset and audit report.

### Output Files

- `data/processed/economic/treasury_daily_features.csv`
- `data/processed/economic/treasury_features_audit.json`

## 10. Conclusion

The Treasury DTS feature engineering stage was completed successfully.

The raw Treasury datasets were transformed into a structured daily dataset containing 16 economic features and a publication date.

The resulting dataset passed the implemented validation checks, with no duplicate publication dates, infinite numeric values, or net flow calculation mismatches.

Expected missing values at the beginning of rolling calculations were preserved.

The resulting Treasury feature dataset is ready for the next stage: temporal alignment with US market data, followed by integration with the project's other economic and market datasets.

**Final Status: Feature Engineering Completed Successfully.**
