# Strategy 2 — Sector-Aware Pairs Trading
## Final Development Summary

### 1. Strategy Overview

Strategy 2 is a machine-learning-assisted pairs trading strategy designed to identify relative-value opportunities between two stocks.

The strategy integrates stock-level price prediction, pair-level return prediction, spread-based trading signals, portfolio construction, and risk management.

Its architecture consists of three main components:

1. Model 1 — Stock-Level Prediction using Ridge Regression.
2. Model 2 — Pair-Level Prediction using Random Forest Regressor.
3. Portfolio Management and Risk-Controlled Simulation.

### 2. Predictive Models

**Model 1 — Ridge Regression**

- Target: Future Adjusted Close over 60 sessions.
- Regularization parameter: Alpha = 3.5.
- Validation RMSE: 47.5468.
- Validation MAE: 28.4464.
- Validation R²: 0.9520.
- Mean Daily Rank IC: 0.9811.

**Model 2 — Random Forest Regressor**

- Target: Beta-weighted pair return over 63 sessions.
- Number of trees: 300.
- Maximum depth: 12.
- Minimum samples per leaf: 25.
- Validation RMSE: 0.146668.
- Validation MAE: 0.097430.
- Validation R²: 0.002803.
- Validation Pearson Correlation: 0.196409.

### 3. Trading and Portfolio Management

Trading signals are generated using the 60-day spread Z-score:

- Z-Score ≤ -2: LONG_SPREAD.
- Z-Score ≥ +2: SHORT_SPREAD.

The portfolio uses:

- Maximum 10 open positions.
- Maximum 10% allocation per pair.
- Maximum 100% portfolio allocation.
- Equal-weight allocation.
- No overlapping stocks across open pairs.
- One entry per pair.

Risk management rules:

- Stop Loss: -10%.
- Take Profit: +20%.
- Maximum Holding Period: 63 sessions.

### 4. Validation Simulation

The simulation covered December 11, 2024 to July 22, 2025, with 151 trading sessions.

Initial capital was $100,000.

The risk-controlled simulation entered 18 positions:

- 8 closed positions.
- 10 open positions at the validation end.

The final daily equity curve was $113,023.08.

### 5. Performance Comparison

| Metric | Strategy 2 | Benchmark |
|---|---:|---:|
| Final Equity | $113,023.08 | $110,439.16 |
| Total Return | 13.02% | 10.44% |
| CAGR | 22.83% | 18.15% |
| Annualized Volatility | 16.35% | 25.42% |
| Sharpe Ratio | 1.3385 | 0.7825 |
| Maximum Drawdown | -5.40% | -21.81% |

The benchmark was an equal-weight buy-and-hold portfolio of 226 stocks from the approved 233-stock universe.

### 6. Final Assessment

During the validation period, Strategy 2 achieved a higher total return and Sharpe ratio, with lower annualized volatility and maximum drawdown than the benchmark.

The implementation successfully completed the predictive modeling, pair integration, signal generation, portfolio construction, risk management, simulation, valuation, and performance comparison stages.

### 7. Important Limitations

- The evaluation period is shorter than one year.
- Pair returns use a normalized beta-weighted relative-return proxy, not independently verified cash PnL from actual leg notionals.
- Transaction costs and short-borrow costs are set to zero.
- Stop-loss and take-profit rules use daily closing valuations.
- Model 2 validation R² is close to zero.
- Ten positions remained open at the end of validation.

### Final Status

**Strategy 2 validation, simulation, and performance reporting completed.**

The results are promising for the selected validation period, but additional testing and more realistic execution and cash-flow modeling are required before claiming deployable profitability.
