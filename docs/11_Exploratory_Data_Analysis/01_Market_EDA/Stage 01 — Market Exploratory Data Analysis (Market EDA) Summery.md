# Stage 01 — Market Exploratory Data Analysis (Market EDA)

**Status:** `COMPLETED — VALIDATION PASSED`  
**Validation:** 53/53 Passed, 0 Failed  
**Notebook:** `notebooks/10_exploratory_data_analysis/01_market_eda/market_eda.ipynb`

## 1. Scope

Four US market ETFs were analyzed:

- SPY — S&P 500
- QQQ — Nasdaq-100
- IWM — Russell 2000
- DIA — Dow Jones Industrial Average

The dataset contains 1,254 approved trading sessions from 2021-12-01 through 2026-11-30, totaling 5,016 ETF observations.

## 2. Data Quality

All four ETFs passed the data integrity and coverage checks:

- No missing OHLC, adjusted closing price, or volume values.
- No non-finite or non-positive prices.
- No negative or zero volume.
- No OHLC consistency violations.
- No duplicate or invalid dates.
- No missing approved trading sessions.

## 3. Main Analytical Methods and Equations

### Daily Adjusted Returns

\[
R_t=\frac{P_t^{Adj}}{P_{t-1}^{Adj}}-1
\]

### Cumulative Returns

\[
CR_t=\prod_{i=1}^{t}(1+R_i)-1
\]

### Normalized Prices

\[
N_t=\frac{P_t^{Adj}}{P_0^{Adj}}\times100
\]

### Annualized Volatility

\[
\sigma_{annualized}=\sigma_{daily}\sqrt{252}
\]

Rolling windows: 21 and 63 trading sessions.

### Drawdown

\[
DD_t=\frac{W_t}{H_t}-1
\]

Where \(W_t\) is the wealth index and \(H_t\) is its running historical peak.

### Estimated Dollar Volume

\[
DV_t=Close_t\times Volume_t
\]

### Correlation

\[
\rho_{X,Y}=\frac{Cov(X,Y)}{\sigma_X\sigma_Y}
\]

Pearson, Spearman, and rolling 63-session correlations were calculated.

### Sharpe Ratio

\[
Sharpe=\frac{\bar R_{daily}}{\sigma_{daily}}\sqrt{252}
\]

The risk-free rate was assumed to be zero.

### Calmar Ratio

\[
Calmar=\frac{R_{annualized}}{|MDD|}
\]

### Market Trend Regime

Based on SPY 50-session and 200-session moving averages:

- BULLISH: Price > MA200 and MA50 > MA200.
- BEARISH: Price < MA200 and MA50 < MA200.
- NEUTRAL: Neither condition is satisfied.
- INSUFFICIENT_HISTORY: Required history unavailable.

### Volatility Regime

Historical 25th and 75th percentiles of 21-session volatility were calculated using past observations only:

\[
L_t=Q_{0.25}(\sigma_1,\ldots,\sigma_{t-1})
\]

\[
U_t=Q_{0.75}(\sigma_1,\ldots,\sigma_{t-1})
\]

This prevents future observations from influencing historical regime thresholds.

## 4. Key Findings

| Metric | Leading ETF | Result |
|---|---|---:|
| Highest Total Return | QQQ | 75.1700% |
| Highest Annualized Return | QQQ | 11.9345% |
| Lowest Annualized Volatility | DIA | 15.0814% |
| Highest Sharpe Ratio | SPY | 0.7222 |
| Highest Sortino Ratio | DIA | 1.0547 |
| Least Severe Maximum Drawdown | DIA | -20.7572% |
| Strongest Pearson Correlation | SPY–QQQ | 0.9515 |
| Weakest Pearson Correlation | QQQ–DIA | 0.7816 |

All four ETFs recovered from their identified maximum drawdowns within the sample period.

### Combined Market Regimes

The largest combined regime categories were:

- BULLISH_LOW_VOLATILITY: 498 sessions (39.71%).
- BULLISH_NORMAL_VOLATILITY: 338 sessions (26.95%).
- INSUFFICIENT_HISTORY: 199 sessions (15.87%).

ETF performance by regime was evaluated using the previous session's market regime to reduce look-ahead risk.

## 5. Validation

| Validation Group | Passed |
|---|---:|
| Correlation | 12/12 |
| Performance | 8/8 |
| Volume | 24/24 |
| Market Regimes | 9/9 |
| **Total** | **53/53** |

- Failed checks: 0.
- Required objects: 20/20.
- Summary CSV files: 20/20.
- JSON audit: Verified.

## 6. Outputs

**Summary tables:**

`data/processed/eda/summaries/`

**Figures:**

`data/processed/eda/time_series/`  
`data/processed/eda/distributions/`

**Audit:**

`data/processed/eda/reports/market_eda_summary_audit.json`

## 7. Limitations

- Sharpe and Sortino assume a zero risk-free rate.
- Dollar volume is an approximation.
- Correlation does not establish cointegration.
- Small regime samples require caution.
- Results are descriptive, not strategy backtest results.
- Future strategies must respect information availability and next-session execution.
- Transaction costs and slippage were not modeled.

No source data were modified.

## 8. Final Assessment

**Stage 01 — Market EDA: COMPLETED**

All 53 validation checks passed, all 20 summary files were generated and verified, and the audit file was confirmed to exist.

The stage provides a validated descriptive benchmark for the market ETFs and a foundation for the subsequent EDA stages.

**Formal approval remains subject to project-owner review.**
