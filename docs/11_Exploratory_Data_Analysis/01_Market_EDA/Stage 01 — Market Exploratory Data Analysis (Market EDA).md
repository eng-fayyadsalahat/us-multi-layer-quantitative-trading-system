# Stage 01 — Market Exploratory Data Analysis (Market EDA)

**Stage:** `01_market_eda`  
**Notebook:** `notebooks/10_exploratory_data_analysis/01_market_eda/market_eda.ipynb`  
**Status:** `COMPLETED — VALIDATION PASSED`  
**Validation Result:** 53 Passed / 0 Failed

---

## 1. Objective

The objective of this stage was to conduct a comprehensive exploratory analysis of the four major US market ETFs used as market-level reference instruments in the quantitative trading project.

The analysis examined:

- Market price trends and cumulative performance.
- Daily return behavior and statistical distributions.
- Short-term and medium-term volatility.
- Drawdowns and recovery behavior.
- Trading volume and estimated dollar volume.
- Cross-ETF correlations and rolling correlations.
- Relative performance and risk-adjusted performance.
- Historical market trend and volatility regimes.
- ETF performance conditional on the previous trading session's market regime.

The analysis was descriptive and exploratory. No trading strategy was trained, optimized, or backtested in this stage.

## 2. Dataset and Scope

Four market ETFs were analyzed:

| Ticker | Market Representation |
|---|---|
| SPY | S&P 500 |
| QQQ | Nasdaq-100 |
| IWM | Russell 2000 |
| DIA | Dow Jones Industrial Average |

### Dataset Coverage

| Metric | Value |
|---|---:|
| Number of ETFs | 4 |
| Trading Sessions | 1,254 |
| First Date | 2021-12-01 |
| Last Date | 2026-11-30 |
| Total ETF Observations | 5,016 |
| Return Frequency | Daily |
| Adjusted Price Field | `Adj_Close` |
| Volatility Windows | 21 and 63 trading sessions |
| Trading Calendar | Approved SPY trading calendar |

The analysis used the already integrated market data extracted into `market_data`. Subsequent cells reused this in-memory dataset rather than repeatedly loading the large integrated Parquet file.

## 3. Data Quality and Coverage

All four ETFs passed the market data quality and coverage checks.

| Quality Check | SPY | QQQ | IWM | DIA |
|---|---:|---:|---:|---:|
| Observations | 1,254 | 1,254 | 1,254 | 1,254 |
| Missing OHLC Values | 0 | 0 | 0 | 0 |
| Missing Adjusted Close | 0 | 0 | 0 | 0 |
| Missing Volume | 0 | 0 | 0 | 0 |
| Non-finite Values | 0 | 0 | 0 | 0 |
| Non-positive Prices | 0 | 0 | 0 | 0 |
| Negative Volume | 0 | 0 | 0 | 0 |
| Zero Volume | 0 | 0 | 0 | 0 |
| OHLC Violations | 0 | 0 | 0 | 0 |
| Duplicate Dates | 0 | 0 | 0 | 0 |
| Invalid Dates | 0 | 0 | 0 | 0 |
| Missing Trading Sessions | 0 | 0 | 0 | 0 |

All four ETFs have complete coverage across the approved 1,254-session calendar.

**Conclusion:** Market ETF data passed the quality and temporal coverage checks required for this EDA stage.

---

## 4. Methodology and Mathematical Formulations

### 4.1 Adjusted Price Analysis

Adjusted closing prices were used as the primary price series for return and performance calculations.

The adjusted price series accounts for relevant historical price adjustments, including distributions and stock splits as reflected by the data provider.

The percentage change in adjusted price was calculated as:

\[
R_t = \frac{P_t^{Adj}}{P_{t-1}^{Adj}} - 1
\]

Where:

- \(R_t\): Daily adjusted return at time \(t\).
- \(P_t^{Adj}\): Adjusted closing price at time \(t\).
- \(P_{t-1}^{Adj}\): Previous trading session's adjusted closing price.

The first observation has no previous price and therefore produces no daily return.

### 4.2 Normalized Price Comparison

To compare ETFs with different initial price levels, adjusted prices were normalized to a common starting value of 100:

\[
N_t = \frac{P_t^{Adj}}{P_0^{Adj}} \times 100
\]

Where:

- \(N_t\): Normalized price index.
- \(P_t^{Adj}\): Adjusted price at time \(t\).
- \(P_0^{Adj}\): Initial adjusted price.

This allows relative price performance to be compared on a common scale.

### 4.3 Cumulative Returns

Cumulative performance was calculated through geometric compounding:

\[
CR_t = \prod_{i=1}^{t}(1+R_i)-1
\]

The corresponding investment value, assuming an initial investment of 100, is:

\[
W_t = 100(1+CR_t)
\]

This method accounts for the compounding of daily returns.

### 4.4 Return Distribution Statistics

The analysis calculated:

- Mean.
- Median.
- Standard deviation.
- Variance.
- Minimum and maximum.
- First and third quartiles.
- Interquartile range.
- Skewness.
- Excess kurtosis.
- IQR-based statistical outliers.

The interquartile range is:

\[
IQR = Q_3-Q_1
\]

The lower and upper IQR fences are:

\[
L = Q_1-1.5(IQR)
\]

\[
U = Q_3+1.5(IQR)
\]

An observation outside these fences is classified as a statistical outlier for descriptive analysis.

**Important:** An IQR outlier is not automatically a data error or an invalid market observation.

### 4.5 Rolling Volatility

Rolling volatility was calculated using two windows:

- 21 trading sessions.
- 63 trading sessions.

For a rolling window of length \(n\), daily volatility is:

\[
\sigma_{t,n} =
\sqrt{
\frac{1}{n-1}
\sum_{i=0}^{n-1}
(R_{t-i}-\bar R_{t,n})^2
}
\]

Annualized volatility is:

\[
\sigma_{annualized}=\sigma_{daily}\sqrt{252}
\]

Where:

- \(R_t\): Daily return.
- \(\bar R_{t,n}\): Mean return over the rolling window.
- \(n\): Rolling window length.
- 252: Approximate number of US trading sessions per year.

The 21-session window represents shorter-term volatility, while the 63-session window represents a broader medium-term volatility horizon.

### 4.6 Drawdown Analysis

A wealth index was constructed from compounded daily returns:

\[
W_t = \prod_{i=1}^{t}(1+R_i)
\]

The running historical peak is:

\[
H_t = \max_{s \leq t}(W_s)
\]

Drawdown is:

\[
DD_t = \frac{W_t}{H_t}-1
\]

Maximum drawdown is:

\[
MDD = \min_t(DD_t)
\]

The recovery date is the first subsequent trading session on which the wealth index returns to or exceeds the previous peak.

This analysis measures the depth and duration of historical losses relative to previous wealth peaks.

### 4.7 Trading Volume and Dollar Volume

Daily trading volume was analyzed directly from the ETF source data.

Estimated dollar volume was calculated as:

\[
DV_t = Close_t \times Volume_t
\]

A 21-session rolling average was also calculated:

\[
\overline{V}_{21,t} =
\frac{1}{21}\sum_{i=0}^{20}V_{t-i}
\]

The same rolling calculation was applied to estimated dollar volume.

**Limitation:** Close multiplied by Volume is an approximate dollar-volume measure, not an exact measure of executed transaction value or market liquidity.

### 4.8 Correlation Analysis

Pearson correlation was calculated to measure linear association between ETF daily returns:

\[
\rho_{X,Y} =
\frac{Cov(X,Y)}{\sigma_X\sigma_Y}
\]

Spearman rank correlation was also calculated to measure rank-based association.

Rolling correlations were calculated over 63 trading sessions:

\[
\rho_{t,63} =
Corr(R_{X,t-62:t},R_{Y,t-62:t})
\]

The analysis included:

- Pearson correlation matrix.
- Spearman correlation matrix.
- Rolling 63-session correlations.
- Mean, median, minimum, maximum, standard deviation, and latest rolling correlation.

Correlation measures association, not causality or cointegration.

### 4.9 Performance and Risk-Adjusted Metrics

Total return:

\[
R_{total} =
\left(\prod_{t=1}^{N}(1+R_t)-1\right)\times100
\]

Annualized return:

\[
R_{annualized} =
\left[
\prod_{t=1}^{N}(1+R_t)
\right]^{252/N}-1
\]

Annualized volatility:

\[
\sigma_{annualized}=\sigma_{daily}\sqrt{252}
\]

Sharpe Ratio, using a zero risk-free rate:

\[
Sharpe =
\frac{\bar R_{daily}}{\sigma_{daily}}\sqrt{252}
\]

Sortino Ratio, using downside deviation:

\[
Sortino =
\frac{\bar R_{daily}}{\sigma_{downside}}\sqrt{252}
\]

Where downside deviation is calculated from negative daily returns relative to the zero-return threshold.

Calmar Ratio:

\[
Calmar =
\frac{R_{annualized}}{|MDD|}
\]

The ratios are expressed using consistent decimal return units in the calculations.

**Important limitation:** Sharpe and Sortino use a zero risk-free-rate assumption. These metrics are preliminary descriptive comparisons, not final strategy evaluation metrics.

### 4.10 Market Trend Regimes

Market trend regimes were derived from SPY adjusted closing prices using 50-session and 200-session moving averages.

The moving averages are:

\[
MA_{50,t} =
\frac{1}{50}\sum_{i=0}^{49}P_{t-i}^{Adj}
\]

\[
MA_{200,t} =
\frac{1}{200}\sum_{i=0}^{199}P_{t-i}^{Adj}
\]

Trend classification:

- **BULLISH:** Price above MA200 and MA50 above MA200.
- **BEARISH:** Price below MA200 and MA50 below MA200.
- **NEUTRAL:** Neither bullish nor bearish condition is satisfied.
- **INSUFFICIENT_HISTORY:** Required moving-average history is unavailable.

### 4.11 Volatility Regimes

Volatility regimes were derived from 21-session annualized SPY volatility.

Historical thresholds were calculated using expanding historical distributions:

\[
L_t = Q_{0.25}(\sigma_1,\ldots,\sigma_{t-1})
\]

\[
U_t = Q_{0.75}(\sigma_1,\ldots,\sigma_{t-1})
\]

Where:

- \(L_t\): Historical 25th percentile.
- \(U_t\): Historical 75th percentile.
- Only observations available before session \(t\) are used.

Classification:

- **LOW_VOLATILITY:** Current volatility below the historical lower threshold.
- **HIGH_VOLATILITY:** Current volatility above the historical upper threshold.
- **NORMAL_VOLATILITY:** Current volatility between the thresholds.
- **INSUFFICIENT_HISTORY:** Historical threshold cannot yet be calculated.

The thresholds use past observations through a one-session shift, avoiding the use of future volatility information.

### 4.12 SPY Return Regime

A 63-session adjusted-price return was calculated:

\[
R_{63,t} =
\frac{P_t^{Adj}}{P_{t-63}^{Adj}}-1
\]

The return regime was classified as positive, negative, or flat according to the sign of this return.

### 4.13 Combined Market Regime

The combined regime was constructed from the trend and volatility classifications:

\[
MarketRegime_t =
TrendRegime_t + \_ + VolatilityRegime_t
\]

Sessions without sufficient history in either component were classified as `INSUFFICIENT_HISTORY`.

### 4.14 Performance by Previous-Session Regime

To reduce look-ahead risk, ETF returns were evaluated against the market regime known at the previous trading session.

Conceptually:

\[
Performance_t =
f(MarketRegime_{t-1},R_{ETF,t})
\]

The analysis summarized:

- Number of observations.
- Mean daily return.
- Median daily return.
- Daily volatility.
- Positive return ratio.
- Compounded return.
- Sample-size classification.

This is a descriptive conditional-performance analysis, not a simulated trading strategy.

---

## 5. Market Price and Return Findings

### 5.1 Adjusted Price Performance

| ETF | First Adjusted Price | Last Adjusted Price | Period Change |
|---|---:|---:|---:|
| SPY | 421.3537 | 732.9200 | 73.9441% |
| QQQ | 375.7208 | 658.1500 | 75.1700% |
| IWM | 200.4754 | 273.6000 | 36.4756% |
| DIA | 312.5130 | 507.4300 | 62.3708% |

QQQ recorded the highest adjusted-price appreciation, followed closely by SPY.

IWM recorded the lowest appreciation among the four ETFs over the examined period.

### 5.2 Daily Returns

| ETF | Mean Daily Return | Daily Return Std |
|---|---:|---:|
| SPY | 0.0503% | 1.1052% |
| QQQ | 0.0559% | 1.4966% |
| IWM | 0.0349% | 1.4191% |
| DIA | 0.0432% | 0.9500% |

QQQ recorded the highest average daily return and DIA the lowest daily return standard deviation.

All four ETFs had 1,253 valid daily return observations.

### 5.3 Return Distribution

All four ETFs exhibited positive skewness and positive excess kurtosis.

This indicates that the observed return distributions were not perfectly symmetric and exhibited heavier tails than a normal distribution under the excess-kurtosis convention.

IQR outliers were retained as descriptive observations and were not automatically treated as invalid data.

---

## 6. Volatility Findings

| ETF | 21D Latest Annualized Volatility | 63D Latest Annualized Volatility |
|---|---:|---:|
| SPY | 31.7327% | 19.9208% |
| QQQ | 48.0464% | 31.0084% |
| IWM | 30.9055% | 20.7788% |
| DIA | 26.2119% | 17.1696% |

At the final observation date, 2026-11-30, the 21-session volatility was higher than the 63-session volatility for all four ETFs.

QQQ had the highest latest volatility in both windows, while DIA had the lowest.

These observations describe the volatility structure at the end of the sample and do not establish the cause of the differences.

---

## 7. Drawdown Findings

| ETF | Maximum Drawdown | Peak Date | Trough Date | Recovery Date |
|---|---:|---|---|---|
| SPY | -24.4964% | 2022-01-03 | 2022-10-12 | 2023-12-13 |
| QQQ | -35.1187% | 2021-12-27 | 2022-11-03 | 2023-12-13 |
| IWM | -27.5031% | 2024-11-25 | 2025-04-08 | 2025-09-11 |
| DIA | -20.7572% | 2022-01-04 | 2022-09-30 | 2023-11-29 |

All four ETFs recovered from their identified maximum drawdowns within the available sample.

QQQ experienced the deepest maximum drawdown, while DIA experienced the least severe maximum drawdown.

---

## 8. Volume Findings

All four ETFs had:

- 1,254 volume observations.
- No missing volume.
- No negative volume.
- No zero-volume sessions.

Estimated average dollar volume was highest for SPY, followed by QQQ, IWM, and DIA.

The estimated dollar-volume measure is a descriptive proxy and should not be interpreted as a complete liquidity assessment.

---

## 9. Correlation Findings

### Pearson Correlation

| ETF Pair | Pearson Correlation |
|---|---:|
| SPY–QQQ | 0.9515 |
| SPY–DIA | 0.9116 |
| SPY–IWM | 0.8533 |
| IWM–DIA | 0.8371 |
| QQQ–IWM | 0.7817 |
| QQQ–DIA | 0.7816 |

SPY–QQQ exhibited the strongest Pearson correlation.

QQQ–DIA exhibited the weakest Pearson correlation among the six pairs, although its correlation remained positive.

Rolling 63-session correlation analysis showed that the strength of relationships changed over time. QQQ–IWM and QQQ–DIA exhibited relatively high rolling-correlation variability.

**Pairs trading implication:** Correlation alone is insufficient to establish a valid statistical arbitrage pair. Cointegration, stationarity, hedge ratios, spread behavior, and half-life must be examined separately.

---

## 10. Performance Comparison

| ETF | Total Return | Annualized Return | Annualized Volatility | Sharpe | Sortino | Maximum Drawdown |
|---|---:|---:|---:|---:|---:|---:|
| SPY | 73.9441% | 11.7765% | 17.5449% | 0.7222 | 1.0475 | -24.4964% |
| QQQ | 75.1700% | 11.9345% | 23.7581% | 0.5932 | 0.8517 | -35.1187% |
| IWM | 36.4756% | 6.4540% | 22.5273% | 0.3901 | 0.5654 | -27.5031% |
| DIA | 62.3708% | 10.2394% | 15.0814% | 0.7218 | 1.0547 | -20.7572% |

Key observations:

- QQQ had the highest total and annualized return.
- DIA had the lowest annualized volatility.
- SPY had the highest Sharpe Ratio, narrowly exceeding DIA.
- DIA had the highest Sortino and Calmar Ratios.
- DIA had the least severe maximum drawdown.
- IWM had the lowest annualized return and lowest risk-adjusted performance among the four under the calculated metrics.

These metrics are historical descriptive statistics. They do not account for strategy-specific transaction costs, slippage, financing, or execution constraints.

---

## 11. Market Regime Findings

### Trend Regime Distribution

| Regime | Sessions | Percentage |
|---|---:|---:|
| BULLISH | 865 | 68.9793% |
| INSUFFICIENT_HISTORY | 199 | 15.8692% |
| BEARISH | 95 | 7.5758% |
| NEUTRAL | 95 | 7.5758% |

### Volatility Regime Distribution

| Regime | Sessions | Percentage |
|---|---:|---:|
| LOW_VOLATILITY | 534 | 42.5837% |
| NORMAL_VOLATILITY | 480 | 38.2775% |
| INSUFFICIENT_HISTORY | 147 | 11.7225% |
| HIGH_VOLATILITY | 93 | 7.4163% |

### Combined Regime Distribution

| Combined Regime | Sessions | Percentage |
|---|---:|---:|
| BULLISH_LOW_VOLATILITY | 498 | 39.7129% |
| BULLISH_NORMAL_VOLATILITY | 338 | 26.9537% |
| INSUFFICIENT_HISTORY | 199 | 15.8692% |
| NEUTRAL_NORMAL_VOLATILITY | 55 | 4.3860% |
| BEARISH_NORMAL_VOLATILITY | 48 | 3.8278% |
| BEARISH_HIGH_VOLATILITY | 36 | 2.8708% |
| BULLISH_HIGH_VOLATILITY | 29 | 2.3126% |
| NEUTRAL_HIGH_VOLATILITY | 27 | 2.1531% |
| NEUTRAL_LOW_VOLATILITY | 13 | 1.0367% |
| BEARISH_LOW_VOLATILITY | 11 | 0.8772% |

The largest combined regime category was BULLISH_LOW_VOLATILITY.

Several categories contain relatively small samples. Their conditional performance estimates should be interpreted cautiously.

### ETF Performance by Previous-Session Regime

The conditional performance table was calculated using the previous session's regime and the subsequent session's ETF return.

This temporal alignment is important because the market regime is derived from price information that may not be available until the market session closes.

The results are exploratory and do not establish that any particular regime-based allocation rule would be profitable.

---

## 12. Validation Results

The final consolidated validation combined four independent validation groups:

| Validation Group | Checks |
|---|---:|
| Correlation Validation | 12 |
| Performance Validation | 8 |
| Volume Validation | 24 |
| Market Regime Validation | 9 |
| **Total** | **53** |

Final results:

| Metric | Result |
|---|---:|
| Total Checks | 53 |
| Passed | 53 |
| Failed | 0 |
| Validation Status | PASS |

The validation covered:

- Expected ETF coverage.
- Return observation counts.
- Chronological and unique dates.
- Correlation matrix symmetry and valid ranges.
- Rolling correlation observations.
- Finite performance metrics.
- Positive annualized volatility.
- Non-positive maximum drawdowns.
- Wealth-index reconciliation.
- Volume integrity.
- Rolling volume calculations.
- Market session coverage.
- Moving-average initial missingness.
- Historical-only volatility thresholds.
- No future regime assignment.
- Regime distribution reconciliation.
- ETF performance coverage by regime.

All 20 required objects were present, and all 20 summary CSV files were verified. The JSON audit file also existed.

---

## 13. Output Artifacts

### Notebook

`notebooks/10_exploratory_data_analysis/01_market_eda/market_eda.ipynb`

### Figures

Saved under:

`data/processed/eda/time_series/`

and:

`data/processed/eda/distributions/`

The stage generated visual outputs covering:

- Adjusted price trends.
- Normalized price comparison.
- Daily returns.
- Daily return distributions.
- Cumulative returns.
- Investment value comparison.
- Rolling volatility.
- Drawdowns.
- Trading volume.
- Dollar volume.
- Correlation matrices.
- Rolling correlations.
- Performance comparison.
- Risk-return comparison.
- Drawdown comparison.

### Summary Tables

Saved under:

`data/processed/eda/summaries/`

The 20 summary CSV files include:

1. `market_eda_overview.csv`
2. `market_eda_quality_summary.csv`
3. `market_eda_coverage_summary.csv`
4. `market_eda_price_trend_summary.csv`
5. `market_eda_daily_return_summary.csv`
6. `market_eda_cumulative_return_summary.csv`
7. `market_eda_return_distribution_summary.csv`
8. `market_eda_volatility_summary.csv`
9. `market_eda_drawdown_summary.csv`
10. `market_eda_volume_summary.csv`
11. `market_eda_pairwise_correlation_summary.csv`
12. `market_eda_rolling_correlation_summary.csv`
13. `market_eda_performance_summary.csv`
14. `market_eda_performance_rankings.csv`
15. `market_eda_trend_regime_distribution.csv`
16. `market_eda_volatility_regime_distribution.csv`
17. `market_eda_combined_regime_distribution.csv`
18. `market_eda_regime_performance.csv`
19. `market_eda_consolidated_validation.csv`
20. `market_eda_key_findings.csv`

### Audit

`data/processed/eda/reports/market_eda_summary_audit.json`

The audit records the summary-stage results and methodological notes.

---

## 14. Methodological Limitations and Future Considerations

1. Sharpe and Sortino ratios assume a zero risk-free rate.
2. Estimated dollar volume is calculated using closing price multiplied by reported volume.
3. Correlation does not imply causation or cointegration.
4. Small market-regime samples require caution.
5. Market regime classifications are descriptive and have not yet been optimized for a trading strategy.
6. Market OHLCV observations are daily data. A strategy using closing prices must ensure that its signals are available before execution, normally through lagged signals and next-session execution.
7. The analysis does not include transaction costs, slippage, borrow fees, or portfolio constraints.
8. The analysis does not constitute a strategy backtest or evidence of future profitability.

No source data were modified during this stage.

---

## 15. Final Stage Assessment

**Stage:** `01_market_eda`  
**Result:** `COMPLETED`  
**Validation:** `PASS`  
**Checks Passed:** 53 / 53  
**Checks Failed:** 0  
**Summary Files:** 20 / 20  
**Audit File:** Verified

The market EDA stage successfully established descriptive benchmarks for the four market ETFs, examined their return and risk characteristics, measured their relationships, and constructed historical trend and volatility regime classifications.

The outputs provide a validated market-level analytical foundation for subsequent Sector EDA, Individual Stock EDA, Economic EDA, and Cross-Asset EDA.

**Formal stage approval remains subject to project-owner review.**
