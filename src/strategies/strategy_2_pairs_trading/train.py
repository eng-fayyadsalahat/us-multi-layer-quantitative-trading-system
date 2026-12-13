# =============================================================================
# STRATEGY 2 — MODEL TRAINING PIPELINE
# =============================================================================

from .data.data_loader import (
    load_stock_feature_groups,
    load_pair_training_data,
)
from .data.stock_dataset import (
    build_stock_training_dataset,
    get_stock_feature_columns,
)
from .models.stock_model import (
    split_stock_data,
    fit_stock_imputer,
    prepare_stock_model_inputs,
    train_stock_ridge_model,
)
from .models.pair_model import (
    get_pair_numeric_features,
    split_pair_data,
    preprocess_pair_features,
    train_pair_random_forest,
)


# =============================================================================
# MAIN TRAINING FUNCTION
# =============================================================================

def TRAIN_STRATEGY_2():
    """Train both Strategy 2 models and evaluate on validation data only."""

    # -------------------------------------------------------------------------
    # 1. LOAD FEATURE DEFINITIONS AND BUILD TRAINING DATASETS
    # -------------------------------------------------------------------------

    STOCK_FEATURE_GROUPS = load_stock_feature_groups()

    STOCK_FEATURE_COLUMNS = get_stock_feature_columns(
        feature_groups=STOCK_FEATURE_GROUPS
    )

    STOCK_TRAINING_DF = build_stock_training_dataset(
        feature_groups=STOCK_FEATURE_GROUPS
    )

    PAIR_TRAINING_DF = load_pair_training_data()

    PAIR_NUMERIC_FEATURE_COLUMNS = get_pair_numeric_features(
        PAIR_TRAINING_DF
    )

    # -------------------------------------------------------------------------
    # 2. MODEL 1 — STOCK-LEVEL RIDGE REGRESSION
    # -------------------------------------------------------------------------

    STOCK_SPLIT = split_stock_data(
        training_df=STOCK_TRAINING_DF,
        numeric_columns=STOCK_FEATURE_COLUMNS,
    )

    STOCK_IMPUTATION = fit_stock_imputer(
        X_train=STOCK_SPLIT["X_train"],
        X_validation=STOCK_SPLIT["X_validation"],
        X_test=STOCK_SPLIT["X_test"],
    )

    STOCK_INPUTS = prepare_stock_model_inputs(
        X_train_imputed=STOCK_IMPUTATION["X_train_imputed"],
        X_validation_imputed=STOCK_IMPUTATION["X_validation_imputed"],
        X_test_imputed=STOCK_IMPUTATION["X_test_imputed"],
    )

    STOCK_RESULT = train_stock_ridge_model(
        X_train_scaled=STOCK_INPUTS["X_train_scaled"],
        y_train=STOCK_SPLIT["y_train"],
        X_validation_scaled=STOCK_INPUTS["X_validation_scaled"],
        y_validation=STOCK_SPLIT["y_validation"],
        dates_train=STOCK_SPLIT["dates_train"],
        dates_validation=STOCK_SPLIT["dates_validation"],
        alpha=3.5,
    )

    # -------------------------------------------------------------------------
    # 3. MODEL 2 — PAIR-LEVEL RANDOM FOREST
    # -------------------------------------------------------------------------

    PAIR_SPLIT = split_pair_data(
        pair_training_df=PAIR_TRAINING_DF,
        numeric_feature_columns=PAIR_NUMERIC_FEATURE_COLUMNS,
        purge_sessions=63,
    )

    PAIR_PREPROCESSING = preprocess_pair_features(
        X_train_raw=PAIR_SPLIT["X_train_raw"],
        X_validation_raw=PAIR_SPLIT["X_validation_raw"],
        X_test_raw=PAIR_SPLIT["X_test_raw"],
        numeric_feature_columns=PAIR_NUMERIC_FEATURE_COLUMNS,
    )

    PAIR_RESULT = train_pair_random_forest(
        X_train=PAIR_PREPROCESSING["X_train"],
        y_train=PAIR_SPLIT["y_train"],
        X_validation=PAIR_PREPROCESSING["X_validation"],
        y_validation=PAIR_SPLIT["y_validation"],
    )

    # -------------------------------------------------------------------------
    # 4. TRAINING SUMMARY
    # -------------------------------------------------------------------------

    return {
        "stock": {
            "model": STOCK_RESULT["model"],
            "imputer": STOCK_IMPUTATION["imputer"],
            "scaler": STOCK_INPUTS["scaler"],
            "feature_columns": STOCK_FEATURE_COLUMNS,
            "split": STOCK_SPLIT,
            "result": STOCK_RESULT,
        },
        "pair": {
            "model": PAIR_RESULT["model"],
            "numeric_imputer": PAIR_PREPROCESSING["numeric_imputer"],
            "categorical_encoder": PAIR_PREPROCESSING["categorical_encoder"],
            "feature_columns": PAIR_PREPROCESSING["feature_columns"],
            "split": PAIR_SPLIT,
            "result": PAIR_RESULT,
        },
    }


# =============================================================================
# OPTIONAL — SAVE TRAINED MODELS
# =============================================================================
# Saving is intentionally disabled by default.
# To save the fitted models and preprocessing objects, import and call
# SAVE_STRATEGY_2_MODELS from models.model_persistence manually.
#
# from .models.model_persistence import SAVE_STRATEGY_2_MODELS
#
# TRAINING_OUTPUT = TRAIN_STRATEGY_2()
#
# SAVE_RESULT = SAVE_STRATEGY_2_MODELS(
#     STOCK_MODEL=TRAINING_OUTPUT["stock"]["model"],
#     STOCK_IMPUTER=TRAINING_OUTPUT["stock"]["imputer"],
#     STOCK_SCALER=TRAINING_OUTPUT["stock"]["scaler"],
#     STOCK_FEATURE_COLUMNS=TRAINING_OUTPUT["stock"]["feature_columns"],
#     PAIR_MODEL=TRAINING_OUTPUT["pair"]["model"],
#     PAIR_NUMERIC_IMPUTER=TRAINING_OUTPUT["pair"]["numeric_imputer"],
#     PAIR_CATEGORICAL_ENCODER=TRAINING_OUTPUT["pair"]["categorical_encoder"],
#     PAIR_FEATURE_COLUMNS=TRAINING_OUTPUT["pair"]["feature_columns"],
#     OUTPUT_DIR="models/saved",
# )
