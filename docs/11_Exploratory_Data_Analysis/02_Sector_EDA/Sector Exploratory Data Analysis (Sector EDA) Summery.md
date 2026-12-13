# Sector Exploratory Data Analysis (Sector EDA)
## Concise Stage Report

**Status:** **APPROVED**  
**Period:** 2021-12-01 to 2026-11-30  
**Trading sessions:** 1,254  
**Universe:** 11 sector ETFs; SPY benchmark  
**Final validation:** 12/12 PASS, 0 failures  
**Output inventory:** 45/45 files present

---

## 1. Objective

The Sector EDA stage examined sector ETF performance, return distributions, volatility, drawdowns, trading activity, correlations, relative performance versus SPY, and sector-rotation characteristics.

The eleven ETFs were XLB, XLC, XLE, XLF, XLI, XLK, XLP, XLRE, XLU, XLV, and XLY.

Adjusted closing prices were used for return and wealth calculations. The sample covered 1,254 trading sessions, producing 1,253 daily returns per ETF.

## 2. Main Formulas

Daily return:

\[
R_{i,t}=\frac{P_{i,t}}{P_{i,t-1}}-1
\]

Cumulative wealth index:

\[
W_{i,t}=100\prod_{k=1}^{t}(1+R_{i,k})
\]

Full-period total return:

\[
TR_i=\left(\frac{P_{i,T}}{P_{i,0}}-1\right)\times100
\]

CAGR, using 252 trading sessions per year:

\[
CAGR_i=\left(\frac{P_{i,T}}{P_{i,0}}\right)^{\frac{252}{N-1}}-1
\]

Annualized volatility:

\[
\sigma_{\text{annual}}=\sigma_{\text{daily}}\sqrt{252}
\]

Drawdown:

\[
DD_{i,t}=\frac{W_{i,t}}{\max_{s\leq t}W_{i,s}}-1
\]

Dollar volume:

\[
DV_{i,t}=Close_{i,t}\times Volume_{i,t}
\]

Pearson correlation:

\[
\rho_{i,j}=\frac{\operatorname{Cov}(R_i,R_j)}{\sigma_i\sigma_j}
\]

Rolling correlation used a 63-session window for all 55 unique sector pairs.

Excess return versus SPY:

\[
Excess_i=TR_i-TR_{SPY}
\]

Relative strength:

\[
RSI_{i,t}=100\times
\frac{W_{i,t}/W_{i,0}}{W_{SPY,t}/W_{SPY,0}}
\]

Relative momentum over lookback \(L\):

\[
M_{i,t}^{(L)}
=
\left[\prod_{k=t-L+1}^{t}(1+R_{i,k})-1\right]
-
\left[\prod_{k=t-L+1}^{t}(1+R_{SPY,k})-1\right]
\]

Momentum was evaluated over 21, 63, and 126 sessions.

## 3. Key Findings

### Performance versus SPY

SPY total return was **73.9441%**.

| ETF | Sector Total Return | Excess Return vs SPY |
|---|---:|---:|
| XLE | 174.6845% | +100.7404 pp |
| XLK | 101.8405% | +27.8964 pp |
| XLI | 81.0906% | +7.1464 pp |
| XLF | 65.0785% | -8.8656 pp |
| XLC | 56.4701% | -17.4740 pp |
| XLU | 53.6559% | -20.2882 pp |
| XLV | 53.5370% | -20.4071 pp |
| XLP | 48.8502% | -25.0939 pp |
| XLB | 36.6541% | -37.2900 pp |
| XLY | 24.9664% | -48.9777 pp |
| XLRE | 10.7281% | -63.2160 pp |

Only XLE, XLK, and XLI outperformed SPY.

### Risk

- Highest annualized volatility: **XLK, 27.1221%**.
- Lowest annualized volatility: **XLP, 14.0499%**.
- Largest maximum drawdown: **XLC, -42.0159%**.
- All eleven sectors recovered from their maximum drawdown troughs during the sample.

### Correlation

All 55 full-period sector-pair correlations were positive.

Strongest pairs:

- XLB–XLI: 0.8128
- XLF–XLI: 0.7805
- XLC–XLY: 0.7739

Weakest pairs:

- XLK–XLP: 0.1705
- XLE–XLP: 0.2086
- XLE–XLK: 0.2280

Rolling 63-session correlation produced 1,191 valid observations per pair. Correlation is descriptive and does not establish cointegration or causality.

### Sector Rotation

| Lookback | Best Mean Relative Momentum | Most Frequent Leader |
|---|---|---|
| 21 sessions | XLE: +0.9537 pp | XLE: 370 sessions |
| 63 sessions | XLE: +2.0969 pp | XLE: 329 sessions |
| 126 sessions | XLK: +4.3035 pp | XLK: 354 sessions |

Leadership changes were 267, 146, and 148 for the 21-, 63-, and 126-session windows respectively. The longest observed leadership streak was 77 sessions in both the 63- and 126-session analyses.

## 4. Data Quality and Outputs

All eleven sector ETFs had 1,254 observations and matched the expected trading calendar. The checks found no missing or non-finite price/volume values, no non-positive price values, no negative or zero share-volume observations, and no OHLC consistency violations.

Generated outputs:

| Category | Expected | Existing |
|---|---:|---:|
| Summary CSVs | 15 | 15 |
| Time-series files | 12 | 12 |
| Plots | 18 | 18 |
| **Total** | **45** | **45** |

## 5. Limitations

- Results are descriptive, not proof of predictive power or strategy profitability.
- Correlation does not imply cointegration or causality.
- Rolling momentum includes the current session; any later signal must be acted on no earlier than the next eligible session to avoid look-ahead bias.
- Dollar volume is a notional trading-activity proxy, not net capital flow or guaranteed executable liquidity.
- Transaction costs, slippage, market impact, borrow costs, and position constraints were not modeled in this EDA.

## 6. Final Validation and Approval

All 12 final validation checks passed, with zero failures. All 45 expected output files were present and no output files were missing.

**Final stage status: `APPROVED`**

**Next stage:** Individual Stock EDA.
