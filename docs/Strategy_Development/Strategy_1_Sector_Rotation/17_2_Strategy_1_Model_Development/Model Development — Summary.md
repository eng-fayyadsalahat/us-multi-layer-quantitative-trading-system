# Model Development — Summary

## Objective
Evaluate multiple machine learning algorithms to predict stock attractiveness over two independent horizons: 21D and 63D, with emphasis on stock-ranking performance.

## Algorithms Evaluated
The following algorithms were tested:

- Ridge Regression
- Decision Tree
- Random Forest
- HistGradientBoosting
- CatBoost
- XGBoost

The experiments revealed limited generalization in linear and tree-based alternatives, while Random Forest, HistGradientBoosting, and CatBoost showed varying degrees of weak validation performance or overfitting.

## Model Selection
XGBoost was selected because it demonstrated the most promising validation ranking performance among the evaluated algorithms, making it the strongest candidate for the stock-selection objective.

## Hyperparameter Tuning
Independent tuning experiments were conducted for each horizon using random search and early stopping.

The selected configurations were:

- **21D:** Trial 10.
- **63D:** Trial 05.

Separate configurations were retained because the two prediction horizons exhibited different performance characteristics.

## Outcome
XGBoost was adopted as the selected algorithm for Strategy 1, with independent configurations for 21D and 63D.

The final independent test evaluation and model artifact preparation remain subsequent steps.

**Status: Model Selection and Hyperparameter Tuning Completed.**
