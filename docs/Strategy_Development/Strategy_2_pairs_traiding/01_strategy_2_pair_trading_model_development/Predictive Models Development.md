# Strategy 2 — Predictive Models Development
## Comprehensive Technical Report

**Project:** Project 2 — Stock ML  
**Strategy:** Strategy 2 — Pairs Trading  
**Development Scope:** Stock-Level Predictive Model 1 and Pair-Level Predictive Model 2  
**Status:** Model development and validation  
**Evaluation Policy:** Training and validation data are used for model development. The test set remains held out until final evaluation.

---

# 1. Executive Overview

Strategy 2 uses two predictive models operating at different levels:

1. **Predictive Model 1 — Stock-Level Model:** predicts the future adjusted closing price of individual stocks.
2. **Predictive Model 2 — Pair-Level Model:** predicts the future trading return of a selected stock pair.

The two models serve different purposes. Model 1 provides stock-level predictive information, while Model 2 operates on pair-level observations and pair-specific characteristics.

The development process includes:

- Preparing the stock-level and pair-level datasets.
- Defining future targets.
- Selecting approved feature groups.
- Applying chronological data splitting.
- Preventing temporal leakage through target-horizon purging.
- Fitting preprocessing transformations on training data only.
- Comparing candidate algorithms.
- Evaluating prediction accuracy and cross-sectional ranking performance.
- Tuning selected model parameters using validation data.

The test set is not used for algorithm selection or hyperparameter tuning.

---

# 2. Predictive Model 1 — Stock-Level Prediction

## 2.1 Objective

Model 1 predicts the future adjusted closing price of each stock over a 60-trading-session horizon.

The model is designed to estimate:

`Future_Adj_Close_60D`

The prediction is based on approved stock-level numerical features available at the observation date.

## 2.2 Source Dataset

**Source file:**

`data/final_datasets/pairs_trading/pairs_trading_dataset.parquet`

Recorded source dimensions:

| Property | Value |
|---|---:|
| Rows | 279,513 |
| Columns | 487 |
| Target source | `Adj Close` |
| Identifier columns | `Date`, `Original_Symbol` |
| Target horizon | 60 trading sessions |

The source dataset is treated as read-only.

## 2.3 Approved Feature Classification

The approved feature groups are loaded from:

`data/final_datasets/dataset_to_train/strategy_2_pairs_trading/strategy_2_feature_groups.json`

The file contains six approved feature groups and 237 approved feature columns.

The groups are:

1. `STOCK_PRICE_AND_VOLUME`
2. `SECTOR_FEATURES`
3. `MARKET_FEATURES`
4. `CROSS_SECTIONAL_FEATURES`
5. `FRED_FEATURES`
6. `TREASURY_FEATURES`

The feature classification is treated as an already-approved artifact. It is not rebuilt during model training.

The following principles apply:

- Identifiers are not model features.
- The target is not included in the feature matrix.
- Future information is not used as a predictive feature.
- The feature list is loaded from the approved JSON file.
- The original dataset remains unchanged.

## 2.4 Target Construction

The target is constructed independently for each stock.

For stock \(i\), let:

- \(P_{i,t}\) be its adjusted closing price at date \(t\).
- \(H=60\) be the prediction horizon.

The target is:

\[
Y_{i,t}^{(60)} = P_{i,t+60}
\]

In implementation, the future price is obtained by shifting the adjusted closing price by 60 observations within each stock:

```python
training_df["Future_Adj_Close_60D"] = (
    training_df.groupby("Original_Symbol")["Adj Close"].shift(-60)
)
```

The corresponding future date is also recorded:

\[
FutureDate_{i,t}^{(60)} = Date_{i,t+60}
\]

Rows without a valid future price or future date are excluded from the training dataset.

This ensures that the target is aligned with the same stock rather than with the next row in the complete multi-stock panel.

## 2.5 Chronological Splitting and Leakage Prevention

The dataset is divided chronologically rather than randomly.

The original split design uses:

| Dataset | Proportion |
|---|---:|
| Training | 70% |
| Validation | 15% |
| Test | 15% |

The split is based on unique dates.

Because the target uses future prices over 60 trading sessions, observations close to a split boundary must be purged.

For the training set:

\[
FutureDate_{i,t}^{(60)} < ValidationStart
\]

For the validation set:

\[
FutureDate_{i,t}^{(60)} < TestStart
\]

The test observations remain separate and are not used for model selection.

This target-date purging method is important because simply splitting observations by decision date would allow some training targets to extend into the validation period, or validation targets to extend into the test period.

## 2.6 Preprocessing

The model uses numerical features.

The preprocessing workflow includes:

1. Converting feature matrices to `float32`.
2. Fitting the imputation transformation on training data only.
3. Applying the fitted transformation to validation data.
4. Preserving feature names and column ordering.
5. Checking that transformed matrices contain finite values.

The imputation method used in the earlier preparation workflow is:

```python
SimpleImputer(
    strategy="median",
    add_indicator=True,
    keep_empty_features=True
)
```

For each feature \(j\), the median is estimated from training observations:

\[
m_j = Median(X_{train,j})
\]

Missing values are replaced by the corresponding training median:

\[
X'_{i,j} =
\begin{cases}
X_{i,j}, & \text{if observed}\\
m_j, & \text{if missing}
\end{cases}
\]

Missingness indicators are added where applicable.

No imputation statistics are calculated from validation or test observations.

The approved Model 1 workflow also uses training-only scaling when required by the algorithm, with the fitted transformation subsequently applied to validation data.

## 2.7 Model Selection

The selected model from the previous development work was:

**Ridge Regression**

Selected regularization parameter:

\[
\alpha = 3.5
\]

Ridge Regression minimizes:

\[
\min_{\beta_0,\beta}
\left[
\sum_{i=1}^{n}
(y_i-\beta_0-x_i^T\beta)^2
+
\alpha\sum_{j=1}^{p}\beta_j^2
\right]
\]

The regularization term reduces coefficient magnitude and helps control model complexity.

The selected value is documented as the previously approved result. It is not treated as a newly reproduced experiment in this report.

## 2.8 Validation Results

The recorded validation results are:

| Metric | Result |
|---|---:|
| RMSE | 45.864598 |
| MAE | 26.129842 |
| R² | 0.955305 |
| Pearson Correlation | 0.978659 |
| Mean Daily Rank IC | 0.981052 |
| Median Daily Rank IC | 0.980553 |
| Positive Daily IC | 98.0553% |

These results indicate a strong relationship between predicted and observed future adjusted closing prices in the validation data.

The ranking metrics are particularly relevant when predictions are used to compare stocks rather than simply to estimate their absolute future prices.

---

# 3. Predictive Model 2 — Pair-Level Prediction

## 3.1 Objective

Model 2 operates at the pair level rather than the individual-stock level.

Each observation represents a particular pair on a particular date.

The target is:

`Target_Pair_Return_63D`

The prediction horizon is 63 trading sessions.

The model is intended to estimate the future return associated with a pair-level trading opportunity.

## 3.2 Pair-Level Source Dataset

The pair-level input dataset is:

`data/final_datasets/dataset_to_train/pairs_trading_model_input.parquet`

Recorded dimensions:

| Property | Value |
|---|---:|
| Rows | 667,128 |
| Columns | 35 |
| Approved pairs | 532 |
| Unique dates | 1,254 |
| Date range | 2021-12-01 to 2026-11-30 |
| Duplicate Date–Pair_ID records | 0 |

The recorded SHA256 hash is:

`6d118a2ac293e6b17c3c4b3d388a2b594e11cb0d28be89d2cd8323f06de8af73`

The approved pair universe contains:

| Pair Strategy | Number of Pairs | Records |
|---|---:|---:|
| SAME_INDUSTRY | 90 | 112,860 |
| SAME_SECTOR_CROSS_INDUSTRY | 442 | 554,268 |
| **Total** | **532** | **667,128** |

The pair-level dataset preserves the identifiers:

- `Date`
- `Pair_ID`
- `Symbol_A`
- `Symbol_B`

These columns are essential for tracking pair observations and must not be treated as predictive numerical features.

## 3.3 Pair-Level Feature Dataset

The pair-level model uses information from both legs of each pair, together with pair-specific information.

The saved feature dataset is:

`data/final_datasets/dataset_to_train/strategy_2_pairs_trading/strategy_2_pair_features.parquet`

The recorded feature-building checkpoint contains:

- 648,142 rows.
- 509 feature columns.
- 237 stock-level features for Leg A.
- 237 stock-level features for Leg B.
- 35 original pair-level columns.

The stock-level feature groups are reused for both pair legs. This creates a pair-level representation that retains the characteristics of both securities.

The approved feature-group definition is stored in:

`strategy_2_feature_groups.json`

The feature classification is reused rather than reconstructed.

## 3.4 Pair Training Dataset

The saved pair training dataset is:

`data/final_datasets/dataset_to_train/strategy_2_pairs_trading/strategy_2_pair_training_dataset.parquet`

Recorded properties:

| Property | Value |
|---|---:|
| Rows | 50,199 |
| Columns | 510 |
| Recorded feature count | 509 |
| Target | `Target_Pair_Return_63D` |

SHA256:

`0d2588a5f5c9a0fc70cd00096f403d579e280c3eea297a1a4c4cfeeebbc8ecdf`

The difference between the original pair-level input, the feature dataset, and the final training dataset reflects the filtering and target-availability requirements of the training process.

## 3.5 Target and Trading-Direction Considerations

The pair-level target is:

\[
Y_{p,t}^{(63)} = Target\_Pair\_Return\_63D
\]

where \(p\) represents a pair and \(t\) represents its observation date.

The target horizon is 63 trading sessions.

The target's exact construction formula, including the final treatment of hedge-ratio direction and trade-signal orientation, must be transcribed from the approved target-generation implementation. It should not be reconstructed from the target column name alone.

This distinction matters because a pair return must be aligned with the intended trading direction. A sign error in the hedge ratio or trade direction could reverse the economic interpretation of the target.

## 3.6 Pair-Level Chronological Split

The pair training dataset was split chronologically.

A 63-session purge was applied at both split boundaries.

| Split | Rows | Unique Dates | Date Range |
|---|---:|---:|---|
| Training | 26,415 | 580 | 2022-05-20 to 2024-09-11 |
| Validation | 7,290 | 151 | 2024-12-11 to 2025-07-22 |
| Test | 10,817 | 215 | 2025-10-21 to 2026-08-31 |

The 63-session purge prevents training or validation targets from overlapping the following chronological period.

The split checks were reported as passing.

The test set remains held out from model selection and parameter tuning.

## 3.7 Feature Preparation

The pair-level preparation distinguishes between identifiers, target, categorical information, binary information, and numerical features.

The following columns are identifiers:

- `Date`
- `Pair_ID`
- `Symbol_A`
- `Symbol_B`

The target is excluded from the feature matrix:

- `Target_Pair_Return_63D`

The following fields are not treated as ordinary numerical predictive features:

- `Window_Start`
- `Window_End`
- `Pair_Strategy`

The binary field:

`Cointegration_FDR_Significant`

is mapped to numerical values:

\[
True \rightarrow 1
\]

\[
False \rightarrow 0
\]

Its missingness is preserved through a separate missing-value indicator.

The model's training features are prepared without modifying the original source dataset.

## 3.8 Pair Target Diagnostics

The beta-sign inspection reported:

| Beta Category | Count |
|---|---:|
| Negative Beta | 2,099 |
| Zero Beta | 0 |
| Positive Beta | 48,100 |
| Total | 50,199 |

Negative beta observations represent approximately:

\[
\frac{2099}{50199}\times100
\approx 4.18\%
\]

This diagnostic is important because hedge-ratio direction influences the interpretation of pair-level trading returns.

The existence of negative beta observations should not be ignored or silently converted into positive values.

## 3.9 Candidate Algorithms

The pair-level development included comparisons among multiple regression algorithms.

The recorded experiments include:

- Ridge Regression
- Random Forest
- HistGradientBoosting
- XGBoost

CatBoost was not part of the approved candidate set.

The comparison uses validation performance and ranking/trading-oriented metrics.

The persistence baseline is not a model-selection criterion for this project.

## 3.10 Evaluation Metrics

### Root Mean Squared Error

\[
RMSE =
\sqrt{
\frac{1}{n}
\sum_{i=1}^{n}(y_i-\hat{y}_i)^2
}
\]

RMSE penalizes larger prediction errors more heavily.

### Mean Absolute Error

\[
MAE =
\frac{1}{n}
\sum_{i=1}^{n}|y_i-\hat{y}_i|
\]

MAE measures the average absolute prediction error.

### Coefficient of Determination

\[
R^2 =
1-
\frac{\sum_{i=1}^{n}(y_i-\hat{y}_i)^2}
{\sum_{i=1}^{n}(y_i-\bar{y})^2}
\]

A negative validation R² means the model's squared error is greater than the error obtained by predicting the validation target mean.

### Pearson Correlation

\[
r =
\frac{
\sum_i(y_i-\bar{y})(\hat{y}_i-\bar{\hat{y}})
}{
\sqrt{
\sum_i(y_i-\bar{y})^2
\sum_i(\hat{y}_i-\bar{\hat{y}})^2
}
}
\]

Pearson correlation measures linear association between actual and predicted values.

### Daily Rank Information Coefficient

For each date \(t\), the cross-sectional Rank IC is calculated as the Spearman rank correlation between actual and predicted pair returns:

\[
IC_t =
SpearmanCorr(
Rank(y_{p,t}),
Rank(\hat{y}_{p,t})
)
\]

The mean daily Rank IC is:

\[
MeanDailyIC =
\frac{1}{T}\sum_{t=1}^{T}IC_t
\]

The median daily Rank IC is:

\[
MedianDailyIC = Median(IC_1,\ldots,IC_T)
\]

The positive daily IC percentage is:

\[
PositiveIC\% =
\frac{
\#\{t:IC_t>0\}
}{
T
}\times100
\]

These metrics evaluate whether the model can rank pairs correctly across each date.

### Top-10 Return

The mean Top-10 return measures the average realized return among the ten pairs receiving the highest model predictions on each evaluation date, followed by aggregation across dates.

The Top-10 Difference measures the reported return advantage of the selected group relative to its comparison group. Its precise implementation should remain aligned with the evaluation code used in the notebook.

---

# 4. Random Forest Hyperparameter Development

## 4.1 Depth and Leaf-Size Experiments

The Random Forest tuning process included experiments involving tree depth and minimum leaf size.

Recorded results include:

| Configuration | Validation RMSE |
|---|---:|
| Depth 12, Leaf 10 | 0.147744 |
| Depth 12, Leaf 25 | 0.147032 |
| Depth 12, Leaf 50 | 0.147465 |

The best result among these recorded configurations was:

- `max_depth = 12`
- `min_samples_leaf = 25`
- Validation RMSE = `0.147032`

The available experiment log also contains a `Depth_20_Leaf_25` run, but its exact result is not reproduced here because the complete value is not available in the recorded result set.

## 4.2 Maximum-Features Experiment

The next experiment evaluated the Random Forest `max_features` parameter.

The tested values were:

- 0.3
- 0.5
- 0.7
- 1.0

### Validation Results

| max_features | RMSE | MAE | R² | Pearson | Mean Daily Rank IC | Mean Top-10 Return | Mean Top-10 Difference | Training Time (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.3 | 0.149233 | 0.098702 | -0.032388 | 0.136981 | 0.048933 | -0.003034 | -0.005377 | 254.38 |
| 0.5 | **0.148629** | 0.098899 | **-0.024052** | **0.180935** | **0.088967** | **0.016221** | **0.016441** | 420.98 |
| 0.7 | 0.151879 | 0.100797 | -0.069326 | 0.148265 | 0.059540 | -0.004835 | -0.007239 | 583.43 |
| 1.0 | 0.157776 | 0.103677 | -0.153965 | 0.118691 | 0.064073 | 0.015515 | 0.015645 | 820.57 |

### Interpretation

The value:

\[
max\_features = 0.5
\]

produced the strongest overall result among the four tested values.

It achieved:

- Lowest validation RMSE.
- Highest validation R² among the tested settings, although still negative.
- Highest Pearson correlation.
- Highest mean daily Rank IC.
- Highest mean Top-10 return.
- Highest mean Top-10 difference.

The `0.3` configuration was faster, but its ranking and Top-10 return results were weaker.

The `0.7` and `1.0` configurations required more training time and did not improve validation performance.

### Decision

The max-features experiment is considered complete.

The retained Random Forest configuration is:

```python
max_features = 0.5
```

Together with the best recorded depth/leaf configuration, the current leading RF configuration is:

```python
max_depth = 12
min_samples_leaf = 25
max_features = 0.5
```

This is a leading validation configuration, not a declaration that Random Forest has been selected as the final production model.

---

# 5. Additional Model Results

## 5.1 XGBoost

The recorded XGBoost validation result is:

| Metric | Result |
|---|---:|
| RMSE | 0.163717 |
| MAE | 0.109277 |
| R² | -0.242515 |
| Pearson | -0.017167 |
| Training Time | 9.268 seconds |

The negative R² and near-zero negative Pearson correlation indicate weak validation performance in this recorded experiment.

## 5.2 Daily Rank IC Comparison

The recorded multi-model Rank IC comparison includes:

| Model | Mean Daily Rank IC | Median Daily Rank IC | Positive Daily IC |
|---|---:|---:|---:|
| Ridge | 0.063977 | 0.085714 | 56.95% |
| Random Forest | 0.073747 | 0.043783 | 55.63% |

The available result excerpt does not contain the complete remaining model rows. Therefore, the missing values are not reconstructed.

## 5.3 HistGradientBoosting

HistGradientBoosting was included in the model comparison.

Its complete numerical validation table is not reproduced in this report because the exact values are not present in the retained result record.

---

# 6. Current Development Decisions

| Area | Current Decision |
|---|---|
| Model 1 target | `Future_Adj_Close_60D` |
| Model 1 horizon | 60 trading sessions |
| Model 1 approved features | 237 |
| Model 1 selected algorithm in prior development | Ridge Regression |
| Model 1 selected alpha | 3.5 |
| Model 2 target | `Target_Pair_Return_63D` |
| Model 2 horizon | 63 trading sessions |
| Model 2 training rows | 50,199 |
| Model 2 recorded feature count | 509 |
| Model 2 test set | Held out |
| Random Forest max_features | 0.5 |
| Leading recorded RF depth | 12 |
| Leading recorded RF leaf size | 25 |
| CatBoost | Not included |
| Persistence baseline | Not used for model selection |

---

# 7. Methodological Controls

The development process follows these controls:

1. Original source datasets remain read-only.
2. Approved feature groups are loaded from saved JSON artifacts.
3. Identifiers are excluded from predictive feature matrices.
4. Targets are excluded from model inputs.
5. Chronological splitting is used instead of random splitting.
6. Target-horizon purging is applied at split boundaries.
7. Imputation and scaling are fitted on training data only.
8. Validation data are used for model comparison and tuning.
9. Test data remain sealed until final evaluation.
10. Model selection is not based on RMSE alone; ranking metrics and Top-10 return metrics are also considered.
11. The persistence baseline is not used as a selection criterion.
12. Exploratory configurations are distinguished from approved final model decisions.

---

# 8. Items Requiring Exact Source-Code Confirmation

The following details must be copied from the original implementation before this report is considered a fully reproducible technical specification:

1. The complete mathematical expression used to construct `Target_Pair_Return_63D`.
2. The exact sign convention linking beta, pair orientation, and trade direction.
3. The complete preprocessing configuration for every candidate algorithm in Model 2.
4. The complete HistGradientBoosting validation results.
5. The complete daily Rank IC comparison table for all candidate algorithms.
6. The full Random Forest depth/leaf-size experiment table, including the `Depth_20_Leaf_25` result.
7. The exact implementation of `Mean_Top10_Difference`.

These are documentation completeness items, not reasons to repeat completed experiments.

---

# 9. Conclusion

The development work establishes two distinct predictive components for Strategy 2.

Model 1 provides stock-level future-price predictions using 237 approved features and a 60-session target horizon. Its previously selected model is Ridge Regression with `alpha=3.5`, with strong recorded validation metrics.

Model 2 predicts pair-level 63-session returns using a pair-specific training dataset and a chronological split with a 63-session purge. Multiple regression algorithms have been evaluated. Random Forest has undergone additional hyperparameter tuning, with `max_features=0.5` producing the best result among the four tested values.

The development process prioritizes temporal integrity, training-only preprocessing, validation-based model selection, and ranking-oriented evaluation.

The test set remains reserved for the final evaluation stage.
