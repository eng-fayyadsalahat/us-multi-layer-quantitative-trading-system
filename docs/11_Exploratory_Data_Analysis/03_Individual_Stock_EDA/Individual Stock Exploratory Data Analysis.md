# Individual Stock Exploratory Data Analysis
## Detailed Technical Report

**Project:** US Quantitative Trading — ML Zoomcamp  
**Stage:** Individual Stock Exploratory Data Analysis  
**Dataset:** Stock, Market & Economic Integrated Dataset  
**Status:** FINAL VALIDATION — PASS  
**Universe:** 5,445 US-listed stock symbols  
**Evaluation Period:** December 1, 2021 – November 30, 2026

---

## 1. Executive Summary

The Individual Stock Exploratory Data Analysis (EDA) stage examined historical stock prices, returns, return distributions, volatility, drawdowns, trading volume, liquidity, risk-adjusted performance, cross-sectional rankings, and performance stability across multiple evaluation windows.

The analysis used the integrated stock-market-economic Parquet dataset and retained the complete 5,445-symbol stock universe.

The stage included:

- Stock data quality and coverage assessment.
- Historical price and adjusted-price analysis.
- Daily return calculation and distribution analysis.
- Historical and calendar-aligned rolling volatility.
- Drawdown and recovery analysis.
- Trading volume and descriptive liquidity analysis.
- Risk-return metrics.
- Cross-sectional performance comparisons.
- Cross-window ranking stability.
- Robustness and sensitivity analysis.
- Six final visualizations, including dedicated PPCB and WHLR diagnostics.

Final validation passed all six checks, with all 27 required output files and all six visualizations present and non-empty.

**Final technical status: PASS.**

Formal stage approval remains subject to project-owner confirmation.

---

## 2. Scope and Data Sources

### 2.1 Primary Dataset

The analysis used:

`data/processed/integration/stock_market_economic/stock_market_economic_daily.parquet`

Dataset characteristics:

| Attribute | Value |
|---|---:|
| Total rows | 5,798,033 |
| Total columns | 315 |
| Parquet row groups | 95 |
| File size | Approximately 0.303 GB |
| Unique stock symbols | 5,437 |
| Universe symbols | 5,445 |
| Trading sessions | 1,254 |
| First session | 2021-12-01 |
| Last session | 2026-11-30 |

The dataset contains stock prices, market ETF data, FRED economic information, and Treasury features.

The analysis retained the stock-level observations available in the integrated dataset rather than constructing an artificial complete stock-by-calendar Cartesian panel.

### 2.2 Stock Universe

The authoritative stock universe was:

`data/processed/stocks/us_stock_universe_master.csv`

It contained 5,445 unique symbols.

A total of 5,437 symbols had usable historical stock records, while eight symbols had no usable historical data.

The eight symbols were retained in universe-level coverage and eligibility-related audit outputs.

### 2.3 Processing Approach

Large Parquet datasets were processed using PyArrow batches and selected columns where appropriate.

Previously generated return, volatility, drawdown, and summary outputs were reused where possible.

The analysis did not modify raw stock price files or permanently exclude stocks based on EDA observations.

---

## 3. Stock Data Quality and Coverage

### 3.1 Universe Coverage

| Metric | Result |
|---|---:|
| Universe symbols | 5,445 |
| Symbols with historical records | 5,437 |
| Symbols with positive Close observations | 5,437 |
| Symbols without usable data | 8 |
| Valid positive Close observations | 5,798,032 |
| Missing Close observations | 1 |
| Non-positive Close observations | 0 |
| Missing Adjusted Close observations | 1 |
| Non-positive Adjusted Close observations | 2,226 |
| Missing Volume observations | 0 |
| Negative Volume observations | 0 |
| Zero-volume observations | 110,553 |
| OHLC-invalid observations | 1 |

### 3.2 Coverage Completeness

The stock universe coverage assessment identified:

- 5,422 symbols with complete active-period coverage.
- 15 symbols with incomplete active-period coverage.
- Eight symbols without usable historical data.

The minimum completeness among stocks with historical records was approximately 99.4395%.

The lowest-coverage example was PBK:

- First observation: 2023-05-11.
- Last observation: 2026-11-30.
- Observed sessions: 887.
- Expected active-period sessions: 892.
- Missing sessions: 5.
- Completeness: approximately 99.4395%.

Coverage classifications were descriptive diagnostics, not permanent stock eligibility decisions.

### 3.3 Symbols Without Usable Historical Data

The eight symbols were:

- CRMT
- DSGR
- HZO
- PSNL
- SST
- SVA
- SXTP
- TGHL

These symbols remained documented in the universe and were not silently removed.

### 3.4 Data Quality Exceptions

The following observations were retained and documented:

**CBSH**
- One missing Close and Adjusted Close observation on 2026-11-30.
- Volume was 1,405,121.
- The observation was preserved.

**SHEL**
- One OHLC consistency violation on 2023-01-24.
- Low was 56.259, exceeding the minimum of Open and Close.
- The raw observation was not modified.

**Non-positive Adjusted Close values**
- Total: 2,226 observations.
- AVZO: 1,249.
- DEC: 502.
- NFE: 273.
- CBIO: 202.

Close prices were positive in these records. The underlying cause was not established, so no unsupported explanation was assigned.

---

## 4. Historical Price Trends

The historical price analysis used valid positive Adjusted Close observations.

| Metric | Result |
|---|---:|
| Valid Adjusted Close observations | 5,795,806 |
| Symbols with valid adjusted prices | 5,437 |
| Symbols without valid adjusted prices | 8 |

Cross-sectional total-return statistics over each symbol's available observation period:

| Statistic | Total Return |
|---|---:|
| Mean | 16.3830% |
| Standard deviation | 168.7966 percentage points |
| Median | -14.4282% |
| 25th percentile | -80.3544% |
| 75th percentile | 48.5304% |
| Minimum | -100% |
| Maximum | 3,964.8293% |

The mean was positive while the median was negative.

This reflects a strongly asymmetric cross-sectional distribution in which a relatively small number of large winners materially influence the arithmetic mean.

These results should not be interpreted as a common-horizon investment comparison because stocks have different listing dates and active observation periods.

---

## 5. Daily Returns and Return Distributions

### 5.1 Return Dataset

Daily adjusted-price returns were calculated using consecutive available valid observations, subject to the trading-calendar continuity rules.

Output:

`time_series/individual_stock_daily_returns.parquet`

| Attribute | Result |
|---|---:|
| Rows | 5,798,033 |
| Row groups | 232 |
| File size | Approximately 0.071 GB |
| Valid daily returns | 5,790,354 |
| Symbols represented | 5,437 |

The return dataset retained observation status classifications, including unavailable previous prices and non-consecutive sessions.

### 5.2 Global Return Statistics

| Metric | Result |
|---|---:|
| Mean daily return | 0.011387 |
| Standard deviation | 25.973288 |
| Minimum | -0.992857 |
| Maximum | 62,498.999069 |
| Positive observations | 2,705,645 |
| Negative observations | 2,822,638 |
| Zero observations | 262,071 |

Extreme-return counts:

| Absolute Daily Return Threshold | Observations |
|---|---:|
| Greater than 5% | 804,099 |
| Greater than 10% | 205,789 |
| Greater than 20% | 42,395 |
| Greater than 50% | 5,416 |
| Greater than 100% | 1,300 |

The global maximum is heavily affected by a documented PPCB event and should not be interpreted as representative stock behavior.

### 5.3 Random Sampling

A random-priority sample of one million valid return observations was constructed using random seed 42.

The sample was drawn from the full return dataset rather than from the first million rows.

Selected sample percentiles:

| Percentile | Daily Return |
|---|---:|
| 1st | -12.1029% |
| 5th | -6.1050% |
| 10th | -4.0277% |
| 25th | -1.6617% |
| 50th | 0% |
| 75th | 1.4860% |
| 90th | 3.8043% |
| 95th | 6.0226% |
| 99th | 13.8614% |

These are sample-based descriptive percentiles, not exact full-population quantiles.

---

## 6. Historical and Rolling Volatility

Rolling volatility was recalculated using the complete SPY trading calendar to avoid compressing missing sessions.

Output:

`time_series/individual_stock_rolling_volatility_calendar_aligned.parquet`

The rolling windows were:

- 21 trading sessions.
- 63 trading sessions.
- 126 trading sessions.

Minimum valid observations were:

- 15 for the 21-session window.
- 45 for the 63-session window.
- 90 for the 126-session window.

### 6.1 Output Integrity

| Window | Null Values | Valid Values |
|---|---:|---:|
| 21 sessions | 83,684 | 5,714,349 |
| 63 sessions | 245,949 | 5,552,084 |
| 126 sessions | 487,206 | 5,310,827 |

Independent reconstruction for AAPL, PBK, PPCB, and WHLR matched the stored calculations exactly, including null patterns.

No invalid dates, missing symbols, negative rolling volatility values, or non-finite rolling volatility values were identified.

---

## 7. Drawdown Analysis

Drawdowns were calculated from Adjusted Close relative to each stock's running historical peak.

Output:

`time_series/individual_stock_drawdowns.parquet`

The dataset contained:

- 5,798,033 rows.
- 5,437 symbols.
- 5,437 row groups.
- Approximately 0.095 GB.

### 7.1 Recovery Analysis

| Recovery Status | Symbols |
|---|---:|
| Not recovered | 5,288 |
| Recovered | 132 |
| Insufficient history | 17 |

### 7.2 History Reliability

| Classification | Symbols |
|---|---:|
| Sufficient observations | 5,248 |
| Limited history | 172 |
| Very short history | 17 |

### 7.3 Drawdown Interpretation

| Interpretation | Symbols |
|---|---:|
| Severe drawdown | 2,605 |
| Descriptive drawdown | 1,691 |
| Extreme drawdown requiring price review | 1,124 |
| Insufficient history | 17 |

The extreme-drawdown category is a review classification, not proof that all underlying price observations are invalid.

Several stocks, including WHLR, SMX, and XXII, had extremely large historical price ranges and maximum drawdowns of -100%.

Their results require caution because extreme historical prices can materially affect running peaks and drawdown measurements.

Independent reconstruction confirmed the calculations for selected stocks.

---

## 8. Trading Volume and Descriptive Liquidity

Volume and dollar-volume diagnostics were calculated using:

`Dollar Volume = Close × Volume`

Dollar volume is a traded-notional proxy. It is not an actual cash-flow measure, order-book depth measure, or guarantee of executable liquidity.

### 8.1 Volume Quality

| Metric | Result |
|---|---:|
| Missing Volume observations | 0 |
| Invalid Volume observations | 0 |
| Negative Volume observations | 0 |
| Zero-volume observations | 110,553 |
| Mean zero-volume days per stock | 20.33 |
| Median zero-volume days per stock | 0 |
| Maximum zero-volume days | 1,096 |

### 8.2 Zero-Volume Rate

| Percentile | Zero-Volume Rate |
|---|---:|
| Mean | 3.2306% |
| Median | 0% |
| 75th | 0% |
| 90th | 7.5303% |
| 95th | 27.2522% |
| 99th | 51.9610% |
| Maximum | 87.8788% |

### 8.3 Historical Coverage Tiers

| Coverage Tier | Symbols |
|---|---:|
| Very short: fewer than 252 observations | 410 |
| Limited: 252–755 observations | 614 |
| Moderate: 756–999 observations | 150 |
| Extended: at least 1,000 observations | 4,263 |

A total of 5,027 stocks had at least 252 observations.

The 410 shorter-history stocks were excluded from selected descriptive comparisons only, not from the dataset.

### 8.4 Rolling Liquidity

Rolling liquidity was aligned to the full 1,254-session SPY calendar.

A 21-session rolling median and mean were calculated with at least 15 valid observations.

| Rolling Liquidity Status | Symbols |
|---|---:|
| Calculated | 5,424 |
| Insufficient valid windows | 13 |

The cross-sectional distribution of the median rolling dollar volume was highly right-skewed.

The mean was approximately $72.94 million, while the median was approximately $2.76 million.

These statistics are descriptive and were not used to impose permanent liquidity eligibility thresholds.

---

## 9. Risk-Return Analysis

Risk-return metrics were calculated for all 5,445 universe symbols.

The analysis used valid daily returns and retained symbols with insufficient history or no usable returns.

### 9.1 Methodology

- Sample standard deviation (`ddof=1`).
- Annualization factor: √252.
- Sharpe ratio with risk-free rate assumed to be zero.
- Sortino ratio with a zero target return.
- Downside deviation based on negative returns.
- CAGR based on each stock's available observation period.
- Calmar ratio based on CAGR and maximum drawdown.

These are descriptive historical metrics, not backtested strategy returns.

### 9.2 Return and Risk Distribution

| Metric | Mean | Median |
|---|---:|---:|
| Total Return | 16.3830% | -14.4282% |
| CAGR | 3,879.466% | -3.8796% |
| Annualized Volatility | 606.2602% | 55.8428% |
| Sharpe Ratio | 0.1944 | 0.2407 |
| Sortino Ratio | 1.7621 | 0.3743 |
| Maximum Drawdown | -65.7395% | -69.3182% |
| Calmar Ratio | 2,465.775 | -0.0655 |

The very large mean CAGR, volatility, Sortino, and Calmar values are strongly influenced by extreme observations, short histories, and documented price anomalies.

They should not be interpreted as representative expected returns.

### 9.3 History Reliability

| Reliability Tier | Symbols |
|---|---:|
| No valid returns | 9 |
| Very short: fewer than 63 returns | 68 |
| Short: 63–251 returns | 342 |
| Limited: 252–755 returns | 615 |
| Extended: at least 756 returns | 4,411 |

All 5,445 universe symbols were retained.

Eight no-data symbols and VAL, which had only one usable price observation, had no valid daily returns.

### 9.4 Independent Reconstruction

Selected stocks were independently reconstructed:

- AAPL
- AMTD
- PPCB
- WHLR
- AVZO

Volatility, Sharpe, and Sortino calculations matched the stored results.

The validation confirmed that extreme values materially influence some stock-level risk-adjusted metrics.

---

## 10. Cross-Sectional Performance Analysis

Three evaluation windows were used.

| Window | Sessions | Start | End |
|---|---:|---|---|
| One Year | 252 | 2025-11-28 | 2026-11-30 |
| Three Years | 756 | 2023-11-24 | 2026-11-30 |
| Full Period | 1,254 | 2021-12-01 | 2026-11-30 |

The expected return counts were 251, 755, and 1,253 respectively.

### 10.1 Full-Coverage Counts

| Window | Full Coverage | Partial Coverage | No Returns |
|---|---:|---:|---:|
| One Year | 5,011 | 425 | 9 |
| Three Years | 4,396 | 1,040 | 9 |
| Full Period | 4,074 | 1,362 | 9 |

Full-coverage requirements were enforced before comparative rankings were constructed.

The cross-sectional performance dataset contained 16,335 rows, representing 5,445 symbols across three evaluation windows.

### 10.2 Ranking Methodology

Rankings were based on full-coverage observations.

Metrics included:

- CAGR.
- Annualized volatility.
- Sharpe ratio.
- Sortino ratio.
- Maximum drawdown.
- Calmar ratio.

The risk-free rate for Sharpe and Sortino was assumed to be zero.

Ranking results are descriptive historical comparisons and are not investment recommendations.

---

## 11. Cross-Window Performance Stability

A common cohort of 4,074 stocks with full coverage across all three windows was used for cross-window stability analysis.

This prevented changing sample composition from being mistaken for ranking instability.

### 11.1 Pairwise Spearman Rank Correlations

| Metric | 1Y vs 3Y | 1Y vs Full | 3Y vs Full |
|---|---:|---:|---:|
| CAGR | 0.632963 | 0.604878 | 0.812613 |
| Sharpe | 0.599480 | 0.533429 | 0.824416 |
| Sortino | 0.574052 | 0.505869 | 0.811571 |
| Calmar | 0.672062 | 0.627755 | 0.846486 |

The three-year and full-period rankings were generally more strongly associated than the one-year rankings with longer historical windows.

This suggests meaningful dependence of cross-sectional rankings on the selected evaluation horizon.

### 11.2 Top-Decile Overlap

The top decile contained 408 stocks in each comparison window.

Overlap percentages:

| Metric | 1Y vs 3Y | 1Y vs Full | 3Y vs Full |
|---|---:|---:|---:|
| CAGR | 32.60% | 24.26% | 49.75% |
| Sharpe | 33.09% | 25.49% | 55.64% |
| Sortino | 32.11% | 26.23% | 52.94% |
| Calmar | 29.90% | 22.79% | 47.79% |

The Jaccard overlap was lower than the raw overlap percentage because it uses the union of the two top-decile sets as its denominator.

The results demonstrate that the identities of top-performing stocks can change substantially across evaluation horizons.

### 11.3 Persistent Leaders

The number of stocks consistently in the top decile across all three windows was:

| Metric | Persistent Leaders |
|---|---:|
| CAGR | 65 |
| Sharpe | 71 |
| Sortino | 73 |
| Calmar | 52 |

A total of 45 stocks were persistent top-decile leaders in at least three of the four metrics.

Twenty stocks were persistent top-decile leaders across all four metrics:

AMRX, ASX, ATI, AXGN, CAKE, CMTV, CRWD, DELL, ETON, GKOS, KNSA, MU, ORKA, OSW, R, RVMD, TRGP, VCTR, WT, and XERS.

Persistence is a descriptive historical property, not a guarantee of future performance.

### 11.4 Rank Stability Interpretation

Rank stability measures consistency of relative position, not the quality of performance.

Some stocks maintained relatively stable low rankings, while others maintained relatively stable high rankings.

Consequently, a low rank standard deviation alone should not be interpreted as evidence of an attractive investment.

---

## 12. Robustness and Sensitivity Analysis

The robustness analysis examined whether extreme observations materially influenced cross-sectional performance comparisons.

### 12.1 Extreme-Case Sensitivity

A sensitivity-only analysis excluded 20 extreme-case symbols:

AMTD, ATXG, BESS, BURU, CCG, COSM, DFSC, DKI, ELPW, INHD, LICN, MI, MSLE, NFE, NORD, PPCB, QUCY, SILO, SPWR, and TPST.

This was a temporary sensitivity exercise, not a permanent universe exclusion.

Rank correlations among the remaining stocks were 1.0 in the reported comparison.

### 12.2 Winsorization Sensitivity

Daily returns were clipped at:

- ±20%.
- ±50%.
- ±100%.

These were alternative sensitivity scenarios. The original baseline data and metrics were preserved.

Sharpe rankings were comparatively robust, while Sortino top-decile membership was highly sensitive to clipping.

Across the examined Sortino scenarios, top-decile membership overlap with the baseline was 0%.

This is an important distinction:

- Broad rank correlation can remain relatively high.
- Membership in the extreme upper tail can nevertheless change substantially.

### 12.3 PPCB Sensitivity

PPCB had a baseline full-period Sortino ratio of approximately 7,113.493.

Under the clipping scenarios, its Sortino ratio changed substantially:

| Scenario | PPCB Sortino |
|---|---:|
| Baseline | 7,113.493 |
| ±20% | -2.418 |
| ±50% | -0.898 |
| ±100% | 0.126 |

This illustrates how a single extreme return can dominate downside-adjusted performance calculations.

No clipping was applied to the baseline dataset.

### 12.4 Baseline Reconstruction

The robustness reconstruction matched 13,481 baseline metric records.

- Mismatches: 0.
- Maximum numerical difference: approximately 6.37 × 10⁻¹².

The reconstructed results therefore matched the baseline calculations within numerical precision.

---

## 13. Documented Price Anomalies and Exceptions

### 13.1 PPCB

PPCB experienced a documented extreme price and return anomaly on 2025-01-29.

Key evidence:

- Previous Adjusted Close: 0.10.
- Current Close: 6,250.
- Current Adjusted Close: 6,250.
- Daily return: approximately 62,498.999 in decimal-return representation.
- Current volume: 3.
- Close and Adjusted Close were consistent.
- Adjustment ratio: 1.0.
- OHLC structural checks passed.
- Volume context was extremely low.
- Root cause remained unconfirmed.

The observation was retained and flagged.

The separately documented PPCB observation on 2025-01-22 remains a previously recorded exception and was not reopened as part of this stage.

### 13.2 WHLR

WHLR exhibited extremely large historical price values and frequent zero-volume observations.

Key observations from the earlier source investigation:

- 1,254 source observations.
- 984 observations with extreme OHLC values exceeding one million.
- 971 zero-volume observations.
- 77.43% zero-volume rate.
- 1,254 observations matched the integrated source records.
- No source modifications were made.

The underlying cause was not established.

WHLR was retained in the analysis and received a dedicated diagnostic visualization.

### 13.3 Other Exceptions

The previously documented SHEL, CBSH, and non-positive Adjusted Close observations remained part of the exception context.

No unsupported causal explanation was assigned.

No permanent stock exclusions were introduced.

---

## 14. Final Visualizations

Six PNG visualizations were generated successfully.

| Visualization | Output |
|---|---|
| Annualized Return by Evaluation Window | `individual_stock_annualized_return_by_window.png` |
| Risk vs Return | `individual_stock_risk_vs_return.png` |
| Sharpe Ratio Distribution | `individual_stock_sharpe_ratio_distribution.png` |
| Top 20 Stocks by Sharpe | `individual_stock_top20_sharpe_window_comparison.png` |
| PPCB Anomaly Diagnostics | `individual_stock_ppcb_anomaly_diagnostics.png` |
| WHLR Anomaly Diagnostics | `individual_stock_whlr_anomaly_diagnostics.png` |

All six files were verified to exist and have non-zero file sizes.

The PPCB and WHLR plots use specialized scales to make extreme price and return behavior more interpretable.

---

## 15. Output Inventory

The final validation confirmed the presence of 27 required output files.

### 15.1 Summary Outputs

Stored under:

`data/processed/eda/individual_stock/summaries/`

Major outputs include:

- `individual_stock_coverage_summary.csv`
- `individual_stock_price_trends.csv`
- `individual_stock_return_statistics.csv`
- `individual_stock_risk_return_summary.csv`
- `individual_stock_drawdown_summary.csv`
- `individual_stock_volume_liquidity_summary.csv`
- `individual_stock_rolling_liquidity_summary.csv`
- `individual_stock_cross_sectional_performance.csv`
- `individual_stock_cross_sectional_window_summary.csv`
- `individual_stock_cross_sectional_rankings.csv`
- `individual_stock_cross_sectional_ranking_summary.csv`

### 15.2 Distribution Outputs

Stored under:

`data/processed/eda/individual_stock/distributions/`

- `individual_stock_return_distribution_summary.csv`

### 15.3 Diagnostic Outputs

Stored under:

`data/processed/eda/individual_stock/diagnostics/`

Major outputs include:

- PPCB exception documentation.
- Common-cohort metric availability.
- Common-cohort rank correlations.
- Common-cohort top-decile overlap.
- Common-cohort symbol rank stability.
- Cross-window metric stability summary.
- Cross-window symbol stability.
- Persistent top-decile leaders.
- Most stable cross-window ranks.
- Cross-metric persistent leader consensus.
- Cross-metric consensus summary.
- Cross-metric persistence by metric.

### 15.4 Time-Series Outputs

Stored under:

`data/processed/eda/individual_stock/time_series/`

- `individual_stock_daily_returns.parquet`
- `individual_stock_rolling_volatility_calendar_aligned.parquet`
- `individual_stock_drawdowns.parquet`

### 15.5 Visualization Outputs

Stored under:

`data/processed/eda/individual_stock/plots/`

All six visualizations listed in Section 14.

---

## 16. Methodological Limitations

The following limitations must be considered when interpreting the results.

1. **Unequal stock histories:** Stocks have different listing dates and active observation periods. Full-period and shorter-window comparisons require explicit coverage controls.

2. **Extreme price observations:** Some stocks have exceptionally large historical prices or returns. These can materially influence means, CAGR, volatility, Sortino, Calmar, and drawdown statistics.

3. **Risk-free rate assumption:** Sharpe and Sortino ratios use a zero risk-free rate and should not be interpreted as excess-return metrics against an actual financing benchmark.

4. **Liquidity proxy:** Close multiplied by Volume is a traded-notional proxy, not an executable liquidity measure.

5. **Zero-volume observations:** Zero-volume days can affect the interpretation of price changes and liquidity statistics.

6. **Historical metric instability:** Cross-sectional rankings differ across evaluation horizons. Historical leaders do not necessarily remain leaders.

7. **Corporate actions and data anomalies:** Extreme returns may reflect corporate events, data issues, or other causes. Root causes were not assumed without evidence.

8. **Descriptive analysis only:** This stage does not establish strategy profitability or transaction-cost-adjusted performance.

9. **No execution model:** Price observations are associated with trading-session information. Any downstream strategy must respect signal timing and execution constraints, including next-session execution where appropriate.

10. **No investment eligibility decisions:** EDA classifications and diagnostic flags are not permanent universe filters.

---

## 17. Final Validation

The corrected final validation cell checked all required output paths and the complete universe reconciliation.

| Validation Item | Result |
|---|---:|
| Required output files | 27/27 PASS |
| Visualizations | 6/6 PASS |
| Unique universe symbols | 5,445 |
| Coverage summary symbols | 5,445 |
| Missing universe symbols | 0 |
| Unexpected symbols | 0 |
| PPCB exception documentation | PASS |
| Required output directories | PASS |
| Final validation checks | 6/6 PASS |

The earlier validation failure was caused by incorrect expected output paths. The files were present in their actual `distributions` and `diagnostics` directories. The corrected validation passed.

### Final Technical Status

**INDIVIDUAL STOCK EDA — FINAL VALIDATION: PASS**

All required analytical outputs and visualizations were generated and verified.

The complete stock universe was retained, and documented exceptions were preserved without modifying source data.

Formal project-stage approval remains subject to explicit project-owner confirmation.

---

## 18. Conclusion

The Individual Stock EDA stage established a broad descriptive foundation for subsequent quantitative research.

It provides:

- Historical stock price and return characteristics.
- Coverage and data-quality diagnostics.
- Volatility and drawdown measurements.
- Trading-volume and liquidity proxies.
- Risk-adjusted performance comparisons.
- Cross-sectional rankings over multiple horizons.
- Cross-window and cross-metric stability evidence.
- Robustness and sensitivity results.
- Documented anomaly and exception records.

The most important analytical finding is that cross-sectional performance rankings are sensitive to evaluation horizon and extreme observations, particularly for downside-adjusted metrics.

These results should inform subsequent feature engineering, universe eligibility design, strategy construction, and validation—not be treated as direct trading recommendations.

**End of Report**
