# Treasury DTS Feature Engineering Report

## 1. Overview
The Treasury Daily Treasury Statement (DTS) datasets were processed to extract daily government cash balance and cash flow information and transform them into structured economic features for the US Multi-Layer Quantitative Trading project.

The objective of this stage was to convert raw Treasury data into meaningful indicators representing government liquidity conditions and cash flow dynamics.

## 2. Data Processing

Three Treasury components were extracted and combined:

- Treasury General Account (TGA) closing balance.
- Daily Treasury deposits.
- Daily Treasury withdrawals.

Deposits and withdrawals were extracted using aggregate daily records to avoid double-counting individual transaction-level entries. The daily transaction amount field was used instead of month-to-date or fiscal-year-to-date cumulative values.

The TGA closing balance was extracted using `open_today_bal` due to a structural change in the Treasury dataset that caused `close_today_bal` to become unavailable.

The resulting dataset contains **1,156 records**, covering **April 18, 2022, to November 27, 2026**.

## 3. Feature Engineering

A total of **16 economic features** were generated.

### TGA Balance Features
- `TGA_Closing_Balance`
- `TGA_Daily_Change`
- `TGA_Pct_Change`
- `TGA_Change_5D`
- `TGA_Change_20D`
- `TGA_Change_5D_Pct`
- `TGA_Change_20D_Pct`

These features capture changes in government cash balances across daily and rolling time horizons.

### Treasury Cash Flow Features
- `Total_Deposits`
- `Total_Withdrawals`
- `Net_TGA_Flow`
- `Net_TGA_Flow_5D`
- `Net_TGA_Flow_20D`
- `Deposits_5D`
- `Withdrawals_5D`
- `Deposits_20D`
- `Withdrawals_20D`

These indicators represent daily and cumulative government cash inflows and outflows, helping characterize liquidity movements.

## 4. Validation Results

The final dataset passed the feature engineering validation checks.

| Validation Item | Result |
|---|---|
| Dataset Status | Success |
| Total Records | 1,156 |
| Total Columns | 17 |
| Date Range | 2022-04-18 – 2026-11-27 |
| Missing Values | Expected initial rolling-window gaps |
| Duplicate Records | None reported |
| Infinite Values | None detected |

Missing values in daily change and rolling features were expected because these calculations require previous observations. They were retained rather than artificially filled during this stage.

## 5. Data Limitations

- Treasury observations begin on April 18, 2022, due to source data availability and structural changes.
- Rolling windows represent consecutive Treasury observations, not necessarily stock market trading sessions.
- Treasury data publication timing must be considered before combining these features with market data to prevent look-ahead bias.

## 6. Output Files

The feature engineering process generated:

- `data/processed/economic/treasury_daily_features.csv`
- `data/processed/economic/treasury_features_audit.json`

## 7. Conclusion

Treasury DTS processing and feature engineering were successfully completed. The resulting features provide additional economic context related to government liquidity and cash flows and will be incorporated into the broader economic and market feature framework after temporal availability alignment.

**Status: Completed — Treasury DTS Feature Engineering**
