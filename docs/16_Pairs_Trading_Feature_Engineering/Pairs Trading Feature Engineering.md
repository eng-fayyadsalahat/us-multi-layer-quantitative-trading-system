# Stage 16 — Pairs Trading Feature Engineering

**Project:** US Quantitative Trading Project  
**Stage:** 16  
**Status:** COMPLETED & APPROVED  
**Strategy:** Pairs Trading / Statistical Arbitrage

---

## 1. Stage Overview

Stage 16 developed the pair-level feature engineering infrastructure for the Pairs Trading strategy.

The objective was to identify statistically supported candidate pairs, evaluate hedge-ratio stability, assess spread behavior and mean reversion, incorporate two-leg liquidity measurements, and construct a validated daily model-input dataset.

The stage implemented three assessment gates:

1. Statistical Evidence Quality.
2. Hedge Ratio Stability.
3. Spread Quality, Mean Reversion & Tradability.

All three gates passed.

The final Gate 3 universe contains **532 retained pairs**, with zero static exclusions. Liquidity weaknesses are handled dynamically at the pair-date level rather than through permanent pair removal.

The final model input contains 667,128 observations, 532 unique pairs, 1,254 trading dates, and 35 columns.

## 2. Input Dataset and Pair Universe

### 2.1 Approved Input Dataset

The stage used the approved Pairs Trading strategy dataset:

`data/final_datasets/pairs_trading/pairs_trading_dataset.parquet`

| Property | Value |
|---|---:|
| Rows | 279,513 |
| Companies | 233 |
| Dates | 1,254 |
| Columns | 487 |
| Start Date | 2021-12-01 |
| End Date | 2026-11-30 |

The input dataset represents the approved strategy universe and is distinct from the final pair-level model input produced by Stage 16.

### 2.2 Pair Universe Construction

The approved universe contained 233 companies across 11 sectors.

The candidate universe consisted of 3,595 unordered same-sector pairs:

| Pair Category | Candidate Pairs |
|---|---:|
| SAME_INDUSTRY | 512 |
| SAME_SECTOR_CROSS_INDUSTRY | 3,083 |
| **Total** | **3,595** |

Canonical pair identifiers followed the format:

`SYMBOL_A__SYMBOL_B`

A minimum of 252 consecutive common trading sessions was required for rolling statistical analysis. This represented a data-availability requirement, not proof of statistical suitability.

A total of 3,433 candidate pairs satisfied this overlap requirement.

## 3. Pair Feature Engineering

The initial pair-feature panel contained:

- 3,595 candidate pairs.
- 1,254 dates.
- 4,508,130 pair-date observations.
- 21 columns.

The engineered features included:

- Rolling Correlation (60D).
- Rolling Return Beta (60D).
- Rolling Price Hedge Ratio (60D).
- Rolling Price Hedge Intercept (60D).
- Rolling Spread (60D).
- Spread Z-Score (60D).
- Mean-Reversion Theta.
- Mean-Reversion Intercept.
- Half-Life.
- Cointegration P-Value.
- FDR-adjusted Cointegration P-Value.
- FDR Significance Indicator.
- Cointegration Statistic.
- Rolling Window Start and End.
- Number of Observations.

### 3.1 Hedge Ratio and Spread

The rolling hedge ratio was estimated using regression in logarithmic price space.

The spread was defined as:

\[
Spread_t = \log(P_{A,t})-\alpha_t-\beta_t\log(P_{B,t})
\]

Where:

- \(P_A\): Price of the first asset.
- \(P_B\): Price of the second asset.
- \(\alpha\): Rolling regression intercept.
- \(\beta\): Rolling price hedge ratio.

The Z-score was calculated using the rolling spread series.

### 3.2 Half-Life Calculation

The discrete-time half-life formula was:

\[
HalfLife = \frac{-\ln(2)}{\ln(1+\theta)}
\]

For:

\[
-1 < \theta < 0
\]

The implementation was independently verified across 581,047 valid observations, with zero calculation discrepancies.

Extreme half-life values were observed when theta approached zero. Robust statistics such as the median and percentiles were therefore preferred over the mean or maximum.

## 4. Cointegration Discovery

Rolling Engle-Granger cointegration testing was conducted using:

- 252-session estimation windows.
- Re-evaluation every 21 trading sessions.
- 49 scheduled evaluation dates.
- First actual evaluation date: 2022-11-30.

Results:

| Metric | Value |
|---|---:|
| Valid Tests | 155,046 |
| Skipped Tests | 21,109 |
| FDR-Significant Test Instances | 229 |
| Unique FDR-Supported Pairs | 174 |

The 174 unique pairs consisted of:

- 25 SAME_INDUSTRY pairs.
- 149 SAME_SECTOR_CROSS_INDUSTRY pairs.

### 4.1 Multiple-Testing Correction

Benjamini-Hochberg False Discovery Rate correction was applied separately by evaluation date and pair strategy, using a 5% significance level.

The 174 unique pairs were preserved as a historical FDR-supported evidence group.

For the remaining exploratory candidates, repeated nominal p-value evidence was evaluated separately.

The exploratory threshold was:

`Nominal_P05_Count >= 5`

This threshold was treated as a preliminary statistical screen, not as equivalent to FDR-controlled evidence.

Because rolling windows overlap, repeated tests are dependent and should not be interpreted as independent confirmations.

## 5. Gate 1 — Statistical Evidence Quality

**Result: PASS**

Gate 1 evaluated the statistical evidence supporting candidate pairs.

| Classification | Pairs |
|---|---:|
| FIXED_FDR_PRESERVED | 174 |
| EXPLORATORY_STATISTICAL_PASS | 662 |
| EXPLORATORY_STATISTICAL_FAIL | 2,597 |
| NO_VALID_TESTS | 162 |
| **Total** | **3,595** |

A total of 836 pairs passed Gate 1.

The 174 FDR-supported pairs were retained as a separate evidence category, while 662 exploratory pairs passed the repeated nominal p-value criterion.

The exploratory group was not considered statistically equivalent to the FDR-preserved group.

## 6. Gate 2 — Hedge Ratio Stability

**Result: PASS**

Gate 2 evaluated the stability of rolling hedge ratios for the 836 Gate 1 pairs.

The approved thresholds were:

| Metric | Requirement |
|---|---:|
| Beta Coverage Rate | >= 0.90 |
| Daily Dominant Sign Share | >= 0.70 |
| Median Absolute Daily Change | <= 0.03 |
| P95 Absolute Daily Change | <= 0.15 |

Results:

| Classification | Pairs |
|---|---:|
| EXPLORATORY_HEDGE_STABILITY_PASS | 358 |
| EXPLORATORY_HEDGE_STABILITY_FAIL | 304 |
| FIXED_FDR_PRESERVED_STABLE | 81 |
| FIXED_FDR_PRESERVED_UNSTABLE | 93 |

All 174 FDR-preserved pairs were retained for Gate 3, including the 93 pairs classified as hedge-ratio unstable.

The 358 exploratory pairs that passed hedge-ratio stability were also retained.

Therefore:

**Final Gate 3 input: 532 pairs.**

## 7. Gate 3 — Spread Quality, Mean Reversion & Tradability

**Result: PASS**

Gate 3 assessed spread quality, mean-reversion behavior, Z-score excursions, and two-leg liquidity.

### 7.1 Input Integrity

| Property | Value |
|---|---:|
| Pairs | 532 |
| Dates | 1,254 |
| Rows | 667,128 |
| Duplicate Pair-Date Keys | 0 |

All 532 pairs were retained for assessment.

### 7.2 Spread and Mean-Reversion Statistics

| Feature | Valid Observations | Missing Observations |
|---|---:|---:|
| Spread | 616,754 | 50,374 |
| Z-Score | 585,366 | 81,762 |
| Half-Life | 581,047 | 86,081 |

Among valid theta observations:

- 581,048 were negative.
- 3,786 were positive.
- Approximately 99.35% were negative.

Half-life distribution:

| Statistic | Value |
|---|---:|
| Median | 5.7381 |
| Mean | 9.9573 |
| P90 | 14.5168 |
| P95 | 20.2476 |
| P99 | 50.1001 |
| Maximum | 160,674.03 |

The extreme maximum reflected theta values approaching zero and was not used as a mechanical exclusion criterion.

### 7.3 Z-Score Excursion Analysis

Historical Z-score excursions were grouped into episodes rather than counting each qualifying day as an independent trade.

| Absolute Z Threshold | Episodes | Median Episodes per Pair | Median Episode Length |
|---|---:|---:|---:|
| 1.0 | 49,323 | 94 | 3 days |
| 1.5 | 35,348 | 68 | 2 days |
| 2.0 | 19,781 | 38 | 2 days |
| 2.5 | 8,971 | 17 | 1.5 days |
| 3.0 | 3,435 | 6 | 1 day |

These are historical statistical episodes, not realized trades or independent profitable opportunities.

Actual trading requires explicit entry, exit, re-entry, execution, and position-management rules.

### 7.4 Liquidity Feature Engineering

Liquidity was calculated using:

\[
DollarVolume_t = Close_t \times Volume_t
\]

Rolling ADV20 and ADV63 were calculated using full rolling windows.

The liquidity datasets contained:

| Dataset | Rows | Columns |
|---|---:|---:|
| Stock Liquidity Panel | 250,252 | 8 |
| Pair Liquidity Panel | 667,128 | 19 |

Pair liquidity included:

- Leg A ADV20 and ADV63.
- Leg B ADV20 and ADV63.
- Valid volume-day counts.
- Weakest-leg ADV.
- Strongest-leg ADV.
- Liquidity imbalance.
- Both-leg validity flags.

Both legs were required to have valid liquidity observations.

A NaN-skipping minimum calculation issue was corrected to prevent an invalid leg from producing a misleading pair-level liquidity value.

### 7.5 Liquidity Results

| Metric | Result |
|---|---:|
| Valid Weakest-Leg ADV63 Observations | 615,158 |
| Invalid Weakest-Leg ADV63 Observations | 51,970 |
| Median Pair-Day Weakest-Leg ADV63 | ~$289.23M |
| Median Pair-Level Weakest-Leg ADV63 | ~$273.95M |
| Median Liquidity Imbalance | 2.21x |
| P90 Liquidity Imbalance | 14.58x |

Liquidity persistence:

| Weakest-Leg ADV63 Threshold | Pairs Meeting Threshold on >=90% of Valid Dates |
|---|---:|
| $5M | 503 |
| $10M | 503 |
| $20M | 469 |
| $50M | 427 |
| $100M | 391 |

### 7.6 Weak-Liquidity Decision

Seven pairs had median weakest-leg ADV63 below $5 million.

AXTI was particularly concentrated among these weak-liquidity pairs.

The decision was to retain all 532 pairs rather than permanently exclude these seven.

Liquidity is a dynamic trading constraint. At signal and execution time:

- Both legs must have valid liquidity information.
- The weaker leg must determine the relevant capacity constraint.
- Liquidity imbalance must be considered in position sizing.
- Actual order size and market participation must be evaluated downstream.

### 7.7 Gate 3 Final Outcome

| Property | Result |
|---|---:|
| Evaluated Pairs | 532 |
| Retained Pairs | 532 |
| Static Exclusions | 0 |
| Weak-Liquidity Pairs | 7 |

Final classification:

`RETAINED_CONDITIONAL_DYNAMIC_TRADABILITY`

Gate 3 passed, and its supporting outputs were saved and integrity verified.

## 8. Final Model Input Construction

The final model input combined:

- 21 daily pair-feature columns.
- 14 daily pair-liquidity columns.

The merge was performed using pair-date keys.

Input alignment:

| Join Result | Rows |
|---|---:|
| Both Tables | 667,128 |
| Pair Features Only | 0 |
| Pair Liquidity Only | 0 |

Final model-input dimensions:

| Property | Value |
|---|---:|
| Rows | 667,128 |
| Columns | 35 |
| Unique Pairs | 532 |
| Trading Dates | 1,254 |
| Valid ADV20 Rows | 638,034 |
| Valid ADV63 Rows | 615,158 |

### 8.1 Missing Values

Missing liquidity values were intentionally preserved.

They reflect rolling-window warm-up periods or unavailable/invalid volume observations.

The validation confirmed:

- All rows were retained.
- Pair-date keys were unique.
- Both-leg validity flags were complete.
- Invalid ADV63 observations retained missing pair-level minimum liquidity.
- Missing values were not artificially replaced.

The full-period Gate 3 assessment was kept separate from the daily model input to avoid introducing full-sample information into historical daily features.

### 8.2 Final Storage

The final model input and audit were moved to:

`data/final_datasets/dataset_to_train/`

Contents:

- `pairs_trading_model_input.parquet`
- `pairs_trading_model_input_audit.json`

The files were verified after transfer, and the original source files were removed only after successful integrity checks.

### 8.3 SHA256 Verification

**Model Input:**

`6d118a2ac293e6b17c3c4b3d388a2b594e11cb0d28be89d2cd8323f06de8af73`

**Audit File:**

`3967db2bd4784512f69d54c9f4949dbf39c59c938106afddbc5f396b5d35742f`

Both files passed SHA256 verification. The audit JSON was successfully read back.

## 9. Methodological Decisions

The following decisions were approved:

1. The 532 retained pairs form a candidate universe, not a permanent trading list.
2. Pair opportunities must be selected and ranked dynamically.
3. Historical decisions must use only information available at the decision date.
4. Full-period Gate 3 summaries must not be merged into daily model inputs.
5. Liquidity must be evaluated dynamically for both legs.
6. Large price movements must not automatically be classified as invalid observations.
7. No fourth assessment gate was introduced.
8. Next-session execution must be maintained to avoid look-ahead bias.

Current sector and industry classifications were used rather than fully point-in-time historical classifications. This remains a research limitation.

## 10. Downstream Requirements

Stage 16 produces a validated pair-level feature and liquidity dataset. It does not yet constitute a complete trading model.

Subsequent stages must address:

- Target and label construction.
- Dynamic pair ranking and selection.
- Signal generation.
- Entry, exit, and re-entry rules.
- Walk-forward model training and validation.
- Position sizing and portfolio constraints.
- Transaction costs and slippage.
- Next-session execution simulation.
- Portfolio-level performance and risk evaluation.

## 11. Final Acceptance

All three approved gates passed.

The final output contains 532 retained pairs and 667,128 daily observations across 1,254 dates.

The 35-column model input and its audit file were saved, read back, and integrity verified.

**STAGE 16 — COMPLETED & APPROVED**
