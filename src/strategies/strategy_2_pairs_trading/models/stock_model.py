# =============================================================================
# STRATEGY 2 — STOCK-LEVEL MODEL
# =============================================================================

import numpy as np
import pandas as pd

from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from sklearn.metrics import (
    mean_squared_error,
    mean_absolute_error,
    r2_score,
)


# =============================================================================
# CHRONOLOGICAL DATA SPLIT WITH TARGET-DATE PURGING
# =============================================================================

def split_stock_data(
    training_df: pd.DataFrame,
    numeric_columns: list,
    target_column: str = "Future_Adj_Close_60D",
    future_date_column: str = "Future_Date_60D",
    validation_fraction: float = 0.70,
    test_fraction: float = 0.85,
) -> dict:

    unique_dates = np.sort(
        training_df["Date"].unique()
    )

    validation_start_index = int(
        len(unique_dates) * validation_fraction
    )

    test_start_index = int(
        len(unique_dates) * test_fraction
    )

    validation_start_date = unique_dates[
        validation_start_index
    ]

    test_start_date = unique_dates[
        test_start_index
    ]

    train_mask = (
        (training_df["Date"] < validation_start_date)
        & (
            training_df[future_date_column]
            < validation_start_date
        )
    )

    validation_mask = (
        (training_df["Date"] >= validation_start_date)
        & (training_df["Date"] < test_start_date)
        & (
            training_df[future_date_column]
            < test_start_date
        )
    )

    test_mask = (
        training_df["Date"] >= test_start_date
    )

    train_df = training_df.loc[train_mask].copy()
    validation_df = training_df.loc[validation_mask].copy()
    test_df = training_df.loc[test_mask].copy()

    identifiers = ["Date", "Original_Symbol"]

    return {
        "train_df": train_df,
        "validation_df": validation_df,
        "test_df": test_df,

        "X_train": train_df[numeric_columns].copy(),
        "X_validation": validation_df[numeric_columns].copy(),
        "X_test": test_df[numeric_columns].copy(),

        "y_train": train_df[target_column].copy(),
        "y_validation": validation_df[target_column].copy(),
        "y_test": test_df[target_column].copy(),

        "dates_train": train_df[identifiers].copy(),
        "dates_validation": validation_df[identifiers].copy(),
        "dates_test": test_df[identifiers].copy(),

        "validation_start_date": validation_start_date,
        "test_start_date": test_start_date,
    }


# =============================================================================
# TRAINING-ONLY IMPUTATION
# =============================================================================

def fit_stock_imputer(
    X_train: pd.DataFrame,
    X_validation: pd.DataFrame,
    X_test: pd.DataFrame,
) -> dict:

    imputer = SimpleImputer(
        strategy="median",
        keep_empty_features=True,
    )

    X_train_imputed = imputer.fit_transform(
        X_train.astype(np.float32)
    ).astype(np.float32)

    X_validation_imputed = imputer.transform(
        X_validation.astype(np.float32)
    ).astype(np.float32)

    X_test_imputed = imputer.transform(
        X_test.astype(np.float32)
    ).astype(np.float32)

    return {
        "imputer": imputer,
        "X_train_imputed": X_train_imputed,
        "X_validation_imputed": X_validation_imputed,
        "X_test_imputed": X_test_imputed,
    }


# =============================================================================
# SCALED AND UNSCALED MODEL INPUTS
# =============================================================================

def prepare_stock_model_inputs(
    X_train_imputed: np.ndarray,
    X_validation_imputed: np.ndarray,
    X_test_imputed: np.ndarray,
) -> dict:

    scaler = StandardScaler()

    X_train_scaled = scaler.fit_transform(
        X_train_imputed
    ).astype(np.float32)

    X_validation_scaled = scaler.transform(
        X_validation_imputed
    ).astype(np.float32)

    X_test_scaled = scaler.transform(
        X_test_imputed
    ).astype(np.float32)

    return {
        "scaler": scaler,

        "X_train_scaled": X_train_scaled,
        "X_validation_scaled": X_validation_scaled,
        "X_test_scaled": X_test_scaled,

        # Unscaled matrices for tree-based algorithms.
        "X_train_tree": X_train_imputed,
        "X_validation_tree": X_validation_imputed,
        "X_test_tree": X_test_imputed,
    }


# =============================================================================
# REGRESSION PERFORMANCE METRICS
# =============================================================================

def calculate_regression_metrics(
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


# =============================================================================
# DAILY RANK IC
# =============================================================================

def calculate_daily_rank_ic(
    identifiers_df: pd.DataFrame,
    actual,
    predicted,
) -> dict:

    daily_df = identifiers_df[["Date"]].copy()

    daily_df["Actual"] = np.asarray(actual)
    daily_df["Predicted"] = np.asarray(predicted)

    daily_df["Actual_Rank"] = (
        daily_df.groupby("Date")["Actual"]
        .rank(method="average")
    )

    daily_df["Predicted_Rank"] = (
        daily_df.groupby("Date")["Predicted"]
        .rank(method="average")
    )

    daily_ic = (
        daily_df.groupby("Date")
        .apply(
            lambda group: group["Actual_Rank"].corr(
                group["Predicted_Rank"]
            ),
            include_groups=False,
        )
        .dropna()
    )

    return {
        "Mean_Daily_Rank_IC": float(daily_ic.mean()),
        "Median_Daily_Rank_IC": float(daily_ic.median()),
        "Positive_Daily_IC_Pct": float(
            (daily_ic > 0).mean() * 100
        ),
        "Valid_Days": int(len(daily_ic)),
    }


# =============================================================================
# RIDGE REGRESSION
# =============================================================================

def train_stock_ridge_model(
    X_train_scaled: np.ndarray,
    y_train: pd.Series,
    X_validation_scaled: np.ndarray,
    y_validation: pd.Series,
    dates_train: pd.DataFrame,
    dates_validation: pd.DataFrame,
    alpha: float = 3.5,
) -> dict:

    model = Ridge(alpha=alpha)

    model.fit(
        X_train_scaled,
        y_train,
    )

    train_predictions = model.predict(
        X_train_scaled
    )

    validation_predictions = model.predict(
        X_validation_scaled
    )

    return {
        "model": model,

        "train_predictions": train_predictions,
        "validation_predictions": validation_predictions,

        "train_metrics": calculate_regression_metrics(
            y_train,
            train_predictions,
        ),

        "validation_metrics": calculate_regression_metrics(
            y_validation,
            validation_predictions,
        ),

        "train_rank_ic": calculate_daily_rank_ic(
            dates_train,
            y_train,
            train_predictions,
        ),

        "validation_rank_ic": calculate_daily_rank_ic(
            dates_validation,
            y_validation,
            validation_predictions,
        ),
    }