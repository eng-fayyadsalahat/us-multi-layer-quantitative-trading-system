# Stage 12.7 — Economic Features v2
## Detailed Technical Report

**Status:** COMPLETED & APPROVED  
**Stage:** 12.7  
**Version:** v2  
**Category:** Feature Engineering — Economic Features  
**Notebook:** `notebook/12_feature_engineering/09_economic_features_production_v2.ipynb`

---

## 1. Executive Overview

Stage 12.7 v2 rebuilds the economic feature integration process to correct a Point-in-Time (PIT) availability issue identified in the original production.

The original implementation did not consistently carry forward the latest previously available Treasury observations. It could therefore leave economic features missing on trading dates even when a valid prior observation was already available.

Version 2 implements strict as-of mapping for both FRED and Treasury data. It reconstructs the daily economic feature table, replaces the existing 60 economic features in the Strategy Universe dataset, and preserves all other columns and source rows.

The production was completed using streaming Parquet processing and passed full independent validation.

The user formally approved this stage after reviewing the production, validation, and audit results.

## 2. Objectives

The objectives were to:

1. Correct the economic feature Point-in-Time mapping.
2. Enforce the project's next-session execution timing policy.
3. Carry forward the latest previously available economic observation.
4. Preserve all 60 economic feature columns and their established names.
5. Preserve the other 424 Strategy Universe columns.
6. Preserve all source rows, keys, and original column ordering.
7. Avoid modifying the original Strategy Universe dataset.
8. Produce reproducible production and audit artifacts.
9. Independently validate every output row and economic feature.

## 3. Input Data

### 3.1 Strategy Universe

**Input:**

`data/processed/strategy_universe/strategy_universe.parquet`

| Property | Value |
|---|---:|
| Rows | 485,864 |
| Columns | 484 |
| Unique symbols | 400 |
| Trading dates | 1,254 |
| Date range | 2021-12-01 to 2026-11-30 |
| Row groups | 5 |
| File size | 321,938,557 bytes |

The source file was used as the base dataset. Its original rows, keys, and non-economic columns were preserved.

### 3.2 FRED Economic Data

**Input:**

`data/processed/economic/integration/daily_integration/economic_integrated_daily.csv`

The FRED integration contains 15 original series:

- DFF
- CPIAUCSL
- CPILFESL
- UNRATE
- PAYEMS
- DGS10
- DGS2
- DGS3MO
- VIXCLS
- INDPRO
- UMCSENT
- M2SL
- USREC
- NFCI
- BAMLH0A0HYM2

USREC remains excluded from predictive economic features.

The production uses 14 eligible series, with three features per series:

1. Value
2. Calendar days since observation
3. Calendar days since availability

This produces 42 FRED features.

### 3.3 Treasury Data

**Input:**

`data/processed/economic/treasury_aligned_features.csv`

The Treasury source contains 1,156 publication records and 16 economic metrics, together with publication and availability metadata.

The source includes `Available_From_Date`, which is the controlling field for determining when an observation can be used by the strategy.

## 4. Point-in-Time Availability Policy

The project uses the following decision and execution policy:

- Trading decisions are made after the market close.
- Trades are executed in the next trading session.
- Only information available by the decision time may be used.
- When an observation's `Available_From_Date` is earlier than the decision date, it is eligible for that date's decision.
- When `Available_From_Date` equals the decision date, it is excluded because the exact intraday release time is not established.
- When `Available_From_Date` is later than the decision date, it is unavailable.

The governing condition is:

```python
Available_From_Date < Date
```

The implementation uses strict backward as-of mapping rather than same-day matching.

This avoids look-ahead leakage caused by treating a same-day availability date as necessarily available before the after-close decision.

## 5. FRED Point-in-Time Mapping

### 5.1 Availability Ledger

For each of the 14 eligible FRED series, the production reconstructs an availability ledger using:

- Value
- Observation_Date
- Vintage_Date
- Available_From_Date

Rows without a usable value or availability date are excluded from the mapping ledger.

Where multiple source rows share the same availability date, the ledger is deduplicated using the latest Vintage_Date and Observation_Date ordering.

The diagnostic review found no conflicting values among the availability-date collision groups.

### 5.2 Strict As-Of Mapping

For each series, the trading calendar is mapped against its availability ledger using:

```python
pd.merge_asof(
    trading_calendar,
    availability_ledger,
    left_on="Date",
    right_on="Available_From_Date",
    direction="backward",
    allow_exact_matches=False
)
```

This selects the latest observation whose availability date is strictly earlier than the decision date.

### 5.3 FRED Features

The 42 FRED features consist of:

- 14 value features.
- 14 calendar-days-since-observation features.
- 14 calendar-days-since-availability features.

Freshness measures are calculated from the selected observation metadata and the decision date.

The implementation preserves the original source metadata for mapping and validation; metadata helper columns are not added to the final economic feature output.

### 5.4 Metadata Chronology

A diagnostic identified 32 VIXCLS records where `Observation_Date` was later than `Vintage_Date`.

Inspection showed these cases were associated with calendar boundaries such as weekends and holidays. They did not violate the controlling availability rule:

- `Observation_Date <= Available_From_Date`
- `Vintage_Date <= Available_From_Date`
- `Available_From_Date < Date` for an eligible decision date

Consequently, the implementation does not impose a generic `Observation_Date <= Vintage_Date` rule.

Neither source metadata field is artificially modified to satisfy that unsupported assumption.

### 5.5 Independent FRED Reconciliation

The strict as-of implementation was independently reconstructed using NumPy `searchsorted`, with the insertion position selected strictly before the decision date.

Results across all 14 series:

- Value mismatches: 0
- Observation-age mismatches: 0
- Availability-age mismatches: 0
- Null-mask mismatches: 0
- Maximum value difference: 0

The independent comparison confirmed the FRED mapping.

## 6. Treasury Point-in-Time Mapping

### 6.1 Source Preparation

Treasury availability records were reviewed before mapping.

The source contained:

- 1,156 publication records.
- 1,155 records with valid availability dates.
- 1,148 unique availability dates after collision resolution.
- 7 availability collision groups.

When multiple publication records shared an availability date, the latest `Publication_Date` was retained.

This ensures that one unambiguous source record is selected for each availability date.

### 6.2 Strict As-Of Mapping

Treasury data was mapped independently at the trading-date level.

The mapping uses the same strict rule:

```python
Available_From_Date < Date
```

The latest eligible Treasury record is carried forward across subsequent trading sessions until a newer eligible record becomes available.

This corrects the original implementation's failure to consistently carry forward previously available Treasury observations.

### 6.3 Treasury Features

The final Treasury feature group contains 18 features.

**16 economic metrics:**

1. TGA_Closing_Balance
2. Total_Deposits
3. Total_Withdrawals
4. Net_TGA_Flow
5. TGA_Daily_Change
6. TGA_Pct_Change
7. TGA_Change_5D
8. TGA_Change_20D
9. TGA_Change_5D_Pct
10. TGA_Change_20D_Pct
11. Net_TGA_Flow_5D
12. Net_TGA_Flow_20D
13. Deposits_5D
14. Withdrawals_5D
15. Deposits_20D
16. Withdrawals_20D

**2 availability freshness features:**

- Calendar_Days_Since_Availability
- Trading_Sessions_Since_Availability

The freshness features are calculated using the selected Treasury record's availability date and the project's trading calendar.

### 6.4 Treasury Mapping Results

The daily mapping covered 1,254 trading dates:

| Metric | Result |
|---|---:|
| Trading dates | 1,254 |
| Dates with Treasury observations | 1,157 |
| Dates without Treasury observations | 97 |
| Unique availability dates used | 1,147 |
| Availability violations | 0 |
| Negative calendar freshness values | 0 |
| Negative trading-session freshness values | 0 |
| Duplicate mapped dates | 0 |

The 97 dates without Treasury observations reflect the period before the first eligible Treasury availability date. They were not artificially filled.

### 6.5 Independent Treasury Reconciliation

The Treasury mapping was independently reconstructed using the resolved availability ledger.

Results:

- Publication-date mismatches: 0
- Availability-date mismatches: 0
- Metric value mismatches: 0
- Calendar freshness mismatches: 0
- Trading-session freshness mismatches: 0
- Availability violations: 0

The independent reconciliation confirmed the Treasury mapping and freshness calculations.

## 7. Unified Daily Economic Feature Table

The FRED and Treasury daily mappings were combined into a unified date-level table.

The merge was performed using `Date` with one-to-one calendar alignment.

| Component | Feature Count |
|---|---:|
| FRED features | 42 |
| Treasury metrics | 16 |
| Treasury freshness features | 2 |
| **Total** | **60** |

Daily table properties:

| Property | Result |
|---|---:|
| Rows | 1,254 |
| Columns | 61 |
| Unique dates | 1,254 |
| Date range | 2021-12-01 to 2026-11-30 |
| Duplicate dates | 0 |
| Calendar mismatches | 0 |

The resulting feature names and ordering match the existing 60-column economic feature schema.

## 8. Strategy Universe Integration

### 8.1 Replacement Policy

The Strategy Universe already contained the original 60 economic feature columns.

Therefore, the integration uses a replacement policy rather than appending duplicate columns.

| Column Group | Count | Treatment |
|---|---:|---|
| Existing economic features | 60 | Replaced with v2 values |
| Non-economic columns | 424 | Preserved unchanged |
| Final columns | 484 | Original ordering retained |

The join key is `Date`.

Each source row receives the corresponding daily economic features. All original rows and symbols are retained.

### 8.2 Output Dataset

**Output:**

`data/processed/feature_engineering/economic_features_v2/economic_features_integrated_v2.parquet`

| Property | Result |
|---|---:|
| Rows | 485,864 |
| Columns | 484 |
| Symbols | 400 |
| Trading dates | 1,254 |
| Economic features replaced | 60 |
| Non-economic columns preserved | 424 |
| Row groups | 20 |
| File size | 382,506,029 bytes |
| SHA256 | `79de98cbea564856e71e44f77260d324ebfb504c5a67569717a7c0d283d34084` |

## 9. Streaming Production

The final integration was produced using PyArrow streaming.

Configuration:

| Parameter | Value |
|---|---:|
| Batch size | 25,000 rows |
| Total batches | 20 |
| Expected rows | 485,864 |
| Output columns | 484 |

Production results:

- 20 batches completed.
- 485,864 rows written.
- All batches passed their production checks.
- 20 output Parquet row groups created.
- Execution time: 11.688 seconds.
- No modification to the source Strategy Universe file.

The last batch contained 10,864 rows.

## 10. Independent Production Validation

The final output was independently compared against the original Strategy Universe and the reconstructed daily economic feature table.

The validation streamed through all 485,864 rows.

### 10.1 Structural Validation

| Check | Result |
|---|---:|
| Rows | 485,864 — PASS |
| Columns | 484 — PASS |
| Unique dates | 1,254 — PASS |
| Unique symbols | 400 — PASS |
| Duplicate Date/Symbol keys | 0 |
| Date mismatches | 0 |
| Symbol mismatches | 0 |
| Unmatched economic dates | 0 |

### 10.2 Preserved Column Validation

All 424 non-economic columns were compared with the original source.

**Total mismatches: 0**

### 10.3 Economic Feature Validation

All 60 economic features were compared against the independently reconstructed daily economic feature table.

**Total mismatches: 0**

Both values and null masks were compared.

### 10.4 Source Integrity

Original Strategy Universe SHA256 before production:

`8b503ebb9e6a124b05cee6f67dd201e0f074327d10f7075f6f84d1befca7a8e1`

SHA256 after production and validation:

`8b503ebb9e6a124b05cee6f67dd201e0f074327d10f7075f6f84d1befca7a8e1`

The source fingerprint remained unchanged.

### 10.5 Validation Performance

Full independent validation completed in 6.56 seconds.

**Overall independent validation: PASS**

## 11. Manifest and Batch Audit Review

The production generated:

- `production_manifest.json`
- 20 individual batch audit JSON files.

All files were readable and valid JSON.

The Manifest records:

- Stage and version.
- Input and output paths.
- Input and output dimensions.
- Input and output SHA256 hashes.
- Production timestamps and elapsed time.
- Transformation policy.
- Batch processing configuration.
- Batch audit references.

The 20 batch audits were independently aggregated.

| Audit Check | Result |
|---|---:|
| Batch files | 20 |
| Sequential batch numbers | PASS |
| Total audited rows | 485,864 |
| Columns per batch | 484 |
| Economic features replaced per batch | 60 |
| Preserved columns per batch | 424 |
| Unmatched dates | 0 |
| Null Date keys | 0 |
| Null symbol keys | 0 |
| Batch statuses | All PASS |

The output SHA256 in the Manifest matched the independently calculated output fingerprint.

## 12. Output and Artifact Inventory

### Production notebook

`notebook/12_feature_engineering/09_economic_features_production_v2.ipynb`

### Production directory

`data/processed/feature_engineering/economic_features_v2/`

Expected artifacts:

```text
economic_features_v2/
├── economic_features_integrated_v2.parquet
├── production_manifest.json
├── batches/
└── audits/
    ├── batch_001_audit.json
    ├── batch_002_audit.json
    ├── ...
    └── batch_020_audit.json
```

The original v1 output was retained as a reference and was not overwritten.

## 13. Limitations and Considerations

1. The economic feature dataset is constrained by the coverage and availability metadata of the underlying FRED and Treasury sources.
2. The 97 early trading dates without eligible Treasury observations remain missing rather than being artificially populated.
3. The strict availability rule intentionally excludes observations whose availability date equals the decision date.
4. The stage validates economic feature integration and Point-in-Time availability. It does not independently establish the predictive value of the resulting features.
5. The existing Strategy Universe selection methodology and its associated selection-bias considerations remain outside this stage's scope.
6. The original v1 output is retained for traceability; v2 is the approved production output.

## 14. Final Acceptance

All production, structural, independent reconciliation, source-integrity, and batch-audit checks passed.

The user formally approved Stage 12.7 v2.

**Final Status: COMPLETED & APPROVED**

Approved production output:

`data/processed/feature_engineering/economic_features_v2/economic_features_integrated_v2.parquet`

SHA256:

`79de98cbea564856e71e44f77260d324ebfb504c5a67569717a7c0d283d34084`
