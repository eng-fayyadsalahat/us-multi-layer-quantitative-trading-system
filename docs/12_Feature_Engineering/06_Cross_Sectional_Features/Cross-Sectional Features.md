# Stage 12.6 — Cross-Sectional Features
## Detailed Technical Report

**Status:** APPROVED  
**Stage:** 12.6 — Feature Engineering  
**Output:** `data/processed/feature_engineering/cross_sectional_features/cross_sectional_features_integrated.parquet`

---

## 1. Objective

The objective of this stage was to construct cross-sectional features that measure each stock's relative position against other stocks on the same trading date.

The features provide two complementary perspectives:

- **Percentile Rank:** Measures the relative standing of a stock within the daily cross-section.
- **Z-Score:** Measures how far a stock's value is from the daily cross-sectional mean in units of cross-sectional standard deviation.

All calculations were performed independently for each trading date.

## 2. Input Data

The stage used the following feature groups:

| Source | Input Features | Count |
|---|---|---:|
| Stock Returns & Momentum | Return_1D, Momentum_5D, Momentum_20D, Momentum_63D, Momentum_126D, Momentum_252D | 6 |
| Volatility & Risk | Volatility_20D, Volatility_63D | 2 |
| Liquidity & Trading Activity | Average_Dollar_Volume_20D, Average_Dollar_Volume_63D, Relative_Volume_20D, Relative_Volume_63D, Amihud_Illiquidity_20D, Amihud_Illiquidity_63D | 6 |
| **Total** | | **14** |

The working inputs contained 5,798,033 rows and 16 columns, including the two identifying keys.

The base dataset used for integration contained:

- 5,798,033 rows.
- 455 columns.
- 315 original columns.
- 132 sector features.
- 8 market features.

## 3. Feature Engineering Methodology

Each of the 14 input features generated two cross-sectional features.

### 3.1 Percentile Rank

For each date and input feature, the percentile rank was calculated across the available stock observations.

The ranking method used average ranks for tied observations and normalized ranks by the number of valid observations in that date's cross-section.

Conceptually:

`Percentile_Rank = Average_Rank / Number_of_Valid_Observations`

Missing observations were excluded from the ranking calculation and remained missing in the corresponding output.

### 3.2 Cross-Sectional Z-Score

For each date and input feature, the z-score was calculated using the daily cross-sectional mean and sample standard deviation.

`Z_Score = (Stock_Value - Daily_Mean) / Daily_Sample_Standard_Deviation`

The standard deviation used sample estimation (`STDDEV_SAMP`).

When the daily standard deviation was zero or unavailable, the corresponding z-score remained NULL.

### 3.3 Sentinel and Missing-Value Handling

The `1e-12` sentinel used by Stage 12.1 for six return and momentum features was interpreted as a missing value during cross-sectional calculations.

Missing values were not artificially imputed. They remained NULL in the derived cross-sectional features.

This preserved the distinction between valid observations and unavailable or undefined values.

## 4. Generated Features

The 14 input features generated:

- 14 percentile-rank features.
- 14 z-score features.
- **28 cross-sectional features in total.**

Each generated feature follows the naming convention:

- `<Input_Feature>_CS_Rank`
- `<Input_Feature>_CS_ZScore`

The resulting working feature dataset contained:

- 5,798,033 rows.
- 30 columns: Date, Original_Symbol, and 28 generated features.

## 5. Independent Mathematical Reconciliation

An independent Pandas-based implementation was used to verify the generated calculations.

The reconciliation covered:

- The first trading date.
- A middle trading date.
- The last trading date.
- All 14 input features.
- Both percentile ranks and z-scores.

Results:

| Validation Metric | Result |
|---|---:|
| Total comparisons | 393,036 |
| Maximum rank difference | 0.0 |
| Maximum z-score difference | 1.4210854715202004e-13 |
| Rank validation | PASS |
| Z-score validation | PASS |

The results confirm that the production calculations matched the independent implementation within numerical precision.

## 6. Integration Methodology

The cross-sectional features were integrated with the 455-column base dataset.

### 6.1 Key Alignment

The integration used the composite key:

`(Date, Original_Symbol)`

A positional concatenation was rejected because the base and cross-sectional datasets did not have identical row ordering.

### 6.2 Memory-Efficient Partitioned Join

A single large join exceeded the available DuckDB memory budget.

The integration was therefore redesigned as a sequential partitioned process:

- 16 hash partitions.
- Consistent hash assignment for both datasets.
- LEFT JOIN on Date and Original_Symbol.
- Sequential partition processing.
- Separate DuckDB connections.
- 5 GB DuckDB memory limit per connection.
- One execution thread.

Each partition was written to an individual Parquet file.

All 16 partitions completed successfully.

### 6.3 Partition-Level Validation

Every partition was checked for:

- Base row count.
- Cross-sectional input row count.
- Output row count.
- Unmatched base keys.
- Duplicate keys in the base dataset.
- Duplicate keys in the cross-sectional dataset.
- Duplicate keys in the joined output.
- Expected output schema.

All 16 partitions passed.

Across all partitions:

- Total output rows: 5,798,033.
- Unmatched base keys: 0.
- Duplicate-key violations: 0.

### 6.4 Final Parquet Assembly

The 16 joined partitions were combined using PyArrow's streaming Parquet reader and writer.

The assembly process:

- Preserved the unified schema.
- Processed the partitions sequentially.
- Used 10,000-row batches.
- Wrote the final Parquet file.
- Verified the resulting row count and schema.

Final assembly completed successfully in approximately 3.91 minutes.

## 7. Final Output

**File:**

`data/processed/feature_engineering/cross_sectional_features/cross_sectional_features_integrated.parquet`

| Property | Final Result |
|---|---:|
| Rows | 5,798,033 |
| Columns | 483 |
| Unique dates | 1,254 |
| Unique symbols | 5,437 |
| Null key rows | 0 |
| Duplicate Date–Symbol pairs | 0 |
| File size | 4.841 GB |
| Final validation | PASS |

### Final Schema Composition

| Component | Columns |
|---|---:|
| Original source columns | 315 |
| Market features | 8 |
| Sector features | 132 |
| Cross-sectional features | 28 |
| **Total** | **483** |

The final schema validation confirmed that the expected column names and ordering matched the actual output.

## 8. Final Integrity Validation

The final output passed the following checks:

| Validation | Result |
|---|---|
| Expected schema composition | PASS |
| Column names and ordering | PASS |
| Expected row count | PASS |
| Null Date/Symbol keys | PASS |
| Unique date count | PASS |
| Unique symbol count | PASS |
| Duplicate Date–Symbol pairs | PASS |
| Partition-level key matching | PASS |
| Partition-level duplicate checks | PASS |
| Final Parquet assembly | PASS |

The final output contains all expected rows and features, with no missing or duplicated identifying keys.

## 9. Data Preservation and Limitations

The integration used Date and Original_Symbol as identifying keys.

The original source datasets were not modified.

No rows were intentionally removed, and no missing cross-sectional observations were artificially imputed.

The final file is assembled from hash partitions. Its physical row order should not be assumed to match the original base dataset's row order. Downstream workflows should explicitly sort by Date and Original_Symbol whenever chronological or deterministic ordering is required.

## 10. Final Conclusion

Stage 12.6 successfully generated 28 cross-sectional features from 14 input features and integrated them with the existing market and sector feature dataset.

The production calculations passed independent mathematical reconciliation. All 16 integration partitions passed their validation checks, and the final 483-column Parquet dataset passed structural and integrity validation.

**Final Status: APPROVED**

The stage is complete and ready for downstream feature engineering.

**Next Stage:** Stage 12.7 — Economic Features.
