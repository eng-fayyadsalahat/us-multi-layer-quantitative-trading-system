# Sector Exploratory Data Analysis (Sector EDA)
## Detailed Stage Report

**Project:** US Quantitative Trading Project  
**Stage:** Sector Exploratory Data Analysis  
**Status:** **APPROVED**  
**Validation:** 12/12 checks passed; 0 failures  
**Output inventory:** 45/45 files present  
**Analysis period:** 2021-12-01 to 2026-11-30  
**Trading sessions:** 1,254  
**Sector instruments:** 11 sector ETFs  
**Market benchmark:** SPY

---

## 1. Executive Summary

The Sector EDA stage examined the historical performance, return behaviour, volatility, drawdowns, trading activity, correlations, relative performance against the broad US market, and sector-rotation characteristics of eleven US sector ETFs.

The analysis used adjusted closing prices for return and wealth calculations. The benchmark was SPY. The eleven sector ETFs were:

| ETF | Sector |
|---|---|
| XLB | Materials |
| XLC | Communication Services |
| XLE | Energy |
| XLF | Financials |
| XLI | Industrials |
| XLK | Technology |
| XLP | Consumer Staples |
| XLRE | Real Estate |
| XLU | Utilities |
| XLV | Health Care |
| XLY | Consumer Discretionary |

The analysis produced 15 summary files, 12 time-series files, and 18 plots. The final validation confirmed that all 45 expected outputs existed, all required summary objects loaded, and all 12 validation checks passed.

The most important descriptive findings were:

- XLE had the strongest full-period sector return: **174.6845%**, outperforming SPY by **100.7404 percentage points**.
- XLRE had the weakest full-period sector return: **10.7281%**, underperforming SPY by **63.2160 percentage points**.
- XLK had the highest annualized historical volatility: **27.1221%**.
- XLP had the lowest annualized historical volatility: **14.0499%**.
- XLC recorded the largest maximum drawdown: **-42.0159%**.
- All eleven sectors recovered from their respective maximum drawdown troughs during the analysis period.
- XLE led the 21-session and 63-session relative-momentum rankings; XLK led the 126-session ranking.

These findings are historical and descriptive. They do not, by themselves, establish predictive power, cointegration, causality, or the profitability of a trading strategy.

---

## 2. Scope and Data

### 2.1 Analysis universe

The analysis covered eleven sector ETFs and SPY as the market benchmark. Sector price, return, volume, and corporate-action fields were sourced from the approved integrated market dataset.

### 2.2 Observation period

- First trading session: `2021-12-01`
- Last trading session: `2026-11-30`
- Trading sessions: `1,254`
- Daily return observations per ETF after the initial unavailable return: `1,253`

### 2.3 Price basis

Adjusted closing prices (`Adj_Close`) were used for price trends, daily returns, cumulative returns, volatility, drawdowns, correlations, relative performance, and momentum calculations. This is intended to account for distributions and relevant price adjustments in the historical total-return series.

Raw OHLC, volume, dividends, capital gains, and stock-split fields were retained for integrity checks and trading-activity diagnostics.

### 2.4 Data-quality outcome

The sector input validation covered all eleven ETFs and all 1,254 expected trading sessions.

The checks found:

- 1,254 observations and 1,254 unique dates per ETF.
- No missing, non-finite, or non-positive values in the five price fields checked.
- No missing, non-finite, or negative share-volume values.
- No zero-volume sessions.
- No OHLC consistency violations.
- No negative corporate-action values.
- The expected trading calendar matched the observed ETF dates, with no missing, unexpected, or duplicate sessions.

Dividend and split fields were examined as corporate-action diagnostics. Their presence was not treated as a price-data failure. Capital-gains fields were zero across the sector ETF observations.

---

## 3. Methodology and Mathematical Definitions

Let:

- \(P_{i,t}\) denote the adjusted closing price of sector ETF \(i\) at session \(t\).
- \(R_{i,t}\) denote its daily simple return.
- \(V_{i,t}\) denote its share volume.
- \(C_{i,t}\) denote its unadjusted closing price where used for dollar-volume diagnostics.
- \(N\) denote the number of trading sessions in the analysis period.
- \(L\) denote a rolling lookback window measured in trading sessions.

### 3.1 Normalized adjusted-price index

Each sector's adjusted price series was normalized to 100 at the first observation:

\[
I_{i,t} = 100 \times \frac{P_{i,t}}{P_{i,0}}
\]

This allows price paths to be compared on a common starting scale.

### 3.2 Full-period total return

The full-period return was calculated as:

\[
TR_i = \left(\frac{P_{i,T}}{P_{i,0}} - 1\right)\times 100
\]

where \(0\) and \(T\) are the first and last observations in the analysis period.

### 3.3 Compound annual growth rate (CAGR)

The annualized compound growth rate was calculated using 252 trading sessions per year:

\[
CAGR_i =
\left(\frac{P_{i,T}}{P_{i,0}}\right)^{\frac{252}{N-1}} - 1
\]

The reported CAGR is expressed as a percentage.

### 3.4 Daily simple returns

Daily returns were calculated from adjusted closing prices:

\[
R_{i,t} = \frac{P_{i,t}}{P_{i,t-1}} - 1
\]

The first session has no preceding observation, so its daily return is unavailable.

### 3.5 Cumulative return and wealth index

The wealth index starts at 100 and compounds daily returns:

\[
W_{i,0}=100
\]

\[
W_{i,t}=W_{i,t-1}(1+R_{i,t})
\]

Equivalently:

\[
W_{i,t}=100\prod_{k=1}^{t}(1+R_{i,k})
\]

Cumulative return is:

\[
CR_{i,t}=\frac{W_{i,t}}{100}-1
\]

The first unavailable daily return is treated as the initialization point for the wealth index, not as an observed return. The final cumulative return was reconciled against the adjusted-price full-period return.

### 3.6 Return dispersion and distribution diagnostics

Daily return dispersion was measured using the sample standard deviation:

\[
\sigma_i =
\sqrt{
\frac{1}{n-1}
\sum_{t=1}^{n}(R_{i,t}-\bar{R}_i)^2
}
\]

The analysis also examined:

- Mean and median daily return.
- Minimum and maximum daily return.
- Return quantiles.
- Skewness.
- Fisher excess kurtosis.
- Counts of positive, negative, and zero-return sessions.
- Tail counts beyond selected thresholds, including \(\pm2\%\), \(\pm3\%\), and \(\pm5\%\).

Positive Fisher excess kurtosis indicates a distribution with heavier tails than a normal distribution under that descriptive measure. It is not, by itself, a formal normality test.

### 3.7 Annualized historical volatility

Daily standard deviation was annualized using 252 trading sessions:

\[
\sigma_{i,\text{annual}} = \sigma_i\sqrt{252}
\]

The annualized result was expressed as a percentage.

### 3.8 Rolling volatility

For each sector, rolling volatility was calculated over 21-session and 63-session windows. For a window \(L\):

\[
\sigma_{i,t}^{(L)}
=
\operatorname{StdDev}
(R_{i,t-L+1},\ldots,R_{i,t})\sqrt{252}
\]

A full window was required before a rolling observation was considered valid. Therefore, the 21-session series had 1,233 valid observations and the 63-session series had 1,191 valid observations for each sector.

### 3.9 Drawdown

The running historical wealth peak was:

\[
H_{i,t}=\max_{0\leq s\leq t}W_{i,s}
\]

Drawdown was:

\[
DD_{i,t}=\frac{W_{i,t}}{H_{i,t}}-1
\]

Maximum drawdown was:

\[
MDD_i=\min_t(DD_{i,t})
\]

Peak, trough, recovery, current drawdown, and drawdown-episode duration were also recorded. Recovery was identified when the wealth index returned to or exceeded the prior peak associated with the maximum drawdown episode.

### 3.10 Trading-volume diagnostics

Share volume was examined directly. Dollar volume was calculated as:

\[
DV_{i,t}=C_{i,t}\times V_{i,t}
\]

A 21-session rolling average of dollar volume was used as a descriptive trading-activity measure:

\[
ADV^{\$}_{i,t}
=
\frac{1}{21}
\sum_{k=0}^{20}DV_{i,t-k}
\]

Dollar volume is a traded-notional proxy. It should not be interpreted as net capital inflows or outflows.

### 3.11 Pearson correlation

For sector return series \(i\) and \(j\), full-period Pearson correlation was calculated as:

\[
\rho_{i,j} =
\frac{
\operatorname{Cov}(R_i,R_j)
}{
\sigma_i\sigma_j
}
\]

The eleven sectors produce:

\[
\frac{11(11-1)}{2}=55
\]

unique pairwise correlations.

Correlation measures linear co-movement. It does not establish causality, cointegration, or a stable long-run relationship.

### 3.12 Rolling 63-session correlation

For each of the 55 sector pairs, rolling Pearson correlation was calculated over 63 sessions:

\[
\rho_{i,j,t}^{(63)}
=
\operatorname{Corr}
\left(
R_{i,t-62:t},
R_{j,t-62:t}
\right)
\]

A full 63-observation window was required. Each pair therefore had 1,191 valid rolling observations.

### 3.13 Relative performance versus SPY

Let \(TR_{SPY}\) denote SPY's full-period total return.

Excess total return was calculated in percentage points:

\[
Excess_i = TR_i - TR_{SPY}
\]

The relative-strength index was:

\[
RSI_{i,t}
=
100\times
\frac{W_{i,t}/W_{i,0}}
{W_{SPY,t}/W_{SPY,0}}
\]

The index starts at 100. Values above 100 indicate cumulative outperformance relative to SPY since the start; values below 100 indicate underperformance.

Relative CAGR was calculated from the relative wealth ratio:

\[
RelativeCAGR_i =
\left(
\frac{W_{i,T}/W_{SPY,T}}
{W_{i,0}/W_{SPY,0}}
\right)^{\frac{252}{N-1}}-1
\]

This is the CAGR of the relative wealth ratio; it is not simply the difference between the sector CAGR and SPY CAGR.

### 3.14 Sector relative momentum and ranking

For lookback \(L\), sector relative momentum was evaluated against SPY using the difference between sector and benchmark cumulative returns over the same lookback:

\[
M_{i,t}^{(L)}
=
\left[
\prod_{k=t-L+1}^{t}(1+R_{i,k})-1
\right]
-
\left[
\prod_{k=t-L+1}^{t}(1+R_{SPY,k})-1
\right]
\]

The result was expressed in percentage points. Sector ranks were assigned cross-sectionally for each date, with the highest relative momentum receiving rank 1.

The analysis used 21-, 63-, and 126-session lookbacks. A full lookback was required, producing 1,233, 1,191, and 1,128 valid dates respectively.

### 3.15 Leadership persistence

For each lookback, the leading sector was the sector with the highest valid relative-momentum value on that date.

Leadership diagnostics included:

- Number of leadership changes.
- Mean leadership streak length.
- Longest leadership streak.
- Most frequent leading sector.
- Number and percentage of valid sessions led by that sector.

These diagnostics describe historical persistence. They do not define a tested execution rule.

---

## 4. Results

### 4.1 Adjusted-price performance

Full-period adjusted-price returns and CAGRs:

| ETF | Total Return | CAGR |
|---|---:|---:|
| XLE | 174.6845% | 22.534% |
| XLK | 101.8405% | 15.171% |
| XLI | 81.0906% | 12.685% |
| XLF | 65.0785% | 10.607% |
| XLC | 56.4701% | 9.422% |
| XLU | 53.6559% | 9.023% |
| XLV | 53.5370% | 9.006% |
| XLP | 48.8502% | 8.329% |
| XLB | 36.6541% | 6.482% |
| XLY | 24.9664% | 4.584% |
| XLRE | 10.7281% | 2.071% |

XLE was the strongest sector over the complete sample, while XLRE was the weakest. The spread between their total returns was approximately 163.96 percentage points.

### 4.2 Daily-return behaviour

Each ETF had 1,253 valid daily returns. The first session's return was unavailable, as expected.

Selected results:

| ETF | Mean Daily Return | Daily Volatility | Minimum Daily Return | Maximum Daily Return |
|---|---:|---:|---:|---:|
| XLE | 0.09367% | 1.6086% | -9.200% | 7.745% |
| XLK | 0.07063% | 1.7085% | -8.000% | 13.426% |
| XLI | 0.05378% | 1.1308% | -6.285% | 8.882% |
| XLF | 0.04672% | 1.1586% | -7.318% | 7.536% |
| XLC | 0.04470% | 1.3398% | -6.690% | 8.835% |
| XLU | 0.04029% | 1.0953% | -5.563% | 4.715% |
| XLV | 0.03900% | 0.9775% | -5.485% | 4.347% |
| XLP | 0.03567% | 0.8851% | -6.435% | 3.877% |
| XLB | 0.03230% | 1.2162% | -6.259% | 8.738% |
| XLY | 0.02954% | 1.5342% | -6.538% | 10.888% |
| XLRE | 0.01546% | 1.2112% | -4.820% | 7.667% |

The largest daily-return standard deviation was observed in XLK, while XLP had the smallest. The most extreme positive daily return in the sector set was XLK's 13.426% observation on 2025-04-09. Extreme observations were retained as historical market behaviour and were not automatically treated as invalid data.

### 4.3 Return distributions and tails

All eleven sector return distributions had positive Fisher excess kurtosis greater than 1, indicating heavier tails than a normal distribution under this descriptive statistic.

- Highest excess kurtosis: XLK, approximately 4.792.
- Next highest: XLI, approximately 4.579.
- Lowest: XLV, approximately 1.666; XLU was approximately 1.673.
- XLK recorded 44 daily returns below -3%.
- XLP recorded 3 daily returns below -3%.
- XLE recorded 9 returns below -5%; XLK recorded 6; XLP recorded 1; XLRE recorded none.

These are historical tail-frequency observations, not estimates of future loss probabilities.

### 4.4 Historical and rolling volatility

Annualized historical volatility:

| Rank | ETF | Annualized Volatility |
|---:|---|---:|
| 1 | XLK | 27.1221% |
| 2 | XLE | 25.5357% |
| 3 | XLY | 24.3540% |
| 4 | XLC | 21.2690% |
| 5 | XLB | 19.3069% |
| 6 | XLRE | 19.2276% |
| 7 | XLF | 18.3929% |
| 8 | XLI | 17.9517% |
| 9 | XLU | 17.3878% |
| 10 | XLV | 15.5169% |
| 11 | XLP | 14.0499% |

The rolling analysis also captured substantial short- and medium-term changes in risk. For example:

- XLK's 21-session annualized rolling volatility reached approximately 67.4191% on 2025-04-24; its latest value was approximately 60.4217%.
- XLK's 63-session rolling volatility reached approximately 44.9188% on 2025-04-25; its latest value was approximately 39.0295%.
- XLE's 21-session rolling volatility reached approximately 59.9885% on 2025-05-02; its latest value was approximately 30.695%.
- XLY's 21-session rolling volatility reached approximately 56.2362% on 2025-04-22; its latest value was approximately 33.938%.

Rolling volatility is a backward-looking risk measure and should not be interpreted as a forecast.

### 4.5 Drawdown and recovery

Maximum drawdown results:

| ETF | Maximum Drawdown | Peak Date | Trough Date | Recovery Date |
|---|---:|---|---|---|
| XLC | -42.0159% | 2021-12-27 | 2022-11-03 | 2024-01-25 |
| XLY | -39.4418% | 2022-01-03 | 2022-12-28 | 2024-11-06 |
| XLRE | -34.1140% | 2021-12-31 | 2023-10-25 | 2026-06-09 |
| XLK | -33.5591% | 2021-12-27 | 2022-10-12 | 2023-06-15 |
| XLE | -26.0437% | 2022-06-08 | 2022-07-14 | 2022-11-01 |
| XLF | -25.8053% | 2022-01-12 | 2022-10-12 | 2024-02-22 |
| XLU | -25.2621% | 2022-09-12 | 2023-10-02 | 2024-08-01 |
| XLB | -24.7164% | 2022-04-20 | 2022-09-26 | 2024-02-29 |
| XLI | -21.6440% | 2022-01-04 | 2022-09-30 | 2023-06-15 |
| XLV | -17.1090% | 2024-09-16 | 2025-05-14 | 2025-11-21 |
| XLP | -16.3024% | 2022-04-20 | 2022-10-07 | 2024-03-28 |

All eleven sectors recovered from their maximum drawdown troughs before the end of the sample. Recovery time differed materially, from the relatively rapid recovery in XLE to the longer recovery period in XLRE.

### 4.6 Trading-volume analysis

Share volume and dollar volume were evaluated for all eleven ETFs over 1,254 sessions.

Dollar volume was calculated as closing price multiplied by share volume. The 21-session rolling average was used to examine changes in trading activity.

Validation confirmed:

- All eleven ETFs had 1,254 observations.
- No missing, negative, or zero share-volume observations.
- Dollar-volume calculations reconciled with the source closing-price and volume fields.
- Each ETF had 1,234 valid 21-session rolling dollar-volume observations.
- Rolling dollar-volume values were non-negative and finite.
- Source closing prices and volumes remained unchanged.

Dollar-volume statistics are descriptive liquidity proxies and do not represent actual order-book depth, executable capacity, or net fund flows.

### 4.7 Full-period sector correlation

All 55 unique sector pairs had valid full-period Pearson correlations. All pairwise correlations were positive.

Strongest full-period correlations:

| Pair | Pearson Correlation |
|---|---:|
| XLB–XLI | 0.8128 |
| XLF–XLI | 0.7805 |
| XLC–XLY | 0.7739 |
| XLK–XLY | 0.7456 |
| XLB–XLF | 0.7435 |

Weakest full-period correlations:

| Pair | Pearson Correlation |
|---|---:|
| XLK–XLP | 0.1705 |
| XLE–XLP | 0.2086 |
| XLE–XLK | 0.2280 |
| XLC–XLE | 0.2320 |
| XLE–XLY | 0.2360 |

Average pairwise correlation by sector was highest for XLI (approximately 0.6138), followed by XLB (0.6116), and lowest for XLE (0.2918).

These results show historical differences in linear co-movement. They do not establish cointegration or imply that low-correlation pairs are suitable for statistical arbitrage without further testing.

### 4.8 Rolling sector correlation

Rolling 63-session Pearson correlations were computed for all 55 sector pairs. Each pair had 1,191 valid observations.

Selected rolling-correlation summaries:

| Pair | Mean Rolling Correlation | Minimum | Maximum | Latest |
|---|---:|---:|---:|---:|
| XLB–XLI | 0.7758 | 0.3115 | 0.9485 | 0.6451 |
| XLF–XLI | 0.7456 | 0.2495 | 0.9631 | 0.5894 |
| XLC–XLY | 0.7249 | — | — | — |
| XLK–XLY | 0.6977 | — | — | — |

The rolling series demonstrate that sector relationships vary through time. A high full-period correlation does not mean the relationship remained constant, and a changing correlation is not evidence of a tradable spread by itself.

### 4.9 Relative performance versus SPY

SPY's full-period total return was **73.9441%**.

| ETF | Sector Total Return | SPY Total Return | Excess Return (pp) | Final Relative Strength | Relative CAGR |
|---|---:|---:|---:|---:|---:|
| XLE | 174.6845% | 73.9441% | +100.7404 | 157.9154 | +9.6242% |
| XLK | 101.8405% | 73.9441% | +27.8964 | 116.0376 | +3.0367% |
| XLI | 81.0906% | 73.9441% | +7.1464 | 104.1085 | +0.8130% |
| XLF | 65.0785% | 73.9441% | -8.8656 | 94.9032 | -1.0466% |
| XLC | 56.4701% | 73.9441% | -17.4740 | 89.9543 | -2.1067% |
| XLU | 53.6559% | 73.9441% | -20.2882 | 88.3364 | -2.4634% |
| XLV | 53.5370% | 73.9441% | -20.4071 | 88.2680 | -2.4786% |
| XLP | 48.8502% | 73.9441% | -25.0939 | 85.5736 | -3.0847% |
| XLB | 36.6541% | 73.9441% | -37.2900 | 78.5621 | -4.7367% |
| XLY | 24.9664% | 73.9441% | -48.9777 | 71.8428 | -6.4344% |
| XLRE | 10.7281% | 73.9441% | -63.2160 | 63.6573 | -8.6832% |

Only XLE, XLK, and XLI outperformed SPY over the full period.

### 4.10 Sector rotation diagnostics

Relative momentum was examined over 21-, 63-, and 126-session windows.

| Lookback | Leading Sector by Mean Relative Momentum | Mean Relative Momentum | Most Frequent Leader | Leader Sessions |
|---|---|---:|---|---:|
| 21 sessions | XLE | +0.9537 pp | XLE | 370 |
| 63 sessions | XLE | +2.0969 pp | XLE | 329 |
| 126 sessions | XLK | +4.3035 pp | XLK | 354 |

Leadership persistence:

| Lookback | Valid Observations | Leadership Changes | Mean Streak | Longest Streak |
|---|---:|---:|---:|---:|
| 21 sessions | 1,233 | 267 | 4.6007 | 46 |
| 63 sessions | 1,191 | 146 | 8.1020 | 77 |
| 126 sessions | 1,128 | 148 | 7.5705 | 77 |

XLE was the most frequent leader for the 21- and 63-session windows. XLK was the most frequent leader for the 126-session window.

The rolling windows include the current session's closing return. A signal derived from these values is therefore only known after that session's close. Any later strategy must apply an appropriate lag and execute no earlier than the next eligible session to avoid look-ahead bias.

---

## 5. Output Inventory

All 45 expected outputs were present at final validation.

### 5.1 Summary files — 15

Saved under `data/processed/eda/summaries/`:

1. `sector_adjusted_price_trends.csv`
2. `sector_daily_return_summary.csv`
3. `sector_cumulative_return_summary.csv`
4. `sector_return_distribution_summary.csv`
5. `sector_return_tail_diagnostics.csv`
6. `sector_historical_volatility_summary.csv`
7. `sector_rolling_volatility_summary.csv`
8. `sector_drawdown_summary.csv`
9. `sector_trading_volume_summary.csv`
10. `sector_rolling_dollar_volume_summary.csv`
11. `sector_relative_performance_summary.csv`
12. `sector_rotation_momentum_summary.csv`
13. `sector_rotation_leadership_summary.csv`
14. `sector_average_correlation_summary.csv`
15. `sector_rolling_correlation_summary.csv`

### 5.2 Time-series files — 12

Saved under `data/processed/eda/time_series/`:

1. `sector_daily_returns.csv`
2. `sector_cumulative_returns.csv`
3. `sector_wealth_indices.csv`
4. `sector_rolling_volatility.csv`
5. `sector_drawdown_series.csv`
6. `sector_trading_volume.csv`
7. `sector_rolling_dollar_volume.csv`
8. `sector_relative_strength_indices.csv`
9. `sector_daily_excess_returns.csv`
10. `sector_rotation_rank_history.csv`
11. `sector_rotation_leadership_history.csv`
12. `sector_rolling_correlation.csv`

### 5.3 Plot files — 18

Saved under `data/processed/eda/` in the configured plot/distribution/time-series output directories. The plots cover adjusted-price trends, returns, cumulative performance, distributions, volatility, drawdowns, trading volume, correlation, relative performance, and sector rotation.

### 5.4 Audit and final validation

The final CELL 13 validation reported:

| Validation | Result |
|---|---:|
| All 11 sector ETFs present | PASS |
| Performance summary contains 11 sectors | PASS |
| Volatility summary contains 11 sectors | PASS |
| Drawdown summary contains 11 sectors | PASS |
| Rotation momentum contains 33 rows | PASS |
| Leadership summary contains 3 windows | PASS |
| No missing key findings | PASS |
| Summary files exist | 15/15 |
| Time-series files exist | 12/12 |
| Plot files exist | 18/18 |
| No empty output files | PASS |
| All required summary objects loaded | PASS |

**Final result: 12 checks passed, 0 failed.**

---

## 6. Limitations and Interpretation Controls

1. **Descriptive, not predictive:** This stage characterizes historical data. It does not establish future expected returns or a profitable trading rule.
2. **No look-ahead in future implementation:** Rolling momentum and correlation values that include session \(t\) are known only after the close of \(t\). Downstream execution must be lagged appropriately.
3. **Correlation is not cointegration:** Pearson correlation measures linear co-movement and does not establish a stationary spread or mean-reverting relationship.
4. **Risk-free rate assumption:** Any Sharpe/Sortino values from the separate market analysis used a zero risk-free-rate assumption. Those ratios should not be interpreted as excess-return estimates over a contemporaneous risk-free series.
5. **Annualization convention:** Volatility and CAGR calculations use 252 trading sessions per year.
6. **Dollar-volume interpretation:** Close multiplied by share volume is a notional-volume proxy, not a measure of net fund flows or guaranteed executable liquidity.
7. **Historical sample dependence:** Rankings and leadership persistence depend on the chosen sample period and lookback windows.
8. **Corporate actions and adjusted prices:** Adjusted prices are used for return calculations; raw OHLC and action fields remain relevant for separate execution and data-quality work.
9. **No strategy costs or constraints:** This EDA does not model commissions, spread, slippage, market impact, taxes, borrow availability, or position constraints.
10. **No eligibility decision:** Sector EDA findings alone do not determine which individual stocks or pairs should be included or excluded from later strategy research.

---

## 7. Stage Completion and Approval

The Sector EDA stage is complete and formally approved.

- All eleven sector ETFs were analyzed.
- All expected summary, time-series, and plot outputs were generated.
- All 45 expected files were present.
- All 12 final validation checks passed.
- No validation failures or missing output files remained.

**Stage status: `APPROVED`**

The next planned stage is **Individual Stock EDA**. It should retain the same principles: preserve source data, keep documented exceptions visible, use robust statistics where extreme observations distort visual summaries, and avoid making permanent eligibility or exclusion decisions solely from exploratory diagnostics.
