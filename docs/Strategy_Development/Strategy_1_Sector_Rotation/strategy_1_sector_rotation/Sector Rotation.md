# Strategy 1 --- Model Development, Training, and Portfolio Evaluation

**Project:** Stock ML --- Strategy 1: Sector Rotation\
**Report scope:** From model-training dataset preparation through
validation, portfolio backtesting, and SPY benchmark comparison\
**Evaluation status:** Validation completed; Test set not used\
**Initial portfolio capital:** USD 10,000\
**Primary horizons:** 21 trading days and 63 trading days

> **Scope note:** Earlier project documentation already covers the
> strategy concept, source-data construction, stock-universe formation,
> sector/industry classification, and feature engineering. This report
> intentionally starts at model development and does not repeat those
> earlier stages.

------------------------------------------------------------------------

## 1. Model-Training Dataset

The training workflow combined the approved Strategy 1 feature dataset
with the target dataset.

### 1.1 Input artifacts

  ------------------------------------------------------------------------
  Artifact                                     Shape Description
  --------------------- ---------------------------- ---------------------
  Strategy 1 feature                   279,513 × 495 Features for the
  dataset                                            approved 233-stock
                                                     universe

  Strategy 1 target                      279,513 × 6 Date, symbol, sector,
  dataset                                            industry, and two
                                                     attractiveness
                                                     targets

  Combined training                    279,513 × 497 Joined feature and
  frame                                              target data before
                                                     model-specific
                                                     preparation
  ------------------------------------------------------------------------

The target artifact was stored at:

`data/final_datasets/dataset_to_train/strategy_1_sector_rotation/`

The approved target dataset contained:

-   `Date`
-   `Original_Symbol`
-   `Sector`
-   `Industry`
-   `Target_Stock_Attractiveness_21D`
-   `Target_Stock_Attractiveness_63D`

The target dataset had 279,513 rows, six columns, and no duplicate
Date--Symbol keys. Its recorded SHA-256 began with `42bd8dc` and ended
with `dd83`.

The feature dataset contained 279,513 rows and 495 columns. The recorded
file size was 137,183,476 bytes.

### 1.2 Target horizons

Two prediction horizons were prepared:

-   **21D:** Primary target and shorter investment horizon.
-   **63D:** Secondary target and longer investment horizon.

The targets were based on adjusted-price investment attractiveness.
Strategy decisions were aligned to the session close, with execution
planned for the next trading session. SPY was excluded from the training
features, target construction, and stock-selection process.

------------------------------------------------------------------------

## 2. Temporal Train/Validation Design

The project used a chronological split rather than a random split. The
Test set was deliberately not used during this stage.

  Horizon   Split             Rows   Features Date coverage                Trading dates
  --------- ------------ --------- ---------- -------------------------- ---------------
  21D       Train          187,824        209 2021-12-01 to 2025-04-30               856
  21D       Validation      38,266        209 2025-06-02 to 2026-01-29               167
  63D       Train          178,290        209 2021-12-01 to 2025-02-28               814
  63D       Validation      28,619        209 2025-06-02 to 2026-01-29               125

The 21D and 63D splits differ because the target horizons require
different label-availability boundaries. The split was designed to
preserve temporal ordering and reduce the risk of future information
entering training.

The later portfolio validation calendars were:

  ------------------------------------------------------------------------
  Horizon          First portfolio  Last portfolio                Sessions
                   session          session          
  ---------------- ---------------- ---------------- ---------------------
  21D              2025-06-03       2026-01-29                         166

  63D              2025-06-03       2025-11-26                         124
  ------------------------------------------------------------------------

The distinction between the model-validation date coverage and the
actual portfolio-backtest session count reflects the execution and
portfolio-calendar alignment.

------------------------------------------------------------------------

## 3. Preprocessing and Leakage Controls

The prepared model matrix contained 209 features for each horizon.

The preprocessing design included:

-   Numeric missing-value imputation using training data.
-   Categorical encoding for sector and industry.
-   One-hot encoding configured with `sparse_output=False` and
    `float32`.
-   Fitting preprocessing transformations on the training partition
    only, then applying the fitted transformations to validation.
-   Keeping date and symbol alignment separately so predictions and Rank
    IC calculations could be associated with the correct observations.

The categorical fields included 11 sectors and 73 industries. The
recorded training/validation check found that all categories appearing
in validation were represented in training.

All 207 candidate feature columns had some missing values in the broader
feature dataset. Notable missingness included:

-   `BAMLH0A0HYM2`: 109,436 missing observations.
-   252-day momentum cross-sectional rank/z-score fields: 56,849.
-   126-day momentum fields: 28,529.
-   TGA-related fields: approximately 20,000--25,000 early-period
    missing observations.

Two sector-leadership Boolean features were jointly missing for 4,274
early training rows, with no corresponding missing observations in
validation.

The preprocessing pipeline was intended to learn imputation and encoding
parameters from training data only. This is an important control against
preprocessing leakage.

------------------------------------------------------------------------

## 4. Model Experiments

The project evaluated multiple model families rather than assuming one
algorithm would be best.

  -----------------------------------------------------------------------
  Model                               Experiment outcome / observation
  ----------------------------------- -----------------------------------
  Baseline predictor                  RMSE approximately 0.288672 on both
                                      horizons

  Ridge Regression                    Validation R² below zero in the
                                      recorded run

  Decision Tree                       Very high training fit but
                                      substantially worse validation
                                      performance, indicating overfitting

  Random Forest                       Strong training fit but weak
                                      validation generalization

  HistGradientBoosting                Validation performance below the
                                      baseline in the recorded experiment

  CatBoost                            Strong training Rank IC but
                                      negative validation Rank IC,
                                      indicating poor generalization

  XGBoost                             Best recorded validation behavior
                                      among the tested candidates;
                                      retained for portfolio prediction
                                      workflow
  -----------------------------------------------------------------------

### 4.1 Selected experiment results

Recorded validation results include:

  ----------------------------------------------------------------------------------
  Model / Run            Horizon       Validation RMSE    Validation R² Notes
  ---------------------- ------------ ---------------- ---------------- ------------
  Baseline               21D                  0.288672              --- Reference
                                                                        prediction

  Baseline               63D                  0.288672              --- Reference
                                                                        prediction

  Ridge, α=1             21D                       ---          -0.0596 Below
                                                                        baseline

  Ridge, α=1             63D                       ---          -0.1549 Below
                                                                        baseline

  Constrained Random     21D                    0.2931           -0.031 Weak
  Forest                                                                validation
                                                                        result

  Constrained Random     63D                    0.3117           -0.166 Weak
  Forest                                                                validation
                                                                        result

  HistGradientBoosting   21D                    0.2984           -0.068 Below
                                                                        baseline

  HistGradientBoosting   63D                    0.3078           -0.137 Below
                                                                        baseline

  Default CatBoost       21D                    0.3132              --- Validation
                                                                        Rank IC
                                                                        -0.058

  Default CatBoost       63D                    0.3421              --- Validation
                                                                        Rank IC
                                                                        -0.184

  Default                21D                    0.3025              --- Validation
  HistGradientBoosting                                                  Rank IC
                                                                        -0.098

  Default                63D                    0.3132              --- Validation
  HistGradientBoosting                                                  Rank IC
                                                                        -0.185

  Default XGBoost,       21D                  0.288053           0.0043 Best
  recorded run                                                          iteration 1

  Default XGBoost,       63D                  0.291873          -0.0223 Best
  recorded run                                                          iteration 2
  ----------------------------------------------------------------------------------

A later recorded 21D XGBoost validation result was:

-   RMSE: 0.288433
-   MAE: 0.2496966
-   R²: 0.001656
-   Mean daily Rank IC: 0.082164
-   Median daily Rank IC: 0.063460

The 21D Rank IC result indicates that, although pointwise regression fit
was modest, the model showed some ability to rank stocks
cross-sectionally on validation dates. This distinction matters because
the strategy uses predictions primarily to rank and select stocks, not
as calibrated return probabilities.

### 4.2 Interpretation

The experiments showed a recurring gap between training and validation
performance for several tree-based models. Decision Tree, Random Forest,
and CatBoost could fit training data strongly but did not generalize
consistently.

XGBoost was retained because its validation behavior was comparatively
stronger and its ranking signal was more useful for the downstream
stock-selection process.

The model results should not be overstated: validation R² was close to
zero in the recorded XGBoost runs. The strategy's practical value
therefore needs to be assessed through ranking behavior and the
downstream portfolio simulation, not regression R² alone.

------------------------------------------------------------------------

## 5. Prediction-Based Stock Selection

The selected prediction workflow generated attractiveness scores for the
eligible stocks at each decision date.

The portfolio selection rule used the **top eight stocks globally**
based on predicted attractiveness.

Important implementation principles:

-   Stock selection used model predictions, not SPY.
-   Sector labels were retained for portfolio analysis and exposure
    reporting.
-   Sector composition was descriptive; the strategy did not replace
    stock ranking with a separate sector-ETF allocation rule.
-   Decisions were formed using information available at the decision
    close.
-   Execution was scheduled for the next trading session.

------------------------------------------------------------------------

## 6. Portfolio Construction and Execution

### 6.1 Core configuration

  Parameter                             Setting
  ----------------------- ---------------------
  Initial investment                   \$10,000
  Selected stocks                             8
  Rebalancing frequency     21 trading sessions
  Maximum stock weight                      20%
  Fractional shares                     Enabled
  Transaction cost                        0.10%
  Slippage                                0.05%
  Volatility lookback               63 sessions
  Execution delay                     1 session
  Portfolio valuation            Adjusted Close

Execution prices were aligned to the next session. The adjusted opening
price was constructed using the price-adjustment relationship:

`Adjusted_Open = Open × Adj Close / Close`

Portfolio valuation used `Adj Close`.

The volatility lookback for inverse-volatility allocation used
historical observations strictly before the execution date, preserving
the point-in-time constraint.

### 6.2 Allocation methods

Three allocation methods were compared.

**Equal Weight**

Allocates capital equally across selected positions, subject to the
portfolio constraints.

**Rank-Based Weighting**

Uses the relative stock ranking to determine portfolio weights.
Predicted attractiveness values are not treated as probabilities or
confidence estimates.

**Inverse Volatility Weighting**

Allocates relatively more capital to lower-volatility stocks. Historical
volatility is estimated from the preceding 63 sessions, with a maximum
20% weight per stock.

------------------------------------------------------------------------

## 7. Backtesting Results

The portfolio backtests were conducted on the validation periods. The
results below are the recorded comparison outputs.

### 7.1 21D horizon

  Metric                    Equal Weight    Rank-Based   Inverse Volatility
  ----------------------- -------------- ------------- --------------------
  Final portfolio value      \$28,947.02   \$22,053.30      **\$29,031.44**
  Total return                   189.47%       120.53%          **190.31%**
  CAGR                           402.05%       232.21%          **404.28%**
  Annualized volatility           45.37%        44.84%           **35.86%**
  Sharpe ratio                     3.787         2.900            **4.705**
  Maximum drawdown               -18.19%       -19.68%          **-11.06%**
  Transaction costs             \$279.13      \$199.49             \$282.63

**21D result:** Inverse Volatility was the strongest overall allocation
method. It had the highest final value and return, as well as the
strongest Sharpe ratio and lowest drawdown among the three methods.

### 7.2 63D horizon

  Metric                    Equal Weight        Rank-Based   Inverse Volatility
  ----------------------- -------------- ----------------- --------------------
  Final portfolio value      \$22,918.60   **\$23,008.44**          \$21,066.31
  Total return                   129.19%       **130.08%**              110.66%
  CAGR                           439.50%       **443.81%**              354.59%
  Annualized volatility           47.19%            47.61%           **28.37%**
  Sharpe ratio                     3.809             3.797            **5.493**
  Maximum drawdown               -14.67%           -14.67%           **-8.73%**
  Transaction costs             \$154.15          \$158.78             \$126.31

**63D result:** Rank-Based Weighting achieved the highest final value,
total return, and CAGR. Inverse Volatility had the strongest
risk-adjusted profile, with the highest Sharpe ratio, lowest volatility,
and lowest drawdown.

The preferred allocation method therefore depends on the objective:

-   Prioritize return: Rank-Based for 63D.
-   Prioritize risk-adjusted performance: Inverse Volatility for both
    horizons.
-   Prioritize 21D overall performance: Inverse Volatility.

------------------------------------------------------------------------

## 8. Portfolio Engine Validation

The reusable portfolio implementation was created at:

`strategies_scripts/portfolio_engine.py`

The module includes functions for:

-   Inverse-volatility weight construction.
-   Rank-based weight application.
-   Vectorized portfolio simulation.
-   Stop-loss simulation.
-   Allocation-schedule construction.
-   Running allocation backtests.

The module was tested against the original Notebook implementation.

Recorded parity checks:

  Allocation Method    Horizon     Metrics Compared Result
  -------------------- --------- ------------------ --------
  Equal Weight         21D                       16 PASS
  Equal Weight         63D                       19 PASS
  Rank-Based           21D                       16 PASS
  Rank-Based           63D                       19 PASS
  Inverse Volatility   21D                       16 PASS
  Inverse Volatility   63D                       19 PASS

The schedule parity checks also passed for all three allocation methods
and both horizons.

No differences were detected in the tested outputs. This supports that
the reusable module reproduces the approved Notebook results for the
tested cases.

------------------------------------------------------------------------

## 9. SPY Benchmark Comparison

### 9.1 Benchmark definition

SPY was downloaded as a practical investable proxy for the S&P 500.

The benchmark was used only after model training and portfolio
construction, as an external performance comparator.

The benchmark used adjusted closing prices and the same validation
calendar as the corresponding portfolio horizon.

The benchmark was a Buy & Hold investment starting with \$10,000 on the
first validation session. No rebalancing, transaction costs, or slippage
were applied to SPY.

### 9.2 21D comparison

  ---------------------------------------------------------------------------
  Metric       SPY Buy & Hold   Equal Weight     Rank-Based           Inverse
                                                                   Volatility
  ------------ -------------- -------------- -------------- -----------------
  Final value     \$11,744.61    \$28,947.02    \$22,053.30   **\$29,031.44**

  Total return         17.45%        189.47%        120.53%       **190.31%**

  CAGR                 27.84%        402.05%        232.21%       **404.28%**

  Annualized           10.68%         45.37%         44.84%            35.86%
  volatility                                                

  Sharpe ratio          2.354          3.787          2.900         **4.705**

  Maximum              -5.07%        -18.19%        -19.68%           -11.06%
  drawdown                                                  
  ---------------------------------------------------------------------------

### 9.3 63D comparison

  ---------------------------------------------------------------------------
  Metric       SPY Buy & Hold   Equal Weight        Rank-Based        Inverse
                                                                   Volatility
  ------------ -------------- -------------- ----------------- --------------
  Final value     \$11,467.72    \$22,918.60   **\$23,008.44**    \$21,066.31

  Total return         14.68%        129.19%       **130.08%**        110.66%

  CAGR                 32.39%        439.50%       **443.81%**        354.59%

  Annualized           11.11%         47.19%            47.61%         28.37%
  volatility                                                   

  Sharpe ratio          2.582          3.809             3.797      **5.493**

  Maximum              -5.07%        -14.67%           -14.67%     **-8.73%**
  drawdown                                                     
  ---------------------------------------------------------------------------

### 9.4 CAGR comparison

  ------------------------------------------------------------------------------
  Horizon       SPY CAGR      Average Best Method          Best          Average
                             Strategy                  Strategy   Outperformance
                                 CAGR                      CAGR 
  --------- ------------ ------------ ------------ ------------ ----------------
  21D             27.84%      346.18% Inverse           404.28%          +318.34
                                      Volatility                      percentage
                                                                          points

  63D             32.39%      412.63% Rank-Based        443.81%          +380.24
                                                                      percentage
                                                                          points
  ------------------------------------------------------------------------------

All three allocation methods exceeded SPY's recorded CAGR in both
validation horizons.

However, these CAGR values are annualized from relatively short
validation windows. They are mathematical annualizations, not returns
observed over a complete calendar year. They should not be interpreted
as forecasts or as evidence that the same growth rate will persist.

The strategy portfolios also had materially higher volatility and larger
drawdowns than SPY. The higher returns therefore came with higher risk
exposure.

------------------------------------------------------------------------

## 10. Final Assessment

### 10.1 What was achieved

-   Prepared horizon-specific training and validation datasets.
-   Evaluated multiple regression and tree-boosting model families.
-   Identified XGBoost as the strongest recorded candidate for the
    ranking-based stock-selection workflow.
-   Generated stock rankings and selected the top eight stocks.
-   Implemented three portfolio allocation approaches.
-   Completed validation backtests for 21D and 63D.
-   Verified the reusable portfolio engine against Notebook results.
-   Compared portfolio performance with SPY using matching validation
    calendars.

### 10.2 Final allocation decisions

  Horizon   Return-oriented choice   Risk-adjusted choice
  --------- ------------------------ ----------------------
  21D       Inverse Volatility       Inverse Volatility
  63D       Rank-Based               Inverse Volatility

The allocation method remains configurable by horizon and objective.

### 10.3 Limitations and interpretation

1.  **Validation only:** The Test set has not been used. Final
    out-of-sample conclusions remain pending.
2.  **Short evaluation windows:** CAGR is annualized from a period
    shorter than a full year and may be unstable.
3.  **Higher risk than SPY:** Strategy volatility and maximum drawdown
    were higher than the benchmark.
4.  **Model fit:** Validation R² was modest. The model's value is
    assessed partly through cross-sectional ranking and portfolio
    outcomes.
5.  **Benchmark costs:** SPY Buy & Hold was evaluated without
    transaction costs or slippage, while strategy portfolios included
    trading costs and slippage.
6.  **Benchmark scope:** SPY is an ETF proxy for the S&P 500, not the
    index itself.
7.  **Execution assumptions:** Results depend on next-session execution,
    adjusted-price treatment, rebalance schedule, and the stated cost
    assumptions.
8.  **CAGR interpretation:** Annualized figures should not be
    extrapolated as expected future returns.

### 10.4 Conclusion

On the recorded validation period, Strategy 1 substantially outperformed
SPY in total return and annualized CAGR across both horizons and all
three allocation methods.

Inverse Volatility was the strongest overall choice for the 21D horizon.
For 63D, Rank-Based Weighting produced the highest return, while Inverse
Volatility delivered the strongest risk-adjusted profile.

Strategy 1's model, portfolio construction, backtesting, and
benchmark-comparison stages are complete for the current validation
phase. A separate Test evaluation should be reserved for a later,
untouched assessment.

------------------------------------------------------------------------

## 11. Reproducibility References

Key project artifacts and locations:

-   Training folder:
    `data/final_datasets/dataset_to_train/strategy_1_sector_rotation/`
-   Portfolio engine: `strategies_scripts/portfolio_engine.py`
-   Feature dataset: `sector_rotation_features.parquet`
-   Target dataset: `strategy_1_targets.parquet` (actual project
    filename should be retained if different)
-   Benchmark data in the active Notebook: `spy_benchmark_data`
-   Portfolio backtest results in the active Notebook:
    `allocation_backtest_results`
-   Benchmark comparison table in the active Notebook: `comparison_df`

**Documentation note:** Confirm the exact target parquet filename and
the exact saved model/prediction artifact names from the project
directory before publishing this report as a fully reproducible run
record.
