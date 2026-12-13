# Strategy 2 — Predictive Models Development
## Executive Summary

### 1. Development Objective

Strategy 2 uses two predictive models:

- **Model 1 — Stock-Level Prediction:** predicts the future adjusted closing price of individual stocks over 60 trading sessions.
- **Model 2 — Pair-Level Prediction:** predicts future pair trading returns over 63 trading sessions.

Both models are developed using historical information, approved feature sets, chronological validation, and leakage-prevention procedures.

### 2. Model 1 — Stock-Level Prediction

| Component | Description |
|---|---|
| Source | `pairs_trading_dataset.parquet` |
| Source dimensions | 279,513 × 487 |
| Approved feature groups | 6 |
| Approved features | 237 |
| Target | `Future_Adj_Close_60D` |
| Target source | `Adj Close` |
| Prediction horizon | 60 trading sessions |
| Previously selected algorithm | Ridge Regression |
| Previously selected alpha | 3.5 |

The target is constructed by shifting `Adj Close` forward by 60 observations independently for each stock.

The previously recorded validation results were:

| Metric | Result |
|---|---:|
| RMSE | 45.864598 |
| MAE | 26.129842 |
| R² | 0.955305 |
| Pearson | 0.978659 |
| Mean Daily Rank IC | 0.981052 |
| Median Daily Rank IC | 0.980553 |
| Positive Daily IC | 98.0553% |

### 3. Model 2 — Pair-Level Prediction

| Component | Description |
|---|---|
| Pair input | `pairs_trading_model_input.parquet` |
| Original pair records | 667,128 |
| Approved pairs | 532 |
| Original columns | 35 |
| Pair training dataset | `strategy_2_pair_training_dataset.parquet` |
| Training dataset rows | 50,199 |
| Training dataset columns | 510 |
| Recorded feature count | 509 |
| Target | `Target_Pair_Return_63D` |
| Prediction horizon | 63 trading sessions |

The pair universe contains:

- 90 same-industry pairs.
- 442 same-sector, cross-industry pairs.

The pair-level model incorporates stock features from both legs and pair-specific information.

### 4. Chronological Data Splitting

A chronological split was applied with a 63-session purge at both boundaries.

| Split | Rows | Dates |
|---|---:|---:|
| Training | 26,415 | 580 |
| Validation | 7,290 | 151 |
| Test | 10,817 | 215 |

The test set remains held out.

### 5. Model 2 Algorithm Experiments

The candidate algorithms included:

- Ridge Regression
- Random Forest
- HistGradientBoosting
- XGBoost

CatBoost was not included in the approved candidate set.

The evaluation included RMSE, MAE, R², Pearson correlation, daily Rank IC, and Top-10 return metrics.

### 6. Random Forest Tuning

The depth and leaf-size experiments identified the following leading configuration:

```python
max_depth = 12
min_samples_leaf = 25
```

The subsequent `max_features` experiment produced:

| max_features | Validation RMSE | Mean Daily Rank IC | Mean Top-10 Return |
|---:|---:|---:|---:|
| 0.3 | 0.149233 | 0.048933 | -0.003034 |
| 0.5 | **0.148629** | **0.088967** | **0.016221** |
| 0.7 | 0.151879 | 0.059540 | -0.004835 |
| 1.0 | 0.157776 | 0.064073 | 0.015515 |

The value `0.5` achieved the best overall validation results among the tested settings.

The leading recorded Random Forest configuration is therefore:

```python
max_depth = 12
min_samples_leaf = 25
max_features = 0.5
```

This is the leading tuned configuration, not yet a final production-model selection.

### 7. Important Methodological Controls

- Source datasets remain unchanged.
- Approved features are loaded from saved classification artifacts.
- Identifiers and targets are excluded from model inputs.
- Data are split chronologically.
- Target-horizon purging prevents temporal leakage.
- Imputation and scaling are fitted on training data only.
- Validation is used for model comparison and tuning.
- The test set remains sealed.
- The persistence baseline is not used as a model-selection criterion.

### 8. Development Status

Model 1 has a previously recorded Ridge Regression result with `alpha=3.5`.

Model 2 has undergone multi-algorithm comparison and Random Forest hyperparameter tuning. The `max_features=0.5` configuration is the leading result from the latest experiment.

The next development stage is to consolidate the model comparisons, complete the documented target and trading-direction formulas, and establish the final model-selection decisions before final test evaluation.
