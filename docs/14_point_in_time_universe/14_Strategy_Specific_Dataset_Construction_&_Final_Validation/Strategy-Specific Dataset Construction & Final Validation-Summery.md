# Stage 14 — Strategy-Specific Dataset Construction and Final Validation

**Status:** COMPLETED & APPROVED

## Objective

Create separate Parquet datasets for Sector Rotation and Pairs Trading using the approved company eligibility classification from Stage 13.

## Input

Source dataset:

`data/final_datasets/strategy_universe_235/general_feature_dataset_235.parquet`

Eligibility master:

`data/final_datasets/strategy_eligibility/company_eligibility_master.parquet`

The source contained 235 companies and 282,021 rows.

## Eligibility Filtering

| Eligibility Status | Companies |
|---|---:|
| APPROVED | 233 |
| UNRESOLVED | 2 |
| EXCLUDED | 0 |
| **Total** | **235** |

The unresolved companies `CLS` and `STM` were excluded from both strategy datasets.

## Final Outputs

| Metric | Sector Rotation | Pairs Trading |
|---|---:|---:|
| Rows | 279,513 | 279,513 |
| Companies | 233 | 233 |
| Columns | 487 | 487 |
| Status | PASS | PASS |

Output directory:

`data/final_datasets/strategy_datasets/`

Files:

- `sector_rotation_dataset.parquet`
- `pairs_trading_dataset.parquet`

## Final Validation

All 23 validation checks passed, including:

- Correct approved company count.
- No unresolved companies.
- Correct row and column counts.
- Identical column schemas.
- Approved companies only.
- No missing keys.
- No duplicate records.
- Valid dates.
- Matching date ranges.
- Exact dataset identity.

## Data Integrity

Both datasets have the same SHA256:

`30de937574a0c1876f1ed7c88fe36d17a4116a11703950941596d097073a3211`

The identical checksums confirm that the two Parquet files are byte-for-byte identical.

This is expected because strategy-specific feature engineering and trading logic have not yet been applied.

## Audit Files

- `audit/strategy_datasets_audit.json`
- `audit/strategy_datasets_final_validation.json`

## Final Outcome

Two separate strategy-specific datasets were successfully created and validated.

Both contain the same 233 approved companies, with 279,513 rows and 487 columns each.

The original 400-company dataset and the 235-company source dataset remain preserved.

**Stage 14 — COMPLETED & APPROVED**
