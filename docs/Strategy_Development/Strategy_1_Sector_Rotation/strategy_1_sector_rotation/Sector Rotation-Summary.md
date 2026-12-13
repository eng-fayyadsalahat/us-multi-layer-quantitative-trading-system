# Strategy 1 --- Executive Summary

**Strategy:** Sector Rotation\
**Evaluation:** Validation only\
**Benchmark:** SPY Buy & Hold\
**Initial Capital:** \$10,000\
**Horizons:** 21D and 63D

## Scope

This summary covers the work from model-training dataset preparation
through model experiments, stock selection, portfolio construction,
backtesting, portfolio-engine validation, and SPY benchmark comparison.
Earlier documentation already covers strategy design, source data,
universe construction, and feature engineering.

## Model Development

The approved training inputs consisted of a 279,513 × 495 feature
dataset and a 279,513 × 6 target dataset. The targets measured stock
attractiveness over 21 and 63 trading days.

A chronological train/validation split was used:

  Horizon     Train Rows   Validation Rows   Features
  --------- ------------ ----------------- ----------
  21D            187,824            38,266        209
  63D            178,290            28,619        209

Preprocessing included numeric imputation and categorical encoding.
Transformers were fitted on training data and applied to validation
data. The Test set was not used.

Ridge, Decision Tree, Random Forest, HistGradientBoosting, CatBoost, and
XGBoost were evaluated. Several models showed overfitting or weak
validation generalization. XGBoost was retained as the strongest
recorded candidate for the ranking-based stock-selection workflow.

A later recorded 21D XGBoost validation result achieved:

-   RMSE: 0.288433
-   MAE: 0.2496966
-   R²: 0.001656
-   Mean Rank IC: 0.082164
-   Median Rank IC: 0.063460

The modest R² means the model should not be described as a highly
accurate return predictor. Its cross-sectional ranking signal and
downstream portfolio results are also relevant to its evaluation.

## Portfolio Construction

The strategy selected the top eight stocks globally by predicted
attractiveness. Portfolio decisions were made at the session close and
executed in the next session.

Core settings:

-   Initial capital: \$10,000
-   Rebalancing: every 21 sessions
-   Maximum stock weight: 20%
-   Fractional shares: enabled
-   Transaction cost: 0.10%
-   Slippage: 0.05%
-   Inverse-volatility lookback: 63 sessions
-   Valuation: Adjusted Close

Three allocation methods were tested: Equal Weight, Rank-Based
Weighting, and Inverse Volatility Weighting.

## Backtest and Benchmark Results

### 21D

  Metric                       SPY   Equal Weight    Rank-Based   Inverse Volatility
  ------------------ ------------- -------------- ------------- --------------------
  Final Value          \$11,744.61    \$28,947.02   \$22,053.30      **\$29,031.44**
  Total Return              17.45%        189.47%       120.53%          **190.31%**
  CAGR                      27.84%        402.05%       232.21%          **404.28%**
  Volatility                10.68%         45.37%        44.84%               35.86%
  Sharpe                     2.354          3.787         2.900            **4.705**
  Maximum Drawdown          -5.07%        -18.19%       -19.68%          **-11.06%**

**Best 21D method:** Inverse Volatility.

### 63D

  Metric                       SPY   Equal Weight        Rank-Based   Inverse Volatility
  ------------------ ------------- -------------- ----------------- --------------------
  Final Value          \$11,467.72    \$22,918.60   **\$23,008.44**          \$21,066.31
  Total Return              14.68%        129.19%       **130.08%**              110.66%
  CAGR                      32.39%        439.50%       **443.81%**              354.59%
  Volatility                11.11%         47.19%            47.61%           **28.37%**
  Sharpe                     2.582          3.809             3.797            **5.493**
  Maximum Drawdown          -5.07%        -14.67%           -14.67%           **-8.73%**

**Best 63D method by return:** Rank-Based Weighting.\
**Best 63D method by risk-adjusted performance:** Inverse Volatility.

## SPY Benchmark Conclusion

  ------------------------------------------------------------------------
  Horizon            SPY CAGR         Average   Best Strategy Best Method
                                Strategy CAGR            CAGR 
  ----------- --------------- --------------- --------------- ------------
  21D                  27.84%         346.18%         404.28% Inverse
                                                              Volatility

  63D                  32.39%         412.63%         443.81% Rank-Based
  ------------------------------------------------------------------------

All three allocation methods exceeded SPY's recorded CAGR on both
validation horizons.

## Implementation Validation

The reusable `strategies_scripts/portfolio_engine.py` module was
compared with the original Notebook implementation. Schedule parity and
all recorded metric parity checks passed across three allocation methods
and both horizons.

## Final Assessment

Strategy 1 delivered substantially higher validation-period returns than
SPY, but with higher volatility and larger drawdowns. Inverse Volatility
is the preferred 21D allocation method. For 63D, Rank-Based Weighting
maximized return, while Inverse Volatility provided the strongest
risk-adjusted profile.

**Important limitations:** The Test set remains untouched. CAGR was
annualized from validation windows shorter than one year and should not
be treated as a forecast or as a full-year realized return. SPY Buy &
Hold was evaluated without trading costs, whereas strategy portfolios
included transaction costs and slippage. A separate Test evaluation is
still required before drawing final out-of-sample conclusions.
