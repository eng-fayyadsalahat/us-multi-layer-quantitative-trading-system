# Stage 14 — Strategy-Specific Dataset Construction and Final Validation

**Status:** COMPLETED & APPROVED  
**Project:** US Quantitative Trading Project  
**Stage:** 14

---

## 1. Executive Overview

Stage 14 constructed two separate strategy-specific datasets using the 235-company classified dataset and the eligibility results produced in Stage 13.

The construction process retained only companies classified as `APPROVED` and excluded companies classified as `UNRESOLVED`.

The resulting datasets contain:

- 233 approved companies.
- 279,513 rows per dataset.
- 487 columns per dataset.
- Identical data content at this stage.

The two output datasets were independently validated. All 23 final validation checks passed.

The original 400-company dataset and the 235-company source dataset were preserved without modification.

## 2. Objectives

The objectives of this stage were:

1. Construct a dedicated dataset for Sector Rotation.
2. Construct a dedicated dataset for Pairs Trading.
3. Apply the approved company eligibility decisions from Stage 13.
4. Exclude unresolved companies from both strategy datasets.
5. Preserve the complete existing feature schema.
6. Validate the saved Parquet files independently.
7. Generate SHA256 checksums and a final audit record.

## 3. Input Datasets

### 3.1 Source Feature Dataset

The construction source was:

`data/final_datasets/strategy_universe_235/general_feature_dataset_235.parquet`

Source characteristics:

| Metric | Value |
|---|---:|
| Rows | 282,021 |
| Companies | 235 |
| Columns | 487 |

This dataset was used as the common input for both strategy-specific outputs.

### 3.2 Eligibility Classification

The eligibility source was:

`data/final_datasets/strategy_eligibility/company_eligibility_master.parquet`

Eligibility results:

| Status | Companies |
|---|---:|
| APPROVED | 233 |
| UNRESOLVED | 2 |
| EXCLUDED | 0 |
| **Total** | **235** |

The two unresolved companies were:

- `CLS`
- `STM`

Only the 233 approved companies were retained.

## 4. Dataset Construction

The construction process filtered the source dataset using the approved company symbols from the eligibility master.

The same approved company list was applied independently to both strategy outputs.

### 4.1 Sector Rotation Dataset

Output:

`data/final_datasets/strategy_datasets/sector_rotation_dataset.parquet`

### 4.2 Pairs Trading Dataset

Output:

`data/final_datasets/strategy_datasets/pairs_trading_dataset.parquet`

### 4.3 Construction Results

| Metric | Sector Rotation | Pairs Trading |
|---|---:|---:|
| Rows | 279,513 | 279,513 |
| Companies | 233 | 233 |
| Columns | 487 | 487 |
| Construction Status | PASS | PASS |

The construction process preserved the existing columns and did not recalculate or modify the feature values.

Both datasets were sorted by company symbol and date.

## 5. Final Dataset Validation

A separate final validation process was executed after the construction step.

The validation checked the saved datasets against the eligibility master and the expected source structure.

### 5.1 Validation Results

All 23 checks passed.

| Validation Check | Result |
|---|---|
| Approved companies count | PASS |
| Unresolved companies count | PASS |
| Sector Rotation row count | PASS |
| Pairs Trading row count | PASS |
| Sector Rotation column count | PASS |
| Pairs Trading column count | PASS |
| Same column schema | PASS |
| Required columns | PASS |
| Sector Rotation company count | PASS |
| Pairs Trading company count | PASS |
| Sector Rotation contains approved companies only | PASS |
| Pairs Trading contains approved companies only | PASS |
| No unresolved companies in Sector Rotation | PASS |
| No unresolved companies in Pairs Trading | PASS |
| No missing keys in Sector Rotation | PASS |
| No missing keys in Pairs Trading | PASS |
| No duplicate records in Sector Rotation | PASS |
| No duplicate records in Pairs Trading | PASS |
| Valid dates in Sector Rotation | PASS |
| Valid dates in Pairs Trading | PASS |
| Same date range | PASS |
| Datasets exactly identical | PASS |

**Overall validation result: 23/23 PASS.**

## 6. Dataset Integrity and SHA256 Verification

The final validation generated the following SHA256 checksums:

### Sector Rotation

`30de937574a0c1876f1ed7c88fe36d17a4116a11703950941596d097073a3211`

### Pairs Trading

`30de937574a0c1876f1ed7c88fe36d17a4116a11703950941596d097073a3211`

The identical checksums confirm that the two saved Parquet files are byte-for-byte identical at this stage.

This is expected because both strategies currently use the same approved company universe and the same existing feature dataset.

Strategy-specific feature engineering, transformations, selection rules, and trading logic have not yet been applied.

## 7. Final Output Structure

The final output directory is:

`data/final_datasets/strategy_datasets/`

It contains:

| File | Description |
|---|---|
| `sector_rotation_dataset.parquet` | Approved dataset for Sector Rotation |
| `pairs_trading_dataset.parquet` | Approved dataset for Pairs Trading |
| `audit/strategy_datasets_audit.json` | Construction audit |
| `audit/strategy_datasets_final_validation.json` | Final validation audit |

## 8. Data Preservation

The following preservation requirements were maintained:

- The original 400-company approved general feature dataset was not modified.
- The 235-company source dataset was not modified.
- The Stage 13 eligibility outputs were used as inputs and were not replaced.
- The two strategy-specific datasets were created as separate output files.
- No feature recalculation was performed during this stage.

The new datasets therefore represent derived working copies rather than replacements for the upstream datasets.

## 9. Scope and Interpretation

The two datasets are separate deliverables but are currently identical in content.

Their separation establishes independent data inputs for subsequent strategy development.

Future stages may introduce strategy-specific:

- Feature engineering.
- Feature selection.
- Signal construction.
- Trading constraints.
- Portfolio rules.
- Risk management.
- Execution logic.

These differences belong to subsequent strategy-development stages and are not part of Stage 14.

The eligibility classification inherited from Stage 13 also remains an operational classification based on the available SEC evidence. It does not establish historical point-in-time eligibility or prove that every candidate filing represents an actual listing or delisting event.

## 10. Final Stage Outcome

Stage 14 successfully produced two independently named strategy-specific datasets using the 233 approved companies.

Both outputs passed all construction and final validation checks.

The datasets have:

- 279,513 rows each.
- 233 companies each.
- 487 columns each.
- Identical SHA256 checksums.
- No unresolved companies.
- No duplicate records.
- No missing keys.
- Valid dates and matching date ranges.

### Final Status

**Stage 14 — Strategy-Specific Dataset Construction and Final Validation**

**COMPLETED & APPROVED**
