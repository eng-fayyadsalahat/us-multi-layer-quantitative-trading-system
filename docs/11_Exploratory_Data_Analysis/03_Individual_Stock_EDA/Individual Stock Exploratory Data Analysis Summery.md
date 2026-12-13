# Individual Stock Exploratory Data Analysis
## Concise Technical Report

**Project:** US Quantitative Trading — ML Zoomcamp  
**Stage:** Individual Stock Exploratory Data Analysis  
**Status:** FINAL VALIDATION — PASS  
**Universe:** 5,445 US-listed stock symbols  
**Period:** December 1, 2021 – November 30, 2026

---

## 1. Objective

The objective of this stage was to perform a comprehensive descriptive analysis of individual US stocks before proceeding to subsequent quantitative strategy research.

The analysis covered:

- Stock data quality and historical coverage.
- Price trends and daily returns.
- Return distributions.
- Historical and rolling volatility.
- Drawdowns and recovery.
- Trading volume and liquidity proxies.
- Risk-adjusted performance.
- Cross-sectional performance rankings.
- Cross-window stability.
- Robustness and sensitivity analysis.
- Price anomaly diagnostics.

---

## 2. Dataset Overview

Source:

`data/processed/integration/stock_market_economic/stock_market_economic_daily.parquet`

| Attribute | Value |
|---|---:|
| Dataset rows | 5,798,033 |
| Dataset columns | 315 |
| Parquet row groups | 95 |
| Stock universe | 5,445 |
| Symbols with historical records | 5,437 |
| Trading sessions | 1,254 |
| Period | 2021-12-01 to 2026-11-30 |

The complete universe was retained. Eight symbols had no usable historical records.

---

## 3. Key Data Quality Findings

| Metric | Result |
|---|---:|
| Valid positive Close observations | 5,798,032 |
| Missing Close observations | 1 |
| Non-positive Adjusted Close observations | 2,226 |
| Zero-volume observations | 110,553 |
| OHLC-invalid observations | 1 |
| Symbols with complete active-period coverage | 5,422 |
| Symbols with incomplete active-period coverage | 15 |
| Symbols without usable data | 8 |

The minimum active-period coverage among stocks with historical records was approximately 99.4395%.

All identified exceptions were retained and documented.

---

## 4. Price and Return Analysis

Valid positive Adjusted Close observations: 5,795,806.

Cross-sectional total-return statistics:

| Metric | Result |
|---|---:|
| Mean | 16.3830% |
| Median | -14.4282% |
| Standard deviation | 168.7966 pp |
| Minimum | -100% |
| Maximum | 3,964.8293% |

Daily return dataset:

- 5,798,033 rows.
- 5,790,354 valid returns.
- 5,437 symbols represented.

The return distribution contains substantial tails and extreme observations.

The maximum return is associated with a documented PPCB event and should not be interpreted as representative market behavior.

---

## 5. Volatility and Drawdowns

Calendar-aligned rolling volatility was calculated over 21, 63, and 126 SPY trading sessions.

Independent reconstruction for selected symbols matched the stored results.

Drawdown analysis identified:

| Recovery Status | Symbols |
|---|---:|
| Not recovered | 5,288 |
| Recovered | 132 |
| Insufficient history | 17 |

A total of 1,124 stocks were classified as having extreme drawdowns requiring price review.

This classification is diagnostic and does not automatically indicate invalid data.

---

## 6. Trading Volume and Liquidity

Volume observations contained:

- Zero missing values.
- Zero negative values.
- 110,553 zero-volume observations.

Dollar volume was calculated as:

`Close × Volume`

This was treated as a traded-notional proxy rather than executable liquidity.

A 21-session calendar-aligned rolling liquidity analysis was completed for the stock universe.

No permanent liquidity eligibility thresholds were imposed.

---

## 7. Risk-Return Analysis

Risk-return metrics included:

- Total return.
- CAGR.
- Annualized volatility.
- Sharpe ratio.
- Sortino ratio.
- Downside deviation.
- Maximum drawdown.
- Calmar ratio.

Sharpe and Sortino ratios used a zero risk-free rate.

The distributions of CAGR, volatility, Sortino, and Calmar were strongly influenced by extreme observations and short histories.

All 5,445 universe symbols were retained, including symbols without valid returns.

Independent reconstruction of selected stocks matched the stored metrics.

---

## 8. Cross-Sectional Performance

Three evaluation windows were compared:

| Window | Sessions | Full-Coverage Stocks |
|---|---:|---:|
| One Year | 252 | 5,011 |
| Three Years | 756 | 4,396 |
| Full Period | 1,254 | 4,074 |

Full-coverage observations were used for comparative rankings.

Metrics included CAGR, volatility, Sharpe, Sortino, maximum drawdown, and Calmar.

---

## 9. Cross-Window Stability

A common cohort of 4,074 stocks was used.

### Spearman Rank Correlations

| Metric | 1Y vs 3Y | 1Y vs Full | 3Y vs Full |
|---|---:|---:|---:|
| CAGR | 0.6330 | 0.6049 | 0.8126 |
| Sharpe | 0.5995 | 0.5334 | 0.8244 |
| Sortino | 0.5741 | 0.5059 | 0.8116 |
| Calmar | 0.6721 | 0.6278 | 0.8465 |

Top-decile overlap was relatively low between the one-year and longer evaluation windows.

Persistent top-decile leaders across all three windows:

| Metric | Stocks |
|---|---:|
| CAGR | 65 |
| Sharpe | 71 |
| Sortino | 73 |
| Calmar | 52 |

A total of 20 stocks remained persistent top-decile leaders across all four metrics.

These results demonstrate that historical cross-sectional rankings depend materially on the evaluation horizon.

---

## 10. Robustness and Sensitivity

The stage included:

- Extreme-case sensitivity analysis.
- Winsorization at ±20%, ±50%, and ±100%.
- Top-decile membership comparisons.
- Baseline metric reconstruction.
- Cross-window and cross-metric stability checks.

The analysis showed that Sharpe rankings were comparatively robust, while Sortino top-decile membership was highly sensitive to extreme observations.

The baseline reconstruction matched 13,481 records with zero mismatches.

Sensitivity scenarios did not modify baseline data or introduce permanent stock exclusions.

---

## 11. Documented Exceptions

### PPCB
- Extreme price and return event on 2025-01-29.
- Previous Close: 0.10.
- Current Close and Adjusted Close: 6,250.
- Daily return: approximately 62,498.999 in decimal-return representation.
- Volume: 3.
- Root cause unconfirmed.
- Retained and flagged.

The separately documented January 22, 2025 PPCB observation was preserved without reopening its investigation.

### WHLR
- 1,254 historical observations.
- 984 extreme OHLC observations.
- 971 zero-volume observations.
- 77.43% zero-volume rate.
- Source consistency confirmed.
- Root cause unconfirmed.
- Retained and flagged.

Other documented exceptions included SHEL, CBSH, and non-positive Adjusted Close observations.

No raw source data was modified.

---

## 12. Final Visualizations

Six visualizations were generated and verified:

1. Annualized Return by Evaluation Window.
2. Risk vs Return.
3. Sharpe Ratio Distribution.
4. Top 20 Stocks by Sharpe — Window Comparison.
5. PPCB Anomaly Diagnostics.
6. WHLR Anomaly Diagnostics.

All six PNG files were present and non-empty.

---

## 13. Final Validation

| Validation | Result |
|---|---:|
| Required output files | 27/27 PASS |
| Visualizations | 6/6 PASS |
| Universe symbols | 5,445 |
| Missing universe symbols | 0 |
| Unexpected symbols | 0 |
| PPCB exception documented | PASS |
| Required output directories | PASS |
| Final validation checks | 6/6 PASS |

### Final Technical Status

**INDIVIDUAL STOCK EDA — FINAL VALIDATION: PASS**

All required analytical outputs were generated and verified.

The full stock universe was retained, documented exceptions were preserved, and no raw source data was modified.

---

## 14. Limitations

- Stocks have different historical observation periods.
- Extreme observations can materially distort performance and risk metrics.
- Sharpe and Sortino ratios assume a zero risk-free rate.
- Dollar volume is a descriptive liquidity proxy.
- Cross-sectional rankings are sensitive to evaluation horizon.
- Extreme price observations may have unconfirmed causes.
- This stage is descriptive EDA, not a trading-strategy backtest.
- No permanent stock eligibility or exclusion decisions were made.

---

## 15. Conclusion

The Individual Stock EDA stage successfully established a descriptive analytical foundation for subsequent quantitative research.

It provides stock-level data quality diagnostics, historical returns, volatility, drawdowns, liquidity proxies, risk-adjusted performance, cross-sectional rankings, stability analysis, and documented anomaly evidence.

The findings highlight the importance of history coverage, extreme-observation sensitivity, and evaluation-window consistency when constructing quantitative stock strategies.

**Technical validation: PASS.**

**Formal project-stage approval: Pending project-owner confirmation.**

**End of Report**
