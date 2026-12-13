# Stage 15 — Executive Summary

## Status: COMPLETED & APPROVED

### Objective

Stage 15 developed sector-rotation signals for the Sector Rotation and
Market Timing strategy using the approved 233-company Stage 14 dataset.

The work focused on sector-relative momentum, leadership, and persistence,
while reusing existing sector ETF and market inputs instead of duplicating
existing calculations.

### Input

`data/final_datasets/strategy_datasets/sector_rotation_dataset.parquet`

- 279,513 rows
- 233 companies
- 1,254 trading dates
- 487 original columns

### Final Feature Set

Six features were retained:

1. `Sector_Momentum_20D_Rank`
2. `Sector_Momentum_63D_Rank`
3. `Sector_Momentum_20D_Rank_Change`
4. `Sector_Top3_Leader`
5. `Sector_Consecutive_Top3`
6. `Sector_Top3_Streak`

The two Score features were excluded because each is an exact linear
transformation of its corresponding Rank and adds no new information.

### Production Outputs

Directory:

`data/processed/strategy_features/sector_rotation/`

| Output | Dimensions |
|---|---:|
| `sector_rotation_features.parquet` | 279,513 × 495 |
| `sector_feature_panel.parquet` | 13,794 × 8 |
| `production_audit.json` | Audit metadata |

### Validation

The stage passed:

- Sector and industry mapping validation.
- Sector ETF signal consistency checks.
- Cross-sectional ranking and calendar continuity checks.
- Feature calculation and synchronization checks.
- Rank-change and top-three persistence reconstruction.
- Next-session calendar alignment checks.
- Post-save SHA256 and file-integrity verification.

All 233 companies matched the classification map. The sector panel contains
11 sectors over 1,254 dates.

### Data Integrity

The final saved outputs were independently read and verified.

- Company dataset SHA256:
  `bc6900cd92f5d24deedda1e63989f3893040b61391f358d123aee76b833ca000`
- Sector panel SHA256:
  `61376f1e3811f16ffc8334eab3951527922dcc21be8a2854ec6bf036f95911fb`
- Stage 14 source SHA256:
  `30de937574a0c1876f1ed7c88fe36d17a4116a11703950941596d097073a3211`

The Stage 14 source was preserved without modification. Warm-up and unavailable
values were retained as missing; no forward-filling or estimation was applied.

### Important Limitations

- Sector classifications are static/current, not historical point-in-time.
- Sector ETFs are proxies rather than exact representations of every company.
- Internal timing checks do not prove external vendor publication timestamps.
- Feature validation does not establish predictive value or trading profitability.
- Out-of-sample strategy evaluation remains necessary.

### Final Decision

**Stage 15 is COMPLETED & APPROVED.**

The six-feature company dataset, sector-level panel, and production audit are
saved and integrity-verified.

Stage 16 — Pairs Trading Feature Engineering is separate and must use the
approved Stage 14 Pairs Trading dataset.
