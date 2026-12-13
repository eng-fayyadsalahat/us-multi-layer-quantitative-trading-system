# Stage 12.7 — Economic Features
## Detailed Technical Report

### 1. Stage Overview

Stage 12.7 developed a dedicated economic feature dataset for the 400-stock strategy universe.

The objective was to extract existing FRED and U.S. Treasury economic indicators from the integrated strategy dataset, apply the approved point-in-time availability policy, and produce a separate economic feature dataset without modifying the original source.

The stage focused on feature selection, temporal eligibility, production integrity, and independent validation. Existing economic features were reused rather than unnecessarily recalculated.

**Final status: APPROVED**

### 2. Source Dataset

**Source file:**

`data/processed/strategy_universe/strategy_universe.parquet`

Source characteristics:

| Attribute | Value |
|---|---:|
| Rows | 485,864 |
| Columns | 484 |
| Unique symbols | 400 |
| Unique trading dates | 1,254 |
| First date | 2021-12-01 |
| Last date | 2026-11-30 |

The source dataset contains the previously integrated stock, market, sector, cross-sectional, FRED, and Treasury information.

The original source dataset was preserved without modification.

### 3. Economic Feature Inventory

The source contained 171 economic-related columns:

- 150 FRED-related columns.
- 21 Treasury-related columns.

After reviewing their roles and predictive eligibility, 60 existing economic features were selected for the production dataset.

#### 3.1 FRED Features

Fourteen FRED series were selected:

1. DFF
2. CPIAUCSL
3. CPILFESL
4. UNRATE
5. PAYEMS
6. DGS10
7. DGS2
8. DGS3MO
9. VIXCLS
10. INDPRO
11. UMCSENT
12. M2SL
13. NFCI
14. BAMLH0A0HYM2

Three features were retained for each series:

- `<SERIES>_Value`
- `<SERIES>_Calendar_Days_Since_Observation`
- `<SERIES>_Calendar_Days_Since_Availability`

This produced:

**14 series × 3 features = 42 FRED features.**

The recession indicator `USREC` was excluded from predictive economic features.

#### 3.2 Treasury Features

Eighteen Treasury features were selected.

**Treasury balance and flow features:**

- `ECON_TREASURY_TGA_Closing_Balance`
- `ECON_TREASURY_Total_Deposits`
- `ECON_TREASURY_Total_Withdrawals`
- `ECON_TREASURY_Net_TGA_Flow`
- `ECON_TREASURY_TGA_Daily_Change`
- `ECON_TREASURY_TGA_Pct_Change`
- `ECON_TREASURY_TGA_Change_5D`
- `ECON_TREASURY_TGA_Change_20D`
- `ECON_TREASURY_TGA_Change_5D_Pct`
- `ECON_TREASURY_TGA_Change_20D_Pct`
- `ECON_TREASURY_Net_TGA_Flow_5D`
- `ECON_TREASURY_Net_TGA_Flow_20D`
- `ECON_TREASURY_Deposits_5D`
- `ECON_TREASURY_Withdrawals_5D`
- `ECON_TREASURY_Deposits_20D`
- `ECON_TREASURY_Withdrawals_20D`

**Treasury availability-age features:**

- `ECON_TREASURY_Calendar_Days_Since_Availability`
- `ECON_TREASURY_Trading_Sessions_Since_Availability`

Total:

**16 Treasury metrics + 2 availability-age features = 18 Treasury features.**

#### 3.3 Final Feature Composition

| Feature Group | Feature Count |
|---|---:|
| FRED | 42 |
| Treasury | 18 |
| **Total** | **60** |

The production dataset contains two key columns and 60 economic features, resulting in 62 columns.

### 4. Point-in-Time Availability Policy

A strict temporal availability policy was applied to prevent future information from entering historical trading decisions.

The approved trading workflow is:

1. Use daily closing information to calculate the trading decision after the market closes.
2. Execute the resulting decision in the next trading session.
3. Use only economic information available by the decision time.

The following rule was applied:

`Available_From_Date < Date`

An economic observation is eligible for the decision associated with a trading date only when its availability date is strictly earlier than that trading date.

The treatment of availability dates is:

| Availability Condition | Treatment |
|---|---|
| `Available_From_Date < Date` | Feature values are eligible |
| `Available_From_Date == Date` | Feature values are masked |
| `Available_From_Date > Date` | Feature values are masked |
| Missing availability date | Feature values are masked |

Same-day availability is conservatively excluded because the exact intraday publication time is not established.

The policy preserves all stock trading dates and source rows. It does not remove trading sessions or modify original economic observations.

The original `Available_From_Date` metadata is retained in the source and is not replaced with `First_Numeric_Vintage_Date`.

### 5. Production Implementation

**Production notebook:**

`notebook/12_feature_engineering/07_economic_features_production.ipynb`

**Output directory:**

`data/processed/feature_engineering/economic_features/`

**Production output:**

`economic_features.parquet`

**Audit file:**

`economic_features_audit.json`

The production process:

1. Loaded the selected strategy-universe dataset.
2. Selected the 60 approved economic features and required keys.
3. Applied the availability mask to FRED and Treasury features.
4. Preserved the original stock rows and identifiers.
5. Sorted the resulting output by `Date` and `Original_Symbol`.
6. Saved the production Parquet file.
7. Generated an audit JSON containing dataset statistics, masking information, configuration, and output checksum.

No original source columns or source files were modified.

### 6. Production Output

| Attribute | Final Result |
|---|---:|
| Rows | 485,864 |
| Columns | 62 |
| Economic features | 60 |
| FRED series | 14 |
| FRED features | 42 |
| Treasury features | 18 |
| Unique symbols | 400 |
| Unique dates | 1,254 |
| First date | 2021-12-01 |
| Last date | 2026-11-30 |
| USREC included | No |
| Source modified | No |

**Output SHA-256:**

`d47336be1b0e38c3d77480b6ec515a3fcd411e3c0be0265501eab3be0dfd9311`

**Output size:**

111,554 bytes.

### 7. Independent Validation

An independent source-to-output validation was performed after production.

The validation used the composite key:

`Date + Original_Symbol`

This was necessary because the production output was sorted independently of the original source row order.

The validation process:

1. Matched source and output rows using both keys.
2. Reconstructed the availability masks independently.
3. Verified that unavailable economic values remained null.
4. Compared expected eligible values against production values.
5. Checked all 60 economic features.

#### 7.1 Validation Results

| Validation Metric | Result |
|---|---:|
| Expected features | 60 |
| Validated features | 60 |
| Passed features | 60 |
| Failed features | 0 |
| Availability violations | 0 |
| Value mismatches | 0 |
| Overall result | **PASS** |

#### 7.2 FRED Validation

All 42 FRED features passed independent availability and value-integrity checks.

No same-day, future-available, or missing-availability values remained exposed in the production output.

#### 7.3 Treasury Validation

All 18 Treasury features passed the same independent validation procedure.

No availability violations or value mismatches were detected.

#### 7.4 Source and Output Integrity

The validation confirmed:

- Source and output keys were correctly aligned.
- All expected output rows were present.
- No availability violations were detected.
- All selected feature values matched the independently reconstructed expectations.
- The original source dataset remained unchanged.

### 8. Audit Record

The production audit file was updated after independent validation.

Final audit status:

`PRODUCTION_VALIDATED`

Independent validation status:

`PASS`

The audit records:

- Production dataset dimensions.
- Feature counts and composition.
- FRED availability masking statistics.
- Treasury availability masking statistics.
- Approved temporal availability policy.
- Output checksum.
- Independent validation results.
- Final validation timestamp.

### 9. Limitations and Considerations

1. Same-day economic releases are conservatively excluded because exact intraday availability is not established.
2. The selected features reuse existing integrated economic calculations; this stage does not independently reconstruct the underlying FRED or Treasury source histories.
3. The stage validates temporal eligibility according to the approved `Available_From_Date` policy. It does not establish a more precise intraday publication timestamp.
4. Missing economic values remain missing. No arbitrary imputation was introduced.
5. `USREC` is excluded from the predictive economic feature dataset.

These limitations are intentional and consistent with the project's point-in-time design.

### 10. Final Approval

Stage 12.7 completed production and independent validation successfully.

All 60 economic features passed validation, with zero availability violations and zero value mismatches.

The output contains 485,864 rows and 62 columns, covering 400 strategy-universe symbols and 1,254 trading dates.

The original source data was preserved.

**Final Stage Status: APPROVED**

**Production Status:** `PRODUCTION_VALIDATED`

**Independent Validation:** `PASS`

**User Approval:** Confirmed.
