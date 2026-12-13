# Strategy 2 — Sector-Aware Pairs Trading

## Full Technical Development and Performance Report

**Project:** Stock Market Machine Learning Project  
**Strategy:** Strategy 2 — Pairs Trading  
**Evaluation:** Validation Set  
**Initial Capital:** $100,000  
**Evaluation Period:** December 11, 2024 – July 22, 2025

---

# 1. Executive Overview

Strategy 2 is a machine-learning-assisted pairs trading strategy designed to identify and trade relative-price opportunities between pairs of stocks.

Unlike a traditional directional trading strategy, which attempts to predict whether an individual stock will rise or fall, pairs trading focuses on the relative performance of two stocks.

The strategy combines three main components:

1. **Stock-Level Prediction (Model 1):** Predicts the future adjusted closing price of individual stocks.
2. **Pair-Level Prediction (Model 2):** Predicts the future return of a stock pair using pair-specific and stock-level features.
3. **Portfolio Management and Simulation:** Integrates model predictions with trading signals, portfolio constraints, position valuation, and risk management.

The objective is to select attractive pairs, determine the appropriate spread direction, allocate capital, and evaluate the resulting portfolio against an equal-weight buy-and-hold benchmark.

## 1.1 Final Performance Overview

| Metric | Strategy 2 | Benchmark |
|---|---:|---:|
| Initial Capital | $100,000 | $100,000 |
| Final Equity | $113,023.08 | $110,439.16 |
| Total Return | 13.02% | 10.44% |
| CAGR | 22.83% | 18.15% |
| Annualized Volatility | 16.35% | 25.42% |
| Sharpe Ratio | 1.3385 | 0.7825 |
| Maximum Drawdown | -5.40% | -21.81% |

Strategy 2 outperformed the benchmark during the selected validation period in total return, annualized return, Sharpe ratio, volatility, and maximum drawdown.

These results are subject to the methodological limitations discussed in this report.

---

# 2. Strategy Architecture

The strategy follows a sequential architecture consisting of data preparation, predictive modeling, pair selection, portfolio construction, risk management, simulation, and performance evaluation.

## 2.1 Main Components

The strategy is divided into three main components:

### Model 1 — Stock-Level Prediction

Predicts the future adjusted closing price of individual stocks over a 60-trading-session horizon using Ridge Regression.

### Model 2 — Pair-Level Prediction

Predicts the future normalized beta-weighted return of stock pairs over a 63-trading-session horizon using Random Forest Regression.

### Portfolio Management and Simulation

Integrates model predictions with pair trading signals, liquidity filters, daily ranking, portfolio allocation constraints, and risk management rules.

## 2.2 Strategy Workflow

The overall workflow is:

1. Data preparation and validation.
2. Stock-level target and feature engineering.
3. Model 1 training and validation.
4. Pair-level target and feature engineering.
5. Model 2 training and validation.
6. Integration of stock-level and pair-level predictions.
7. Pair trading signal generation.
8. Liquidity filtering and daily ranking.
9. Portfolio construction and capital allocation.
10. Risk-controlled position simulation.
11. Daily position valuation.
12. Equity curve construction.
13. Benchmark construction.
14. Performance evaluation and comparison.
15. Output storage and audit verification.

---

# 3. Development Stages

The following sections document the implementation of Strategy 2 in chronological order.

## Stage 1 — Data Preparation

This stage covers the preparation and validation of the historical stock data, technical features, economic variables, and pair-level statistical information required by the strategy.

The strategy uses a stock universe consisting of 233 selected stocks.

The universe was previously reduced from a much larger initial universe through classification and data-quality filtering. Only stocks supported by the approved universe and available historical data were retained.

The pair-level dataset contains:

- 532 retained stock pairs.
- 667,128 observations in the original pair trading input.
- 7,290 observations in the Model 2 validation dataset.
- 50,199 observations in the Model 2 training dataset.

The dataset combines:

- Historical adjusted closing prices.
- Technical indicators and momentum features.
- Statistical pair relationships.
- Rolling spread and hedge-ratio information.
- Sector and industry information.
- Liquidity-related features.
- Stock-level predictive information.

The original stock universe and pair universe were kept consistent with the approved project datasets.

### Stage 2 — Stock-Level Prediction (Model 1)

Model 1 predicts the future adjusted closing price of each individual stock.

Its predictions provide additional information to the pair-level model and the subsequent strategy integration process.

#### 2.1 Target Engineering

The target is the adjusted closing price 60 trading sessions into the future.

For stock \(i\) at date \(t\):

\[
Target_{i,t}^{60D} = AdjClose_{i,t+60}
\]

The target was constructed using the adjusted closing price and a forward shift within each stock's time series.

The corresponding future date was also retained as:

\[
FutureDate_{i,t}^{60D} = Date_{i,t+60}
\]

This ensures that the target represents a future observation for the same stock.

#### 2.2 Feature Preparation

The Model 1 dataset contained 237 initial candidate features.

Three BAML-related features were excluded:

- `ECON_FRED_BAMLH0A0HYM2_Calendar_Days_Since_Availability`
- `ECON_FRED_BAMLH0A0HYM2_Calendar_Days_Since_Observation`
- `ECON_FRED_BAMLH0A0HYM2_Value`

The remaining feature count was 234.

#### 2.3 Model Selection

Ridge Regression was selected as the Model 1 algorithm.

The regularization parameter was:

\[
\alpha = 3.5
\]

Ridge Regression minimizes the following objective function:

\[
\min_{\beta}
\left[
\sum_{i=1}^{n}(y_i-\hat{y}_i)^2
+
\alpha\sum_{j=1}^{p}\beta_j^2
\right]
\]

Where:

- \(y_i\): Actual future adjusted closing price.
- \(\hat{y}_i\): Predicted future adjusted closing price.
- \(\beta_j\): Model coefficient.
- \(\alpha\): Regularization strength.
- \(n\): Number of observations.
- \(p\): Number of features.

The L2 penalty reduces the magnitude of coefficients and helps control model complexity.

Ridge Regression was retained as the selected Model 1 algorithm. Other algorithms were not included in the final Model 1 implementation.

#### 2.4 Model 1 Results

Training performance:

| Metric | Training |
|---|---:|
| RMSE | 27.333353 |
| MAE | 13.694195 |
| R² | 0.969176 |
| Pearson Correlation | 0.984467 |
| Mean Daily Rank IC | 0.987132 |
| Median Daily Rank IC | 0.989290 |
| Positive Daily IC | 100% |

Validation performance:

| Metric | Validation |
|---|---:|
| RMSE | 47.546840 |
| MAE | 28.446392 |
| R² | 0.951966 |
| Pearson Correlation | 0.978721 |
| Mean Daily Rank IC | 0.981094 |
| Median Daily Rank IC | 0.980517 |
| Positive Daily IC | 100% |

The validation predictions contained:

- 27,161 observations.
- 229 stocks.
- 119 dates.
- Date range: April 1, 2025 – September 19, 2025.

The prediction output was stored in:

`STOCK_VALIDATION_PREDICTIONS_DF`

The prediction column was:

`Predicted_Future_Adj_Close_60D`

#### 2.5 Interpretation

Model 1 achieved strong validation performance in predicting future adjusted closing prices.

The high Pearson correlation and daily Rank IC indicate that the model preserved a strong relationship between predicted and actual future stock prices in the validation observations.

However, Model 1 predictions are not treated as actual market prices or guaranteed future returns.

They are predictive inputs used by the pair-level integration process.

The 60-session prediction horizon of Model 1 is distinct from the 63-session target horizon used by Model 2.

---

### Stage 3 — Pair-Level Prediction (Model 2)

Model 2 predicts the future return of a stock pair over a 63-session horizon.

Unlike Model 1, which predicts an individual stock's future adjusted closing price, Model 2 estimates the relative return associated with a pair trading opportunity.

#### 3.1 Model 2 Training Dataset

The approved training dataset was:

`strategy_2_pair_training_dataset.parquet`

Dataset characteristics:

| Property | Value |
|---|---:|
| Rows | 50,199 |
| Columns | 510 |
| Unique Pairs | 532 |
| Unique Dates | 1,072 |
| Start Date | 2022-05-20 |
| End Date | 2026-08-31 |

The target variable was:

`Target_Pair_Return_63D`

The identifier columns were:

- `Date`
- `Pair_ID`
- `Symbol_A`
- `Symbol_B`

Additional metadata included:

- `Window_Start`
- `Window_End`
- `Pair_Strategy`

#### 3.2 Feature Engineering

The pair-level feature structure contained six feature groups and 237 base features.

The stock-level features were represented separately for both pair legs:

\[
X_{A} = \text{Features of Stock A}
\]

\[
X_{B} = \text{Features of Stock B}
\]

This produced:

\[
237 \times 2 = 474
\]

leg-specific features.

The pair-specific features contributed an additional 28 features.

The resulting feature structure contained 502 numeric or specially treated features before final preprocessing.

The final preparation process produced 504 prepared features.

Special treatment was applied to the following columns:

**Pair_Strategy**

- Treated as a categorical feature.

**Window_Start and Window_End**

- Excluded from predictive features.
- Retained as metadata.

**Cointegration_FDR_Significant**

- Treated as a binary feature.
- A missing-value indicator was added:

`Cointegration_FDR_Significant_Missing`

This preserved information about missingness instead of silently treating missing values as ordinary binary values.

#### 3.3 Chronological Train, Validation, and Test Split

The dataset was split chronologically using a 60/20/20 structure with a 63-session purge between the partitions.

| Partition | Rows | Unique Pairs | Dates | Date Range |
|---|---:|---:|---:|---|
| Train | 26,415 | 511 | 580 | 2022-05-20 – 2024-09-11 |
| Validation | 7,290 | 511 | 151 | 2024-12-11 – 2025-07-22 |
| Test | 10,817 | 532 | 215 | 2025-10-21 – 2026-08-31 |

Purged observations:

\[
N_{purged} = 5,677
\]

The chronological split and purge were used to reduce the risk of information leakage between partitions, especially because the prediction target extends 63 sessions into the future.

The Test partition was not used in the reported performance evaluation in this report.

#### 3.4 Preprocessing

The preprocessing pipeline used:

**Numeric features**

- Median imputation.

**Categorical features**

- One-Hot Encoding.
- `Pair_Strategy` was the categorical input.

The preprocessing components were fitted using the training data only.

The fitted transformations were then applied to validation data.

This approach prevents validation observations from influencing the learned preprocessing parameters.

The prepared matrices contained 505 transformed features and were verified to contain finite values.

#### 3.5 Model Selection

Random Forest Regressor was selected as the Model 2 algorithm.

The final configuration was:

| Parameter | Value |
|---|---:|
| n_estimators | 300 |
| max_depth | 12 |
| min_samples_leaf | 25 |
| random_state | 42 |
| n_jobs | 2 |
| max_features | 1.0 |

The model estimates the target as an average of predictions from multiple decision trees:

\[
\hat{y}(x)=\frac{1}{M}\sum_{m=1}^{M}T_m(x)
\]

Where:

- \(M\): Number of trees.
- \(T_m(x)\): Prediction from tree \(m\).
- \(x\): Prepared pair-level feature vector.

The selected model was trained on the training partition.

Training time:

\[
TrainingTime = 344.94 \text{ seconds}
\]

#### 3.6 Model 2 Results

Training performance:

| Metric | Training |
|---|---:|
| RMSE | 0.118917 |
| MAE | 0.062518 |
| R² | 0.498967 |
| Pearson Correlation | 0.748596 |

Validation performance:

| Metric | Validation |
|---|---:|
| RMSE | 0.146668 |
| MAE | 0.097430 |
| R² | 0.002803 |
| Pearson Correlation | 0.196409 |

The validation results indicate a relatively weak linear relationship between the pair-level predictions and realized target values.

Although the model achieved a positive validation R², the value was close to zero.

Therefore, Model 2 predictions should be interpreted as ranking and selection signals rather than highly accurate estimates of exact future pair returns.

---

### Stage 4 — Pair Return Engineering

The pair return target is based on the relative performance of the two stocks and a rolling hedge coefficient.

The target was constructed from the individual stock returns and the pair trading direction.

#### 4.1 Individual Stock Returns

For stock \(A\):

\[
R_A^{63D} =
\frac{AdjClose_{A,t+63}}{AdjClose_{A,t}} - 1
\]

For stock \(B\):

\[
R_B^{63D} =
\frac{AdjClose_{B,t+63}}{AdjClose_{B,t}} - 1
\]

Where:

- \(AdjClose_{A,t}\): Adjusted closing price of Stock A at time \(t\).
- \(AdjClose_{B,t}\): Adjusted closing price of Stock B at time \(t\).
- \(AdjClose_{A,t+63}\): Future adjusted closing price of Stock A.
- \(AdjClose_{B,t+63}\): Future adjusted closing price of Stock B.

The individual forward returns were calculated using the pair dataset's forward-price information.

#### 4.2 Pair Trading Direction

The trading direction is determined by the spread Z-score.

The implemented signal rules are:

\[
Signal_t =
\begin{cases}
LONG\_SPREAD & Z_t \leq -2\\
SHORT\_SPREAD & Z_t \geq +2\\
NO\_TRADE & \text{otherwise}
\end{cases}
\]

The corresponding direction variable is:

\[
D =
\begin{cases}
+1 & LONG\_SPREAD\\
-1 & SHORT\_SPREAD\\
0 & NO\_TRADE
\end{cases}
\]

The trading interpretation is:

| Signal | Stock A | Stock B |
|---|---|---|
| LONG_SPREAD | Buy | Short |
| SHORT_SPREAD | Short | Buy |
| NO_TRADE | No position | No position |

#### 4.3 Beta-Weighted Pair Return

The pair target is defined as:

\[
TargetPairReturn_{63D}
=
D
\times
\frac{R_A^{63D}-\beta R_B^{63D}}
{1+|\beta|}
\]

Where:

- \(D\): Trading direction.
- \(R_A^{63D}\): Forward return of Stock A.
- \(R_B^{63D}\): Forward return of Stock B.
- \(\beta\): Pair hedge coefficient.

The denominator normalizes the beta-weighted relative return.

This is a normalized beta-weighted relative-return measure.

It is not automatically equivalent to the cash return of a fully specified long-short portfolio with actual leg notionals, financing, margin, and transaction costs.

Consequently, the target is used as a pair-level predictive measure and a return proxy in the subsequent simulation.

It is important not to interpret values below -100% as impossible or invalid observations. The normalized formula is not a conventional fully funded portfolio return with a strict -100% lower bound.

---

### Stage 5 — Model Integration

The strategy integrates the stock-level and pair-level predictions.

The integration process combines:

1. Pair validation observations.
2. Model 1 stock predictions.
3. Model 2 pair predictions.

The integration function was:

`GENERATE_PAIR_STRATEGY_INPUT`

The integration process matches stock predictions to the two stocks forming each pair and combines them with the pair-level predictions.

The output was:

`PAIR_STRATEGY_INPUT_DF`

#### 5.1 Integration Results

| Property | Result |
|---|---:|
| Output Rows | 2,960 |
| Unique Pairs | 488 |
| Unique Dates | 77 |
| Start Date | 2025-04-01 |
| End Date | 2025-07-22 |

The integration period is shorter than the full Model 2 validation period because it depends on the overlap between the stock-level prediction dates and the pair-level validation dates.

The stock validation predictions extended through September 19, 2025, but the pair strategy evaluation was restricted to July 22, 2025.

The overlap contained 77 dates.

A total of 4,330 pair validation rows did not have both required stock predictions available for integration.

These rows were not treated as valid integrated observations.

#### 5.2 Predicted Pair Return Distribution

The integrated pair predictions had the following characteristics:

| Statistic | Value |
|---|---:|
| Mean | -0.001744 |
| Standard Deviation | 0.047190 |
| Minimum | -0.501200 |
| Maximum | 0.128035 |

The predicted return was used as a ranking signal in portfolio construction.

It was not treated as a guaranteed realized return.

---

### Stage 6 — Trading Signal Generation

The trading signal generation function was:

`GENERATE_PAIR_SIGNALS`

The function combines pair-level spread information and trading direction to identify long-spread and short-spread opportunities.

Signal generation results:

| Signal | Number of Observations |
|---|---:|
| LONG_SPREAD | 1,642 |
| SHORT_SPREAD | 1,318 |
| NO_TRADE | 0 |
| Total | 2,960 |

Missing spread Z-score observations:

\[
MissingZScore = 0
\]

The signal generation process therefore produced a valid direction for all integrated observations.

The liquidity validation also required both legs to satisfy:

- `Both_Legs_ADV20_Valid`
- `Both_Legs_ADV63_Valid`

All 2,960 integrated observations passed the liquidity filters.

---

### Stage 7 — Daily Ranking and Portfolio Construction

The strategy ranks eligible pair opportunities on each trading date.

The ranking method is based on:

`PREDICTED_RETURN`

The daily ranking dataset contained:

- 2,960 observations.
- 488 unique pairs.
- 77 trading dates.
- 9 to 235 candidates per date.
- Average of 38.44 candidates per date.

No duplicate daily ranks were detected.

#### 7.1 Portfolio Configuration

The approved portfolio configuration was:

| Parameter | Value |
|---|---|
| MAX_OPEN_PAIRS | 10 |
| MIN_EXPECTED_RETURN | 0.00 |
| RANKING_METHOD | PREDICTED_RETURN |
| PREVENT_STOCK_OVERLAP | True |
| MAX_STOCK_EXPOSURE | 1 |
| ALLOCATION_METHOD | EQUAL_WEIGHT |
| MAX_PORTFOLIO_ALLOCATION | 1.00 |
| MAX_PAIR_ALLOCATION | 0.10 |
| ALLOW_LONG_SPREAD | True |
| ALLOW_SHORT_SPREAD | True |

The portfolio construction process applies the following constraints:

1. Only eligible pairs are considered.
2. Pairs are ranked using predicted returns.
3. Pairs below the minimum expected return threshold are excluded.
4. The maximum number of selected pairs is limited.
5. Stock overlap between selected pairs is prevented.
6. Total portfolio allocation cannot exceed 100%.
7. Allocation per pair cannot exceed 10%.

#### 7.2 Portfolio Construction Results

The daily portfolio construction output was:

| Metric | Result |
|---|---:|
| Input Observations | 2,960 |
| Eligible Observations | 1,651 |
| Selected Observations | 533 |
| Unique Selected Pairs | 197 |
| Trading Dates | 77 |
| Average Daily Positions | 6.92 |
| Average Daily Allocation | 69.22% |
| Maximum Daily Allocation | 100% |

The latest portfolio construction date, July 22, 2025, contained 10 selected positions with an allocation of 10% each.

These portfolio construction results represent daily candidate allocations. They are not, by themselves, a persistent cash-accounting simulation.

The subsequent simulation handles entries, exits, open positions, and capital accounting.

---

### Stage 8 — Risk Management

Risk management was added to control the holding period and limit adverse price movements.

The configured risk rules were:

| Rule | Value |
|---|---:|
| Stop Loss | -10% |
| Take Profit | +20% |
| Maximum Holding Period | 63 Sessions |
| Enable Stop Loss | True |
| Enable Take Profit | True |
| Exit on Stop Loss | True |
| Exit on Take Profit | True |

The simulation uses the following exit conditions:

**Stop Loss**

\[
PairReturn_t \leq -0.10
\]

**Take Profit**

\[
PairReturn_t \geq 0.20
\]

**Maximum Holding Period**

\[
HoldingSessions \geq 63
\]

The stop-loss and take-profit checks are based on daily closing valuations.

They are not intraday execution rules.

A gap between consecutive closing prices may therefore cause the realized exit return to exceed the configured threshold.

The maximum holding-period implementation exits at the first available observation on or after the 63-session threshold. Therefore, actual holding periods may exceed 63 sessions when the pair does not have an observation exactly on the threshold date.

The time-based exit takes priority over stop-loss and take-profit checks after the maximum holding threshold has been reached.

#### 8.1 Simulation Configuration

The simulation used:

| Parameter | Value |
|---|---:|
| Initial Capital | $100,000 |
| Maximum Open Positions | 10 |
| Maximum Pair Allocation | 10% |
| Maximum Portfolio Allocation | 100% |
| Allocation Method | Equal Weight |
| Reinvest Profits | True |
| Prediction Horizon | 63 Sessions |
| Maximum Entries per Pair | 1 |
| Minimum Predicted Return | 0.00 |
| Entry Price Column | Adj Close |
| Exit Rule | FIXED_HORIZON |
| Exit After Sessions | 63 |
| Transaction Cost Rate | 0 |
| Short Borrow Cost Rate | 0 |

The risk configuration adds stop-loss, take-profit, and maximum holding-period rules to the simulation.

---

### Stage 9 — Validation Simulation

The simulation was conducted using the Model 2 validation period.

The evaluation window was:

\[
2024\text{-}12\text{-}11
\quad \text{to} \quad
2025\text{-}07\text{-}22
\]

The simulation contained 151 trading sessions.

The simulation was restricted to validation data. Training and test observations were not included in the reported simulation.

#### 9.1 Position Entry Rules

A pair is eligible for entry when it satisfies the configured signal, prediction, and portfolio constraints.

The simulation applies the following rules:

- Maximum 10 open positions.
- Maximum 10% allocation per pair.
- Maximum 100% total allocation.
- Equal-weight allocation.
- No overlapping stocks among open positions.
- Each pair can be entered only once.

A pair that has already been entered is not entered again if another signal appears later.

#### 9.2 Baseline Fixed-Horizon Simulation

Before applying the additional risk rules, the baseline simulation produced:

| Metric | Result |
|---|---:|
| Initial Capital | $100,000 |
| Final Cash | $5,097.49 |
| Final Deployed Capital | $108,184.06 |
| Equity at Cost | $113,281.55 |
| Realized PnL | $13,281.55 |
| Closed Trades | 10 |
| Open Trades | 10 |
| Total Entered Pairs | 20 |
| Total Return at Cost | 13.28% |

This baseline used the fixed-horizon exit configuration.

#### 9.3 Risk-Controlled Simulation

After applying stop-loss, take-profit, and maximum holding-period rules, the simulation produced:

| Metric | Result |
|---|---:|
| Initial Capital | $100,000 |
| Final Cash | $7,204.48 |
| Final Deployed Capital | $100,523.26 |
| Equity at Cost | $107,727.74 |
| Realized Net PnL | $7,727.74 |
| Closed Trades | 8 |
| Open Trades | 10 |
| Total Entered Pairs | 18 |
| Total Return at Cost | 7.73% |

Exit reason distribution:

| Exit Reason | Number of Trades |
|---|---:|
| Stop Loss | 3 |
| Take Profit | 2 |
| Maximum Holding Period | 3 |
| Total | 8 |

The risk-controlled simulation had 18 entered positions, of which 8 were closed and 10 remained open at the validation end.

The final daily equity curve was subsequently recalculated using complete underlying stock-price histories for all 18 entered positions.

The final equity curve should be used for performance reporting rather than the earlier sparse-path unrealized PnL estimate.

---

### Stage 10 — Daily Position Valuation

The daily valuation process was designed to track the performance of each entered pair using the adjusted closing prices of its underlying stocks.

The valuation function was:

`BUILD_DAILY_POSITION_VALUATION`

It uses:

- Position entry date.
- Entry adjusted closing price for Stock A.
- Entry adjusted closing price for Stock B.
- Entry hedge coefficient.
- Trade direction.
- Daily adjusted closing prices for both legs.
- Exit date, if the position was closed.

#### 10.1 Individual Leg Returns

For Stock A:

\[
R_{A,t}
=
\frac{AdjClose_{A,t}}{AdjClose_{A,Entry}}-1
\]

For Stock B:

\[
R_{B,t}
=
\frac{AdjClose_{B,t}}{AdjClose_{B,Entry}}-1
\]

Where:

- \(AdjClose_{A,Entry}\): Adjusted closing price of Stock A at entry.
- \(AdjClose_{B,Entry}\): Adjusted closing price of Stock B at entry.
- \(AdjClose_{A,t}\): Adjusted closing price of Stock A on date \(t\).
- \(AdjClose_{B,t}\): Adjusted closing price of Stock B on date \(t\).

#### 10.2 Pair Return Since Entry

The pair return since entry is calculated as:

\[
PairReturn_t
=
D
\times
\frac{R_{A,t}-\beta_{Entry}R_{B,t}}
{1+|\beta_{Entry}|}
\]

Where:

- \(D\): Trade direction.
- \(\beta_{Entry}\): Hedge coefficient recorded at entry.
- \(R_{A,t}\): Stock A return since entry.
- \(R_{B,t}\): Stock B return since entry.

The hedge coefficient is fixed at the value recorded at entry for the position valuation calculation.

This ensures that the valuation uses the same entry reference rather than changing the hedge coefficient throughout the position's life.

#### 10.3 Unrealized Profit and Loss

The unrealized profit and loss is calculated as:

\[
UnrealizedPnL_t
=
Allocation \times PairReturn_t
\]

Where:

- \(Allocation\): Capital allocated to the pair.
- \(PairReturn_t\): Normalized beta-weighted pair return since entry.

This calculation provides the simulation's unrealized PnL proxy.

It does not independently reconstruct the actual cash flows of two separately financed stock legs.

#### 10.4 Daily Position Path Results

The final daily position path contained:

| Property | Result |
|---|---:|
| Rows | 766 |
| Unique Positions | 18 |
| Closed Positions | 8 |
| Open Positions | 10 |
| Missing Valuations | 0 |

The daily path included:

- Date.
- Pair_ID.
- Entry_Date.
- Exit_Date.
- Entry_Price_A.
- Entry_Price_B.
- Entry_Beta.
- Trade_Direction.
- Allocation.
- Adj_Close_A.
- Adj_Close_B.
- Return_A.
- Return_B.
- Pair_Return_Since_Entry.
- Unrealized_PnL.

The valuation audit confirmed that:

- All 18 positions had matching entry beta references.
- All 18 positions had matching trade directions.
- Closed position paths ended on their actual exit dates.
- Open position paths continued through the validation end date.
- No missing valuation observations were found.

The audit status was PASS.

---

### Stage 11 — Daily Equity Curve Construction

The daily equity curve combines cash, deployed capital, and unrealized PnL.

The function used was:

`BUILD_DAILY_EQUITY_CURVE`

The accounting process separates realized and unrealized performance to avoid double counting.

#### 11.1 Cash Balance

Cash is calculated as:

\[
Cash_t =
InitialCapital
+
\sum_{j \in Exits_t}(Allocation_j+NetPnL_j)
-
\sum_{j \in Entries_t}Allocation_j
\]

Where:

- \(InitialCapital\): Initial portfolio capital.
- \(Allocation_j\): Capital allocated to position \(j\).
- \(NetPnL_j\): Realized PnL for a closed position.
- Entries reduce cash.
- Exits return allocated capital and realized PnL to cash.

#### 11.2 Deployed Capital

Deployed capital represents the total allocation of positions that remain active on date \(t\).

\[
DeployedCapital_t
=
\sum_{j \in ActivePositions_t}Allocation_j
\]

Closed positions are excluded from deployed capital after their exit dates.

#### 11.3 Unrealized PnL

Unrealized PnL is calculated as:

\[
UnrealizedPnL_t
=
\sum_{j \in ActivePositions_t}UnrealizedPnL_{j,t}
\]

Only active positions are included.

The unrealized PnL on the exit date is excluded because the position's realized result is already reflected in cash.

#### 11.4 Equity Calculation

The final equity calculation is:

\[
Equity_t =
Cash_t
+
DeployedCapital_t
+
UnrealizedPnL_t
\]

This accounting identity avoids double counting realized PnL.

#### 11.5 Final Equity Curve

The final daily equity curve contained 151 observations.

Final values on July 22, 2025:

| Component | Value |
|---|---:|
| Cash | $7,204.48 |
| Deployed Capital | $100,523.26 |
| Unrealized PnL | $5,295.34 |
| Final Equity | $113,023.08 |

The equity identity was verified:

\[
7,204.48+100,523.26+5,295.34
=
113,023.08
\]

#### 11.6 Equity Reconciliation Audit

The following checks were performed:

1. Cash reconciliation.
2. Deployed capital reconciliation.
3. Unrealized PnL reconciliation.
4. Equity identity.
5. Initial equity.
6. Non-negative cash.
7. Unique dates.
8. Complete trading sessions.

All eight checks passed.

The maximum reconciliation difference across the checks was zero dollars.

---

### Stage 12 — Benchmark Construction

A benchmark was constructed to compare the pairs trading strategy against a simple stock investment portfolio.

The benchmark used the same approved 233-stock universe as the strategy's stock-level dataset.

It did not use SPY as the benchmark.

#### 12.1 Benchmark Universe

The original universe contained 233 stocks.

Seven stocks were excluded because they did not have complete price histories throughout the benchmark period:

- BMNR
- CBRS
- CRCL
- MDLN
- SKHY
- SNDK
- SPCX

The final benchmark contained:

\[
233-7=226 \text{ stocks}
\]

The benchmark price dataset contained:

- 35,183 rows.
- 226 included stocks.
- 151 trading sessions.
- Five columns: Date, Original_Symbol, Open, Close, Adj Close.

The benchmark used adjusted closing prices.

#### 12.2 Benchmark Portfolio Construction

The benchmark was constructed as an equal-weight buy-and-hold portfolio.

Initial capital:

\[
InitialCapital = \$100,000
\]

Initial allocation per stock:

\[
AllocationPerStock =
\frac{100,000}{226}
\]

\[
AllocationPerStock \approx \$442.48
\]

The benchmark purchases equal initial allocations across the 226 included stocks.

Shares are held throughout the evaluation period without daily rebalancing.

This makes the benchmark a fixed-share equal-weight buy-and-hold portfolio rather than a daily rebalanced equal-weight portfolio.

#### 12.3 Benchmark Results

| Metric | Result |
|---|---:|
| Initial Capital | $100,000 |
| Final Equity | $110,439.16 |
| Total Return | 10.44% |
| CAGR | 18.15% |
| Annualized Volatility | 25.42% |
| Sharpe Ratio | 0.7825 |
| Maximum Drawdown | -21.81% |
| Included Stocks | 226 |
| Excluded Stocks | 7 |
| Trading Sessions | 151 |

---

### Stage 13 — Performance Evaluation

A standardized performance calculation function was used:

`CALCULATE_PERFORMANCE_METRICS`

The same calculation methodology was applied to the strategy and the benchmark.

The function calculates:

- Total return.
- CAGR.
- Annualized volatility.
- Sharpe ratio.
- Maximum drawdown.
- Positive-day percentage.
- Negative-day percentage.
- Average daily return.
- Best daily return.
- Worst daily return.
- Rolling 21-session return.
- Rolling 63-session return.

#### 13.1 Total Return

Total return is:

\[
TotalReturn =
\frac{Equity_{Final}}{Equity_{Initial}}-1
\]

For Strategy 2:

\[
TotalReturn =
\frac{113,023.08}{100,000}-1
\]

\[
TotalReturn = 13.02\%
\]

For the benchmark:

\[
TotalReturn =
\frac{110,439.16}{100,000}-1
\]

\[
TotalReturn = 10.44\%
\]

#### 13.2 Compound Annual Growth Rate

CAGR is calculated using the elapsed evaluation period and annualization convention:

\[
CAGR =
\left(
\frac{Equity_{Final}}{Equity_{Initial}}
\right)^{\frac{252}{N}}-1
\]

Where:

- \(N\): Number of daily return observations.
- 252: Annual trading-day convention.

The evaluation contained 151 equity observations and 150 daily return observations.

Strategy 2:

\[
CAGR \approx 22.83\%
\]

Benchmark:

\[
CAGR \approx 18.15\%
\]

These are annualized equivalents based on a period shorter than one year. They should not be interpreted as realized full-year returns.

#### 13.3 Daily Returns

Daily return is:

\[
r_t =
\frac{Equity_t}{Equity_{t-1}}-1
\]

The strategy's daily returns include periods with no new positions or limited capital deployment.

Consequently, the strategy may have zero-return days when the portfolio is partially or fully inactive.

#### 13.4 Annualized Volatility

Annualized volatility is:

\[
Volatility_{Annual}
=
\sigma(r_t)\sqrt{252}
\]

Where:

- \(\sigma(r_t)\): Standard deviation of daily returns.
- 252: Annual trading-day convention.

Results:

| Portfolio | Annualized Volatility |
|---|---:|
| Strategy 2 | 16.35% |
| Benchmark | 25.42% |

Strategy 2 exhibited lower annualized volatility during the evaluation period.

#### 13.5 Sharpe Ratio

The Sharpe ratio is:

\[
Sharpe =
\frac{\overline{r}-r_f}{\sigma(r)}
\sqrt{252}
\]

Where:

- \(\overline{r}\): Average daily portfolio return.
- \(r_f\): Daily risk-free rate.
- \(\sigma(r)\): Standard deviation of daily returns.

The implementation used a zero risk-free rate.

Results:

| Portfolio | Sharpe Ratio |
|---|---:|
| Strategy 2 | 1.3385 |
| Benchmark | 0.7825 |

Strategy 2 achieved a higher Sharpe ratio over the validation period.

#### 13.6 Maximum Drawdown

Drawdown is calculated as:

\[
Drawdown_t =
\frac{Equity_t}{RunningPeak_t}-1
\]

Where:

\[
RunningPeak_t =
\max(Equity_0,\ldots,Equity_t)
\]

Maximum drawdown is:

\[
MDD = \min_t(Drawdown_t)
\]

Results:

| Portfolio | Maximum Drawdown |
|---|---:|
| Strategy 2 | -5.40% |
| Benchmark | -21.81% |

The strategy experienced a smaller maximum drawdown than the benchmark during the selected period.

#### 13.7 Positive and Negative Days

| Metric | Strategy 2 | Benchmark |
|---|---:|---:|
| Positive Days | 28.00% | 58.67% |
| Negative Days | 22.67% | 41.33% |
| Zero-Return Days | 49.33% | 0.00% |

The large proportion of zero-return days in Strategy 2 reflects periods when the portfolio had limited exposure or no active positions.

Therefore, positive and negative days do not sum to 100% for Strategy 2.

#### 13.8 Additional Daily Return Statistics

| Metric | Strategy 2 | Benchmark |
|---|---:|---:|
| Average Daily Return | 0.09% | 0.08% |
| Best Day | 7.86% | 9.25% |
| Worst Day | -3.84% | -6.37% |

The strategy had a lower best daily return than the benchmark but also a less negative worst daily return.

---

### Stage 14 — Final Strategy and Benchmark Comparison

The standardized comparison was stored in:

`STRATEGY_2_FINAL_COMPARISON_DF`

The combined equity curve was stored in:

`STRATEGY_2_FINAL_EQUITY_CURVE_DF`

The combined curve contains:

- Date.
- Strategy_2_Equity.
- Benchmark_Equity.
- Strategy_2_Normalized.
- Benchmark_Normalized.

The curve contains 151 observations, with matching dates for both portfolios.

Both normalized equity curves begin at 1.

#### 14.1 Final Comparison Table

| Metric | Strategy 2 | Benchmark | Difference |
|---|---:|---:|---:|
| Total Return | 13.02% | 10.44% | +2.58 percentage points |
| CAGR | 22.83% | 18.15% | +4.68 percentage points |
| Annualized Volatility | 16.35% | 25.42% | -9.07 percentage points |
| Sharpe Ratio | 1.3385 | 0.7825 | +0.5560 |
| Maximum Drawdown | -5.40% | -21.81% | +16.41 percentage points |
| Positive Days | 28.00% | 58.67% | -30.67 percentage points |
| Negative Days | 22.67% | 41.33% | -18.66 percentage points |
| Best Day | 7.86% | 9.25% | -1.39 percentage points |
| Worst Day | -3.84% | -6.37% | +2.53 percentage points |

#### 14.2 Interpretation

During the selected validation period, Strategy 2 achieved:

- Higher total return.
- Higher annualized return.
- Higher Sharpe ratio.
- Lower annualized volatility.
- Lower maximum drawdown.

The benchmark had a higher percentage of positive days because it remained invested in stocks throughout the evaluation period.

Strategy 2 maintained capital in cash when positions were not active or when portfolio constraints prevented additional entries.

The comparison therefore reflects different exposure profiles:

- Strategy 2: Selective pair opportunities with cash allocation and position constraints.
- Benchmark: Continuous exposure to 226 stocks through a fixed-share buy-and-hold portfolio.

The results are encouraging but do not establish that Strategy 2 will outperform over longer periods or in different market regimes.

---

### Stage 15 — Output Storage and Auditability

The final outputs were organized under:

`data/final_datasets/developing strategies/strategy_2_pairs_trading/`

The folder structure is:

```text
strategy_2_pairs_trading/
│
├── performance/
│   ├── strategy_2_performance_comparison.csv
│   ├── strategy_2_performance_metrics.json
│   └── strategy_2_equity_curve.parquet
│
├── simulation/
│   ├── strategy_2_daily_position_path.parquet
│   ├── strategy_2_closed_trades.parquet
│   ├── strategy_2_open_positions.parquet
│   └── strategy_2_all_positions.parquet
│
└── audits/
    ├── strategy_2_performance_audit.json
    └── strategy_2_simulation_audit.json
```

#### 15.1 Performance Output Audit

The performance outputs were successfully saved and verified.

| Output | Status |
|---|---|
| Performance Comparison CSV | PASS |
| Performance Metrics JSON | PASS |
| Combined Equity Curve Parquet | PASS |
| Performance Audit JSON | PASS |

The equity curve contained 151 rows and five columns.

The comparison table contained nine metrics and four columns.

SHA256 hashes were generated for the saved outputs.

#### 15.2 Simulation Output Audit

The simulation outputs were successfully saved and reloaded.

| Output | Rows | Columns | Status |
|---|---:|---:|---|
| Daily Position Path | 766 | 15 | PASS |
| Closed Trades | 8 | 13 | PASS |
| Open Positions | 10 | 10 | PASS |
| All Positions | 18 | 10 | PASS |

Each saved file was reloaded and checked against its original DataFrame dimensions and column structure.

SHA256 hashes were generated for all four files.

The simulation audit status was PASS.

---

### Stage 16 — Methodological Limitations

Several limitations must be considered when interpreting the reported results.

#### 16.1 Normalized Pair Return

The pair return formula is a normalized beta-weighted relative-return proxy.

It does not independently calculate the actual cash flows of a fully specified long-short portfolio.

A production-grade PnL implementation would require explicit leg notionals, short-sale proceeds, financing, margin, borrow availability, and execution accounting.

Therefore, the reported equity curve should be interpreted as the simulation's normalized pair-return-based equity measure rather than independently verified executable cash PnL.

#### 16.2 Transaction Costs

Transaction costs were configured as zero:

\[
TransactionCostRate = 0
\]

The simulation does not include commissions, bid-ask spreads, slippage, or market impact.

These costs could materially affect the realized profitability of a pairs trading strategy.

#### 16.3 Short Borrow Costs

Short borrow costs were also configured as zero:

\[
ShortBorrowCostRate = 0
\]

Actual short positions may incur borrow fees and may be subject to availability constraints.

#### 16.4 Validation Period

The evaluation covered 151 trading sessions, corresponding to 150 daily return observations.

This is shorter than one full trading year.

CAGR and annualized volatility are therefore annualized estimates based on a relatively short evaluation window.

#### 16.5 Exit Execution

Stop-loss and take-profit rules use daily closing valuations.

Intraday price movements and execution slippage are not modeled.

The realized exit price may differ from the configured stop-loss or take-profit threshold.

#### 16.6 Maximum Holding Period

The maximum holding period is implemented using available pair observations.

If no observation exists exactly on the 63rd session, the first available observation afterward may be used.

Therefore, some positions may remain open beyond 63 sessions before the time-based exit is applied.

#### 16.7 Model 2 Predictive Strength

Model 2 achieved a validation R² of approximately 0.0028 and Pearson correlation of approximately 0.1964.

This indicates that its exact numerical return predictions have limited explanatory strength on validation data.

The predictions are used primarily for ranking and selection, and their practical usefulness requires further evaluation over longer and unseen periods.

#### 16.8 Benchmark Construction

The benchmark uses 226 stocks with complete price coverage throughout the evaluation period.

Seven stocks from the original 233-stock universe were excluded because of incomplete price histories.

The benchmark is a fixed-share equal-weight buy-and-hold portfolio, not a daily rebalanced portfolio.

#### 16.9 Open Positions

Ten positions remained open at the validation end date.

They were valued using available adjusted closing prices through July 22, 2025.

No future exit price or realized return was invented for these positions.

Their final contribution to the equity curve is based on the last available valuation within the validation period.

---

### Stage 17 — Final Conclusions

Strategy 2 successfully combines stock-level prediction, pair-level prediction, statistical trading signals, portfolio construction, risk management, and daily performance evaluation.

The completed workflow includes:

1. Stock-level Ridge Regression prediction.
2. Pair-level Random Forest prediction.
3. Pair return target engineering.
4. Integration of stock and pair predictions.
5. Spread-based trading signal generation.
6. Liquidity filtering.
7. Daily pair ranking.
8. Portfolio construction with allocation and overlap constraints.
9. Stop-loss, take-profit, and holding-period management.
10. Daily position valuation.
11. Equity curve construction.
12. Benchmark comparison.
13. Output persistence and SHA256 auditing.

The final validation results show that Strategy 2 outperformed the selected equal-weight buy-and-hold benchmark on several reported risk and return measures.

However, the normalized pair-return methodology, zero transaction and borrow costs, short evaluation period, and limited Model 2 validation R² must be considered before interpreting the results as evidence of deployable profitability.

The strategy has reached a completed validation and performance-reporting stage.

Further development should focus on:

- Explicit cash-flow accounting for both pair legs.
- Transaction costs and short-borrow modeling.
- More realistic execution assumptions.
- Evaluation over additional market regimes.
- Final out-of-sample testing.
- Reproducible Python modules and pipeline implementation.

---

## Final Development Status

| Component | Status |
|---|---|
| Data Preparation | Completed |
| Model 1 — Stock Prediction | Completed |
| Model 2 — Pair Prediction | Completed |
| Pair Return Engineering | Completed |
| Model Integration | Completed |
| Signal Generation | Completed |
| Portfolio Construction | Completed |
| Risk Management | Completed |
| Validation Simulation | Completed |
| Daily Position Valuation | Completed |
| Equity Curve | Completed |
| Benchmark Construction | Completed |
| Performance Comparison | Completed |
| Output Persistence | PASS |
| SHA256 Auditing | PASS |
| Technical Documentation | Documented |

**Final Status: Strategy 2 validation, simulation, and performance evaluation completed, subject to the methodological limitations documented above.**
