# Stage 12.8 — Treasury Features
## Detailed Technical Report

**Stage:** 12.8  
**Status:** COMPLETED & APPROVED  
**Notebook:** `notebook/12_feature_engineering/08_treasury_features_production.ipynb`

---

## 1. Objective

The objective of this stage was to extend the integrated economic feature dataset with Treasury General Account (TGA) features derived from US Treasury daily fiscal cash-flow data.

The new features are designed to provide additional information about Treasury deposit and withdrawal activity, relative TGA balance movements, and the variability of net TGA flows.

The features are intended as contextual inputs for the project's two principal strategy families:

- Sector Rotation & Market Timing.
- Pairs Trading & Statistical Arbitrage.

They are not standalone trading signals. Their predictive contribution must be evaluated in subsequent modeling and out-of-sample testing.

## 2. Input Data

### 2.1 Primary integrated dataset

**Input:**

`data/processed/feature_engineering/economic_features_v2/economic_features_integrated_v2.parquet`

| Property | Value |
|---|---:|
| Rows | 485,864 |
| Columns | 484 |
| Row groups | 20 |
| Symbols | 400 |
| Trading dates | 1,254 |
| SHA256 | `79de98cbea564856e71e44f77260d324ebfb504c5a67569717a7c0d283d34084` |

### 2.2 Treasury sources

The stage used the existing Treasury daily feature source and its availability-aligned version:

- `data/processed/economic/treasury_daily_features.csv`
- `data/processed/economic/treasury_aligned_features.csv`

Both source files passed integrity checks. Their hashes before and after production were identical.

The aligned Treasury source contains publication and availability information required to prevent future information from entering historical features.

## 3. Feature Definitions

Three features were added.

### 3.1 TGA Flow-to-Balance Ratio

**Feature:**

`ECON_TREASURY_TGA_Flow_to_Balance_Ratio`

**Formula:**

\[
\text{Flow-to-Balance Ratio}_t =
\frac{\text{Net TGA Flow}_t}
{\text{Previous TGA Closing Balance}_t}
\]

This feature expresses net Treasury cash flow relative to the previous closing TGA balance.

It provides a normalized measure of the scale of the daily net flow relative to the account balance.

The initial observation without a valid previous balance remains missing.

### 3.2 TGA Deposit-Withdrawal Imbalance

**Feature:**

`ECON_TREASURY_TGA_Deposit_Withdrawal_Imbalance`

**Formula:**

\[
\text{Imbalance}_t =
\frac{\text{Total Deposits}_t-\text{Total Withdrawals}_t}
{\text{Total Deposits}_t+\text{Total Withdrawals}_t}
\]

The feature measures the relative dominance of deposits or withdrawals.

Its theoretical range is:

\[
[-1,1]
\]

Values closer to positive one indicate deposit dominance, while values closer to negative one indicate withdrawal dominance.

A value near zero indicates relatively balanced deposits and withdrawals.

### 3.3 TGA Net-Flow Volatility — 20 Observations

**Feature:**

`ECON_TREASURY_TGA_Flow_Volatility_20D`

**Formula:**

\[
\text{Flow Volatility}_{20D,t}
=
SD\left(
F_{t-20},\ldots,F_{t-1}
\right)
\]

Where:

- \(F\) represents published Net TGA Flow observations.
- The calculation uses the previous 20 published observations.
- The current observation is excluded.
- Sample standard deviation is used (`ddof=1`).

The feature measures recent variability in Treasury net flows without incorporating the current observation into its rolling volatility calculation.

## 4. Point-in-Time Availability and Leakage Prevention

Availability-aware mapping was applied to the Treasury observations.

The following rules were enforced:

1. `Available_From_Date` was used as the information availability reference.
2. Observations were mapped using backward as-of matching.
3. Exact-date matches were disabled.
4. Only observations with an availability date strictly earlier than the stock trading date were eligible.
5. When multiple Treasury publications shared an availability date, the latest `Publication_Date` was retained.
6. Rolling volatility excluded the current Treasury observation.
7. Missing values were retained without imputation.

The strict matching rule is consistent with the project's approved execution design: decisions are made after the market close, with execution in the next trading session.

Because exact intraday release times are not assumed, an observation becoming available on a trading date is not used for that same date's feature value.

### Availability validation

| Check | Result |
|---|---:|
| Treasury source observations | 1,156 |
| Valid availability mappings | 1,155 |
| Resolved unique availability dates | 1,148 |
| Availability violations | 0 |
| Exact-date matches used | 0 |

## 5. Production Architecture

Production used a streaming batch process to preserve the integrated dataset while adding the three Treasury features.

The production process:

- Read the Stage 12.7 v2 integrated dataset.
- Applied the independently constructed Treasury availability lookup.
- Joined using the trading date.
- Preserved the original rows and columns.
- Added the three new features.
- Wrote the resulting Parquet output in 20 batches.
- Generated a production manifest and individual batch audit files.

### Batch execution

| Property | Result |
|---|---:|
| Expected batches | 20 |
| Completed batches | 20 |
| Batch audit files | 20 |
| Batch audit status | 20/20 PASS |
| Total rows written | 485,864 |
| Execution time | 25.838 seconds |

## 6. Final Output

**Output file:**

`data/processed/feature_engineering/treasury_features/treasury_features.parquet`

| Property | Final Value |
|---|---:|
| Rows | 485,864 |
| Columns | 487 |
| Original columns preserved | 484 |
| New Treasury features | 3 |
| Row groups | 20 |
| File size | 405,927,771 bytes |

### Feature coverage

| Feature | Non-null | Null |
|---|---:|---:|
| TGA Flow-to-Balance Ratio | 448,794 | 37,070 |
| TGA Deposit-Withdrawal Imbalance | 449,174 | 36,690 |
| TGA Flow Volatility 20D | 441,574 | 44,290 |

Missing values were retained to represent unavailable observations and rolling warm-up requirements. No imputation was performed.

## 7. Independent Validation

A full independent validation was performed across all 20 output row groups.

The validation compared the output against the original integrated dataset and independently reconstructed Treasury feature values.

### 7.1 Original data preservation

| Validation | Result |
|---|---:|
| Rows checked | 485,864 |
| Original columns checked | 484 |
| Original column value mismatches | 0 |
| Date key mismatches | 0 |
| Symbol key mismatches | 0 |

All original source values matched exactly.

### 7.2 Independent feature reconciliation

| Feature | Actual Non-null | Expected Non-null | Null Mismatches | Value Mismatches | Max Absolute Difference |
|---|---:|---:|---:|---:|---:|
| TGA Flow-to-Balance Ratio | 448,794 | 448,794 | 0 | 0 | 0.0 |
| TGA Deposit-Withdrawal Imbalance | 449,174 | 449,174 | 0 | 0 | 0.0 |
| TGA Flow Volatility 20D | 441,574 | 441,574 | 0 | 0 | 0.0 |

All three features matched their independently reconstructed expected values exactly.

### 7.3 Production integrity

- Source SHA256 matched the preflight baseline.
- Output row count and column count passed.
- All expected features were present.
- All 20 batch audit files were present.
- All 20 batch audits reported `PASS`.
- No files were modified during independent validation.

**Independent validation result: PASS.**

## 8. Final Artifact and Data Lineage

The final integrated dataset is:

`data/processed/feature_engineering/treasury_features/treasury_features.parquet`

Its SHA256 is:

`4641fd9a8db226445deceab58428be8789b9af36c21b176548c2d03f06d05825`

The previous Stage 12.7 v2 dataset remains preserved and unchanged:

`data/processed/feature_engineering/economic_features_v2/economic_features_integrated_v2.parquet`

The Stage 12.8 output is cumulative: it contains all 484 previous columns plus the three new Treasury features.

## 9. Limitations and Interpretation

The three features describe Treasury cash-flow behavior and its variability. They should not be interpreted as direct measurements of liquidity entering or leaving equity markets.

Their usefulness for the project's strategies remains an empirical question.

Further evaluation should examine:

- Predictive value under time-aware validation.
- Stability across different market regimes.
- Incremental value relative to existing economic and market features.
- Potential redundancy with other Treasury and macroeconomic variables.
- Performance after transaction costs and realistic next-session execution assumptions.

No claim of profitability or predictive superiority is made at this stage.

## 10. Final Stage Status

**Stage 12.8 — Treasury Features: COMPLETED & APPROVED**

The production output passed structural checks, batch audits, original-data preservation checks, and full independent feature reconciliation.

The resulting dataset is approved as the current integrated feature dataset for subsequent project stages.

**Approved production dataset:**

`data/processed/feature_engineering/treasury_features/treasury_features.parquet`
