# Stage 17.1 — Strategy 1 Target Engineering

**Strategy:** Strategy 1 — Sector Rotation  
**Status:** COMPLETED & APPROVED

## Objective

Engineer forward-looking individual-stock attractiveness targets for Strategy 1.

The strategy predicts individual-stock attractiveness. Sector attractiveness is subsequently derived from the predictions of stocks belonging to each sector. No independent sector prediction target is created.

## Target Design

Two cross-sectional percentile-rank targets were created using execution-aligned forward investment returns calculated from Adjusted Close prices.

| Target | Horizon | Role |
|---|---:|---|
| `Target_Stock_Attractiveness_21D` | 21 sessions | Primary model target |
| `Target_Stock_Attractiveness_63D` | 63 sessions | Secondary evaluation target |

Execution convention:

- Signal generated after the close of session `t`.
- Entry at the next session's Close.
- Exit at the Close after the specified holding horizon.

The primary target represents each stock's relative forward investment attractiveness compared with other available stocks on the same date.

## Key Methodological Decisions

1. Individual stocks are the prediction units.
2. Adjusted Close is used for investment returns and target construction.
3. Close is retained for unadjusted price-return analysis.
4. No Open prices are used in return calculations.
5. Sector attractiveness is derived from the equal-weighted mean of individual-stock predictions.
6. Extreme returns are preserved without clipping or winsorization.
7. Missing future targets remain missing.
8. The benchmark is completely excluded from target construction and sector aggregation.

## Diagnostic Results

| Metric | 21D | 63D |
|---|---:|---:|
| Valid Target Observations | 274,387 | 264,601 |
| Missing Targets | 5,126 | 14,912 |
| Dates with Valid Targets | 1,232 | 1,190 |
| Mean Target Rank | 0.502245 | 0.502249 |
| Median Target Rank | 0.502222 | 0.502222 |

Cross-horizon daily rank correlation:

| Comparison | Mean Spearman Correlation |
|---|---:|
| 5D vs. 21D | 0.436929 |
| 5D vs. 63D | 0.239499 |
| 21D vs. 63D | 0.520704 |

The results support 21D as the primary target and 63D as a secondary horizon.

## Sector Aggregation

Sector attractiveness is derived from stock-level predictions using:

\[
SectorScore_{s,t} =
\frac{1}{N_{s,t}}
\sum_{i \in s} StockScore_{i,t}
\]

Sector aggregation diagnostics covered:

- 11 sectors.
- 1,232 dates.
- Mean of 222.72 available stocks per date.

Mean-versus-median sector ranking correlation:

- Mean daily Spearman correlation: 0.932002.
- Median daily Spearman correlation: 0.945455.

Equal-weighted mean aggregation was selected as the primary approach.

## Final Dataset

Location:

`data/final_datasets/dataset_to_train/strategy_1_sector_rotation/`

Files:

- `strategy_1_target_dataset.parquet`
- `strategy_1_target_dataset_audit.json`

Dataset characteristics:

| Property | Value |
|---|---:|
| Rows | 279,513 |
| Columns | 6 |
| Stocks | 233 |
| Dates | 1,254 |
| Duplicate Date-Symbol Rows | 0 |
| Parquet Size | 995,268 bytes |

SHA256:

`42bd8dc2357f3462f9f6e69496a068fae3d86c7486fffc61222d0993f80fdd83`

## Integrity Verification

All final checks passed:

- Parquet and JSON readability.
- Shape and schema consistency.
- Exact comparison with the in-memory dataset.
- No duplicate Date-Symbol keys.
- Target values within the valid range.
- SHA256 verification.
- Benchmark exclusion.

No approved source dataset was modified.

## Important Next-Stage Considerations

The target columns must not be included in model input features.

Training, validation, and testing must be chronological. The overlapping forward-label horizons require appropriate purging or embargo at dataset boundaries:

- At least 21 trading sessions for the primary target.
- 63 trading sessions when using the secondary target.

## Final Status

**Stage 17.1 — Strategy 1 Target Engineering: COMPLETED & APPROVED**

The target dataset has been saved and independently reloaded and verified. It is ready for the subsequent Strategy 1 model-preparation work.

---

**End of Executive Summary**
