# Stage 15 — Sector Rotation Feature Engineering

## 1. Stage Status

**Status: COMPLETED & APPROVED**

Stage 15 constructed, validated, and saved sector-rotation features using the
approved 233-company Sector Rotation dataset. Production outputs were saved
separately from Stage 14, and a final read-only integrity verification confirmed
the saved files and source dataset hashes.

The stage is complete and approved. This report documents the work and its
limitations; it does not claim that the features have already demonstrated
out-of-sample trading profitability.

## 2. Objective

The objective was to create a compact set of sector-level signals that can
support the Sector Rotation and Market Timing strategy.

The feature design focuses on:

- Relative sector strength across the 11 mapped sectors.
- Medium- and longer-horizon sector momentum leadership.
- Changes in sector leadership.
- Whether a sector is among the three strongest sectors.
- Persistence of top-three leadership.

The work was designed to avoid recomputing existing market and sector ETF
indicators when equivalent source features were already available.

## 3. Input Dataset

**Stage 14 input:**

`data/final_datasets/strategy_datasets/sector_rotation_dataset.parquet`

Input dimensions:

| Attribute | Value |
|---|---:|
| Rows | 279,513 |
| Columns | 487 |
| Companies | 233 |
| Trading dates | 1,254 |
| Date range | 2021-12-01 to 2026-11-30 |
| Sectors after classification mapping | 11 |
| Industries after classification mapping | 73 |

The 233-company input represents companies approved for strategy eligibility
in the preceding stages.

Stage 14 source data was not modified.

## 4. Sector and Industry Classification

The company classification map was loaded from:

`data/processed/pit_strategy_universe/company_sector_map.parquet`

The map contained 400 unique companies, with no duplicate symbols or missing
Sector/Industry values. All 233 companies in the Stage 14 Sector Rotation
dataset matched the map.

The working company dataset was enriched with two columns:

- `Sector`
- `Industry`

This produced a working dataset of 279,513 rows and 489 columns before the
six final sector features were added.

### 4.1 Sector Distribution

| Sector | Companies |
|---|---:|
| Technology | 57 |
| Financial Services | 41 |
| Industrials | 28 |
| Healthcare | 25 |
| Consumer Cyclical | 21 |
| Communication Services | 12 |
| Consumer Defensive | 12 |
| Utilities | 11 |
| Energy | 11 |
| Basic Materials | 8 |
| Real Estate | 7 |
| **Total** | **233** |

### 4.2 Classification Limitation

The available classification map represents static/current classifications.
It is not a point-in-time historical classification dataset.

Consequently, the sector and industry assignments must not be interpreted as
historically accurate classifications for every date in the full sample.
This limitation should be considered in historical backtests and any
interpretation of sector-level results.

## 5. Existing Feature Inventory and Reuse

Before creating new features, the source dataset was inspected to identify
existing market, ETF, and stock-level signals.

The source already included sector ETF features for the 11 sector proxies,
including:

- `Return_1D`
- `Momentum_5D`
- `Momentum_20D`
- `Momentum_63D`
- `Excess_Return_1D`
- `Relative_Momentum_20D`
- `Relative_Momentum_63D`
- `Relative_Strength_20D`
- `Volatility_20D`
- `Volatility_63D`
- `Drawdown_20D`
- `Drawdown_63D`

Market-level momentum, volatility, and drawdown features were also present.
Stock-level cross-sectional ranks and z-scores were available for several
return, momentum, liquidity, and risk measures.

The existing sector ETF signals were checked for daily consistency across
company records. The 11 ETF adjusted-price series were complete and positive
over the 1,254 trading dates. The 55 inspected ETF momentum/relative-strength
signals were consistent across company rows for each date.

The new sector features therefore use the existing ETF signal information
rather than independently recalculating the underlying ETF momentum measures.

## 6. Sector ETF Proxy Mapping

The following mapping was used to associate companies with sector ETF proxies:

| Sector | ETF Proxy |
|---|---|
| Technology | XLK |
| Financial Services | XLF |
| Industrials | XLI |
| Healthcare | XLV |
| Consumer Cyclical | XLY |
| Communication Services | XLC |
| Consumer Defensive | XLP |
| Utilities | XLU |
| Energy | XLE |
| Basic Materials | XLB |
| Real Estate | XLRE |

These ETFs are sector proxies, not exact equivalents of every company's
classification. In particular, the Financial Services/XLF and
Basic Materials/XLB mappings may not perfectly represent all companies in
their respective groups.

## 7. Final Feature Set

Six features were retained in the production candidate dataset.

### 7.1 `Sector_Momentum_20D_Rank`

The cross-sectional rank of a sector's 20-trading-session momentum relative
to the other sectors.

- Rank 1 represents the strongest sector.
- Rank 11 represents the weakest sector.
- Ranking is evaluated across the 11 sectors for the same date.
- The feature is unavailable when the required cross-sectional inputs are
  unavailable.

### 7.2 `Sector_Momentum_63D_Rank`

The corresponding cross-sectional sector rank using the 63-session momentum
horizon.

- Rank 1 represents the strongest sector.
- Rank 11 represents the weakest sector.
- The longer horizon provides information distinct from the 20-session rank.

The 20D and 63D ranks were not interchangeable in the diagnostics. Their
cross-sectional rank agreement was moderate rather than exact.

### 7.3 `Sector_Momentum_20D_Rank_Change`

Measures the change in a sector's 20D rank relative to the immediately
preceding trading session.

Definition:

`Previous Rank - Current Rank`

Interpretation:

- Positive: rank improvement.
- Negative: rank deterioration.
- Zero: unchanged rank.

The calculation was reconstructed independently using the trading-session
sequence. The reconstructed values and missing-value mask matched the
calculated feature with zero mismatches.

### 7.4 `Sector_Top3_Leader`

A leadership indicator identifying whether a sector is currently ranked
among the three strongest sectors:

`True` when the 20D sector rank is less than or equal to 3.

The feature is unavailable when the required ranking is unavailable.

### 7.5 `Sector_Consecutive_Top3`

Identifies whether a sector is in the top three in both the current and
immediately preceding trading sessions.

This feature captures immediate persistence rather than merely current
leadership.

The final corrected implementation was validated against the trading-session
sequence. All 13,574 valid sector-date records were populated correctly,
with zero missing valid records.

### 7.6 `Sector_Top3_Streak`

Counts the consecutive trading sessions for which a sector has remained
within the top three.

The streak resets when the sector leaves the top three. It is based on
consecutive trading sessions, not calendar days.

## 8. Excluded Redundant Features

Two initially constructed features were removed from the working production
datasets:

- `Sector_Momentum_20D_Score`
- `Sector_Momentum_63D_Score`

Each Score was a direct linear transformation of its corresponding rank:

`Score = (11 - Rank) / 10`

Thus, the Score preserves exactly the same cross-sectional ordering and
information as the Rank, while changing only the numerical scale from
1–11 to 0–1.

The two Score features were removed from the working company dataset and
sector panel. The original Stage 14 source was not changed.

The final production feature set contains six features.

## 9. Diagnostic and Validation Work

The stage included diagnostics covering the following areas:

1. Recovery and validation of the Stage 14 source dataset.
2. Source schema and existing feature inventory.
3. Sector and industry classification matching.
4. Sector ETF proxy mapping and feature integrity.
5. Warm-up missingness and market-regime input availability.
6. FRED VIX point-in-time eligibility and availability.
7. Sector momentum and relative-strength feasibility.
8. Cross-sector ranking coverage and persistence.
9. Trading-calendar continuity and Date-Sector uniqueness.
10. VIX regime feasibility, stability, redundancy, and threshold sensitivity.
11. Sector feature calculation and synchronization.
12. Rank/Score redundancy analysis.
13. ETF signal redundancy and daily cross-sectional ranking agreement.
14. Feature distribution and cross-sectional discrimination.
15. Look-ahead reconstruction and next-session calendar alignment.
16. ETF input date alignment and consistency.

The diagnostics established that:

- Each eligible date had all 11 sector records for cross-sectional ranking.
- The 20D ranking was eligible on 1,234 dates.
- The 63D ranking was eligible on 1,191 dates.
- There were 20 dates without a complete 20D cross-section and 63 dates
  without a complete 63D cross-section.
- No partial cross-sections were used for the corresponding rankings.
- Rank changes and persistence calculations followed consecutive trading
  sessions.
- The new sector features were synchronized to company records using
  Date-Sector keys.
- No unmatched company records remained after synchronization.

## 10. VIX and Market-Regime Decision

VIX was inspected as a possible market-regime input.

The source contained 1,252 valid VIX observations over 1,254 trading dates.
Two dates were missing.

The explicit data-handling decision was to:

- Preserve both missing observations as missing.
- Not forward-fill or estimate the missing VIX values.
- Retain all 1,254 trading sessions in the dataset calendar.
- Exclude missing observations from calculations that require VIX.

The `USREC` recession series was excluded from predictive feature construction.
It may be used for descriptive historical evaluation, but not as a predictive
input in this stage.

VIX threshold and hysteresis experiments remained diagnostic investigations.
No final VIX regime threshold or hysteresis configuration was approved as a
production feature in Stage 15.

The final six-feature production set does not add a new VIX regime feature.

## 11. Timing, Look-Ahead, and Execution Alignment

The project uses a next-session execution design:

- Daily closing data is used to calculate decision signals.
- A decision is made after the relevant trading session closes.
- Execution is mapped to the next trading session.

The sector rank-change and persistence calculations were reconstructed from
the immediately preceding trading session. The next-session mapping covered
1,253 decision-to-execution transitions:

- First mapping: 2021-12-01 decision to 2021-12-02 execution.
- Last mapping: 2026-11-27 decision to 2026-11-30 execution.

The timing diagnostics confirmed the internal date alignment and the
consecutive-session calculations.

**Important limitation:** These checks establish internal dataset alignment
and temporal construction. They do not independently prove the exact vendor
publication timestamp or point-in-time availability of every underlying ETF
price at the market close. The stage must not be described as having completed
a full external vendor-timestamp audit.

## 12. Missing Values and Warm-Up Periods

Missing values were preserved rather than filled with estimates.

The final company dataset contains the following missing-value counts:

| Feature | Missing Values |
|---|---:|
| `Sector_Momentum_20D_Rank` | 4,274 |
| `Sector_Momentum_63D_Rank` | 13,500 |
| `Sector_Momentum_20D_Rank_Change` | 4,488 |
| `Sector_Top3_Leader` | 4,274 |
| `Sector_Consecutive_Top3` | 4,274 |
| `Sector_Top3_Streak` | 4,274 |

These missing values are retained to represent unavailable inputs and
warm-up periods. They must not be interpreted as zero momentum, weak
leadership, or a negative signal.

## 13. Production Outputs

All outputs were written to a new directory:

`data/processed/strategy_features/sector_rotation/`

### 13.1 Company-Level Dataset

`sector_rotation_features.parquet`

| Attribute | Value |
|---|---:|
| Rows | 279,513 |
| Columns | 495 |
| Companies | 233 |
| Trading dates | 1,254 |
| Newly retained sector features | 6 |
| File size | 137,183,476 bytes |

SHA256:

`bc6900cd92f5d24deedda1e63989f3893040b61391f358d123aee76b833ca000`

### 13.2 Sector-Level Panel

`sector_feature_panel.parquet`

| Attribute | Value |
|---|---:|
| Rows | 13,794 |
| Columns | 8 |
| Sectors | 11 |
| Trading dates | 1,254 |
| File size | 59,023 bytes |

SHA256:

`61376f1e3811f16ffc8334eab3951527922dcc21be8a2854ec6bf036f95911fb`

The panel contains one record per Date-Sector pair and holds the six
sector-level features independently of the company-level dataset.

### 13.3 Production Audit

`production_audit.json`

The audit records:

- Source path, size, and SHA256.
- Output paths, dimensions, and SHA256 hashes.
- Company, sector, and date counts.
- Feature missing-value counts.
- Excluded redundant Score features.
- Structural validation results.
- Confirmation that the Stage 14 source was not modified.

## 14. Final Integrity Verification

A separate read-only verification was performed after saving.

All checks passed:

| Check | Result |
|---|---|
| Company dataset SHA256 matches Audit | PASS |
| Sector panel SHA256 matches Audit | PASS |
| Stage 14 source SHA256 matches Audit | PASS |
| File existence and nonzero size | PASS |
| Saved dataset dimensions | PASS |
| Company count | PASS |
| Sector count | PASS |
| Trading-date count | PASS |
| Date-Symbol uniqueness | PASS |
| Date-Sector uniqueness | PASS |
| Six retained features present | PASS |
| Two Score features absent | PASS |
| Missing-value counts match Audit | PASS |
| Stage 14 source preserved | PASS |

The verified Stage 14 source SHA256 was:

`30de937574a0c1876f1ed7c88fe36d17a4116a11703950941596d097073a3211`

No files were modified during the final integrity verification.

## 15. Limitations and Interpretation

The following limitations remain relevant:

1. Sector and industry classifications are static/current, not historical
   point-in-time classifications.
2. Sector ETFs are proxies and do not perfectly represent every company
   assigned to a sector.
3. Internal timing and date-alignment tests do not prove external vendor
   publication timestamps.
4. Missing and warm-up values remain missing by design.
5. Feature redundancy and statistical relationships do not establish
   predictive value or profitability.
6. The six features have not, by this stage alone, been proven to improve
   out-of-sample performance after transaction costs and execution effects.
7. The 20D and 63D ranks, leadership indicators, and persistence measures
   require strategy-level evaluation in subsequent research.

These features should be evaluated in the later strategy testing process
using time-aware validation and the project's next-session execution design.

## 16. Final Stage Decision

**Stage 15 — Sector Rotation Feature Engineering: COMPLETED & APPROVED**

The stage delivered:

- Six retained sector-rotation features.
- A company-level production dataset.
- A separate sector-level panel.
- A production JSON audit.
- Successful post-save integrity verification.
- Preservation of the Stage 14 source dataset.

The production outputs are preserved in the dedicated Stage 15 directory.
Stage 16 — Pairs Trading Feature Engineering remains a separate stage and
must use its own approved Stage 14 Pairs Trading input.
