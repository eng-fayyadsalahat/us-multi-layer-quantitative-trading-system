# Model Development

## 1. Stage Objective

The objective of this stage was to evaluate different machine learning algorithms and identify the most suitable model for predicting stock attractiveness over two independent investment horizons:

- **21D:** Shorter-term stock attractiveness.
- **63D:** Longer-term stock attractiveness.

The primary goal was not simply to minimize prediction errors, but to identify stocks with stronger relative attractiveness within the investment universe. Therefore, Rank IC was considered an important evaluation metric alongside traditional regression metrics.

## 2. Algorithms Evaluated

Several algorithms were tested to compare their ability to learn from the engineered features and generalize to unseen validation periods.

- **Baseline Model:** Established a reference point for evaluating whether machine learning models provided meaningful improvements.
- **Ridge Regression:** Tested as a regularized linear approach. Its validation performance indicated limited ability to capture the relationships in the dataset.
- **Decision Tree:** Evaluated as a non-linear model. It demonstrated severe overfitting, achieving strong training results without comparable validation performance.
- **Random Forest:** Tested with both constrained and default configurations. Despite strong training performance in some experiments, its validation results did not demonstrate reliable generalization.
- **HistGradientBoosting:** Evaluated as a gradient-boosting alternative, but its validation performance and ranking results were not competitive.
- **CatBoost:** Tested as another boosting approach. Although it produced strong training results, the substantial deterioration in validation performance indicated overfitting.
- **XGBoost:** Evaluated through multiple configurations and versions. It demonstrated more promising validation ranking behavior and became the preferred algorithm for further development.

## 3. Comparative Evaluation

The experiments revealed important differences between the algorithms.

Linear models showed limited predictive capability, suggesting that the relationships between the features and stock attractiveness were not adequately represented by a simple linear approach.

Decision Tree and Random Forest experiments highlighted the risk of overfitting. Their training performance was considerably stronger than their validation performance.

HistGradientBoosting and CatBoost did not provide sufficiently consistent validation results. In particular, CatBoost's strong training ranking performance did not translate into reliable validation ranking performance.

XGBoost provided the most promising overall direction for the intended ranking task. Its validation Rank IC results were more encouraging, making it the preferred candidate for additional optimization.

The comparison was based on validation behavior rather than training performance alone.

## 4. XGBoost Development and Tuning

After selecting XGBoost for further development, additional experiments were conducted to improve its ranking performance.

Different configurations were tested by varying the main model parameters, including:

- Number of estimators.
- Learning rate.
- Maximum tree depth.
- Minimum child weight.
- Subsampling and column sampling.
- L1 and L2 regularization.
- Gamma.

A separate tuning process was conducted for each prediction horizon because the two targets represent different investment periods and do not necessarily require identical model configurations.

Random search experiments were conducted independently for 21D and 63D, with early stopping used during training.

The configurations were evaluated primarily using daily Rank IC across the validation period.

## 5. Selected Configurations

The tuning experiments identified different leading configurations for the two horizons.

**21D Model**

The leading configuration was Trial 10. It produced the strongest mean validation Rank IC among the tested trials, although its daily ranking performance was not consistently positive.

This indicates that the shorter-term prediction task remains more challenging and less stable.

**63D Model**

The leading configuration was Trial 05. It demonstrated stronger and more consistent validation ranking performance than the other tested configurations.

Its validation results were particularly encouraging, although the unusually consistent positive daily Rank IC requires an additional verification before final acceptance.

The two horizons will therefore retain independent XGBoost configurations rather than sharing one set of parameters.

## 6. Model Selection Decision

XGBoost was selected because it provided the most promising validation ranking behavior among the evaluated algorithms.

The decision was based on:

- Better suitability for the stock-ranking objective.
- More encouraging validation Rank IC results.
- Greater potential for further optimization through hyperparameter tuning.
- The ability to maintain independent configurations for different prediction horizons.

The selection does not imply that the model has solved the prediction problem completely. Traditional regression metrics remained close to the baseline, reinforcing the importance of evaluating the model according to its intended ranking application.

## 7. Important Considerations

Several considerations remain important before moving to final model deployment:

- The 21D model's ranking consistency requires further improvement.
- The unusually strong 63D validation Rank IC must be verified for correct daily alignment and calculation.
- Early stopping frequently selected very small iteration counts. The recorded best iterations must be interpreted correctly when preparing the final models.
- Early stopping was based on validation RMSE, while configurations were compared primarily using Rank IC. This difference should be considered in subsequent model development.
- Validation data has been used for model selection and tuning. Consequently, the independent test period must remain untouched for final evaluation.

## 8. Stage Outcome

This stage established XGBoost as the selected algorithm for Strategy 1, following comparative evaluation of multiple machine learning approaches.

Two independent model configurations were identified:

- XGBoost 21D.
- XGBoost 63D.

The stage established the algorithm selection and tuning direction. Final model serialization, preprocessing artifact preservation, and independent test evaluation remain subsequent steps.

**Status: Algorithm Selected — Horizon-Specific Hyperparameter Configurations Identified.**
