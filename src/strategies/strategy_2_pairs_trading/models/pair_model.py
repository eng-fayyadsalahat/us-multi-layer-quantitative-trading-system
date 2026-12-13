# =============================================================================
# STRATEGY 2 — PAIR-LEVEL MODEL
# =============================================================================

import time
import numpy as np
import pandas as pd

from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import (
    mean_squared_error,
    mean_absolute_error,
    r2_score,
)


# =============================================================================
# PAIR FEATURE CONFIGURATION
# =============================================================================

PAIR_TARGET_COLUMN = "Target_Pair_Return_63D"

PAIR_IDENTIFIER_COLUMNS = [
    "Date",
    "Pair_ID",
    "Symbol_A",
    "Symbol_B",
]

PAIR_EXCLUDED_FEATURE_COLUMNS = [
    "Window_Start",
    "Window_End",
]

PAIR_CATEGORICAL_FEATURE_COLUMNS = [
    "Pair_Strategy",
]

PAIR_BINARY_FEATURE_COLUMN = "Cointegration_FDR_Significant"

PAIR_BINARY_MISSING_INDICATOR = (
    "Cointegration_FDR_Significant_Missing"
)


def get_pair_numeric_features(
    pair_training_df: pd.DataFrame,
) -> list:
    """Identify approved numeric pair-level features."""

    excluded_columns = (
        PAIR_IDENTIFIER_COLUMNS
        + [PAIR_TARGET_COLUMN]
        + PAIR_EXCLUDED_FEATURE_COLUMNS
        + PAIR_CATEGORICAL_FEATURE_COLUMNS
        + [PAIR_BINARY_FEATURE_COLUMN]
    )

    return [
        column
        for column in pair_training_df.columns
        if (
            column not in excluded_columns
            and pd.api.types.is_numeric_dtype(
                pair_training_df[column]
            )
        )
    ]


# =============================================================================
# PAIR FEATURE PREPARATION
# =============================================================================

def prepare_pair_features(
    df: pd.DataFrame,
    numeric_feature_columns: list,
) -> pd.DataFrame:

    X = df[
        numeric_feature_columns
        + PAIR_CATEGORICAL_FEATURE_COLUMNS
    ].copy()

    for column in PAIR_CATEGORICAL_FEATURE_COLUMNS:
        X[column] = X[column].astype("category")

    X[PAIR_BINARY_MISSING_INDICATOR] = (
        df[PAIR_BINARY_FEATURE_COLUMN]
        .isna()
        .astype("int8")
    )

    X[PAIR_BINARY_FEATURE_COLUMN] = (
        df[PAIR_BINARY_FEATURE_COLUMN]
        .map({True: 1, False: 0})
        .astype("float32")
    )

    return X


# =============================================================================
# CHRONOLOGICAL SPLIT WITH 63-SESSION PURGING
# =============================================================================

def split_pair_data(
    pair_training_df: pd.DataFrame,
    numeric_feature_columns: list,
    purge_sessions: int = 63,
) -> dict:

    unique_dates = np.sort(
        pair_training_df["Date"].unique()
    )

    validation_start_index = int(
        len(unique_dates) * 0.60
    )

    test_start_index = int(
        len(unique_dates) * 0.80
    )

    train_end_index = (
        validation_start_index - purge_sessions
    )

    validation_end_index = (
        test_start_index - purge_sessions
    )

    train_end_date = unique_dates[train_end_index]
    validation_start_date = unique_dates[
        validation_start_index
    ]

    validation_end_date = unique_dates[
        validation_end_index
    ]

    test_start_date = unique_dates[test_start_index]

    train_df = pair_training_df.loc[
        pair_training_df["Date"] < train_end_date
    ].copy()

    validation_df = pair_training_df.loc[
        (pair_training_df["Date"] >= validation_start_date)
        & (pair_training_df["Date"] < validation_end_date)
    ].copy()

    test_df = pair_training_df.loc[
        pair_training_df["Date"] >= test_start_date
    ].copy()

    X_train_raw = prepare_pair_features(
        train_df,
        numeric_feature_columns,
    )

    X_validation_raw = prepare_pair_features(
        validation_df,
        numeric_feature_columns,
    )

    X_test_raw = prepare_pair_features(
        test_df,
        numeric_feature_columns,
    )

    return {
        "train_df": train_df,
        "validation_df": validation_df,
        "test_df": test_df,

        "X_train_raw": X_train_raw,
        "X_validation_raw": X_validation_raw,
        "X_test_raw": X_test_raw,

        "y_train": train_df[PAIR_TARGET_COLUMN].copy(),
        "y_validation": validation_df[PAIR_TARGET_COLUMN].copy(),
        "y_test": test_df[PAIR_TARGET_COLUMN].copy(),

        "dates_train": train_df[
            PAIR_IDENTIFIER_COLUMNS
        ].copy(),

        "dates_validation": validation_df[
            PAIR_IDENTIFIER_COLUMNS
        ].copy(),

        "dates_test": test_df[
            PAIR_IDENTIFIER_COLUMNS
        ].copy(),

        "purged_rows": (
            len(pair_training_df)
            - len(train_df)
            - len(validation_df)
            - len(test_df)
        ),

        "boundaries": {
            "train_end": train_end_date,
            "validation_start": validation_start_date,
            "validation_end": validation_end_date,
            "test_start": test_start_date,
        },
    }


# =============================================================================
# PAIR FEATURE PREPROCESSING
# =============================================================================

def preprocess_pair_features(
    X_train_raw: pd.DataFrame,
    X_validation_raw: pd.DataFrame,
    X_test_raw: pd.DataFrame,
    numeric_feature_columns: list,
) -> dict:

    numeric_input_columns = (
        numeric_feature_columns
        + [PAIR_BINARY_FEATURE_COLUMN]
    )

    numeric_output_columns = (
        numeric_input_columns
        + [PAIR_BINARY_MISSING_INDICATOR]
    )

    # Numeric imputation — fit on training only.
    numeric_imputer = SimpleImputer(
        strategy="median",
        keep_empty_features=True,
    )

    X_train_numeric = numeric_imputer.fit_transform(
        X_train_raw[numeric_input_columns].astype(np.float32)
    )

    X_validation_numeric = numeric_imputer.transform(
        X_validation_raw[numeric_input_columns].astype(np.float32)
    )

    X_test_numeric = numeric_imputer.transform(
        X_test_raw[numeric_input_columns].astype(np.float32)
    )

    # Preserve binary missingness indicators.
    X_train_indicator = X_train_raw[
        [PAIR_BINARY_MISSING_INDICATOR]
    ].to_numpy(dtype=np.float32)

    X_validation_indicator = X_validation_raw[
        [PAIR_BINARY_MISSING_INDICATOR]
    ].to_numpy(dtype=np.float32)

    X_test_indicator = X_test_raw[
        [PAIR_BINARY_MISSING_INDICATOR]
    ].to_numpy(dtype=np.float32)

    X_train_numeric = np.column_stack([
        X_train_numeric,
        X_train_indicator,
    ]).astype(np.float32)

    X_validation_numeric = np.column_stack([
        X_validation_numeric,
        X_validation_indicator,
    ]).astype(np.float32)

    X_test_numeric = np.column_stack([
        X_test_numeric,
        X_test_indicator,
    ]).astype(np.float32)

    # Categorical encoding — fit on training only.
    categorical_encoder = OneHotEncoder(
        handle_unknown="ignore",
        sparse_output=False,
        dtype=np.float32,
    )

    X_train_categorical = (
        categorical_encoder.fit_transform(
            X_train_raw[PAIR_CATEGORICAL_FEATURE_COLUMNS]
        )
    )

    X_validation_categorical = (
        categorical_encoder.transform(
            X_validation_raw[PAIR_CATEGORICAL_FEATURE_COLUMNS]
        )
    )

    X_test_categorical = (
        categorical_encoder.transform(
            X_test_raw[PAIR_CATEGORICAL_FEATURE_COLUMNS]
        )
    )

    categorical_output_columns = (
        categorical_encoder.get_feature_names_out(
            PAIR_CATEGORICAL_FEATURE_COLUMNS
        ).tolist()
    )

    feature_columns = (
        numeric_output_columns
        + categorical_output_columns
    )

    # Assemble final matrices.
    X_train = pd.DataFrame(
        np.column_stack([
            X_train_numeric,
            X_train_categorical,
        ]),
        columns=feature_columns,
        index=X_train_raw.index,
        dtype=np.float32,
    )

    X_validation = pd.DataFrame(
        np.column_stack([
            X_validation_numeric,
            X_validation_categorical,
        ]),
        columns=feature_columns,
        index=X_validation_raw.index,
        dtype=np.float32,
    )

    X_test = pd.DataFrame(
        np.column_stack([
            X_test_numeric,
            X_test_categorical,
        ]),
        columns=feature_columns,
        index=X_test_raw.index,
        dtype=np.float32,
    )

    return {
        "numeric_imputer": numeric_imputer,
        "categorical_encoder": categorical_encoder,

        "feature_columns": feature_columns,

        "X_train": X_train,
        "X_validation": X_validation,
        "X_test": X_test,
    }


# =============================================================================
# RANDOM FOREST MODEL
# =============================================================================

def calculate_pair_regression_metrics(
    actual,
    predicted,
) -> dict:

    return {
        "RMSE": float(
            np.sqrt(
                mean_squared_error(actual, predicted)
            )
        ),
        "MAE": float(
            mean_absolute_error(actual, predicted)
        ),
        "R2": float(
            r2_score(actual, predicted)
        ),
        "Pearson": float(
            np.corrcoef(actual, predicted)[0, 1]
        ),
    }


def train_pair_random_forest(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    X_validation: pd.DataFrame,
    y_validation: pd.Series,
) -> dict:

    model = RandomForestRegressor(
        n_estimators=100,
        max_depth=12,
        min_samples_leaf=25,
        max_features=0.5,
        random_state=42,
        n_jobs=2,
    )

    start_time = time.time()

    model.fit(X_train, y_train)

    training_time = time.time() - start_time

    train_predictions = model.predict(X_train)
    validation_predictions = model.predict(X_validation)

    return {
        "model": model,

        "training_time": training_time,

        "train_predictions": train_predictions,
        "validation_predictions": validation_predictions,

        "train_metrics": calculate_pair_regression_metrics(
            y_train,
            train_predictions,
        ),

        "validation_metrics": calculate_pair_regression_metrics(
            y_validation,
            validation_predictions,
        ),
    }
