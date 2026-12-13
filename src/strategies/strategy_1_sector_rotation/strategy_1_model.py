"""Target preparation, leakage-safe preprocessing, XGBoost training, and prediction."""

import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from xgboost import XGBRegressor

from strategy_1_config import XGB_PARAMS
from strategy_1_data import ID_COLUMNS


def prepare_target_splits(
    datasets,
    target_column,
    numeric_columns,
    boolean_columns,
    categorical_columns,
    id_columns=ID_COLUMNS,
):
    """Prepare X, y, and row identifiers independently for each split."""
    prepared = {}
    feature_columns = numeric_columns + boolean_columns + categorical_columns

    for split_name, split_df in datasets.items():
        valid_df = split_df.loc[split_df[target_column].notna()].copy()

        for column in boolean_columns:
            valid_df[column] = (
                valid_df[column].map({True: 1, False: 0}).astype("Int8")
            )

        prepared[split_name] = {
            "X": valid_df[feature_columns].copy(),
            "y": valid_df[target_column].copy(),
            "dates": valid_df[id_columns].copy(),
        }
    return prepared


def build_preprocessor(numeric_columns, boolean_columns, categorical_columns):
    numeric_features = numeric_columns + boolean_columns

    numeric_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="mean")),
    ])
    categorical_pipeline = Pipeline([
        ("encoder", OneHotEncoder(
            handle_unknown="ignore",
            sparse_output=False,
            dtype=np.float32,
        )),
    ])

    return ColumnTransformer(
        transformers=[
            ("numeric", numeric_pipeline, numeric_features),
            ("categorical", categorical_pipeline, categorical_columns),
        ],
        remainder="drop",
        sparse_threshold=0.0,
        verbose_feature_names_out=False,
    )


def _cast_numeric_inputs(X, numeric_columns, boolean_columns):
    X = X.copy()
    for column in numeric_columns + boolean_columns:
        X[column] = X[column].astype(np.float32)
    return X


def fit_transform_target_data(
    prepared_data, numeric_columns, boolean_columns, categorical_columns
):
    """Fit preprocessing on train only; transform validation/test without refitting."""
    preprocessor = build_preprocessor(
        numeric_columns, boolean_columns, categorical_columns
    )

    X_train = _cast_numeric_inputs(
        prepared_data["train"]["X"], numeric_columns, boolean_columns
    )
    X_train_transformed = preprocessor.fit_transform(X_train)

    transformed = {
        "train": {
            "X": X_train_transformed,
            "y": prepared_data["train"]["y"].to_numpy(dtype=np.float32),
            "dates": prepared_data["train"]["dates"].copy(),
        }
    }

    for split_name in ("validation", "test"):
        X_split = _cast_numeric_inputs(
            prepared_data[split_name]["X"], numeric_columns, boolean_columns
        )
        transformed[split_name] = {
            "X": preprocessor.transform(X_split),
            "y": prepared_data[split_name]["y"].to_numpy(dtype=np.float32),
            "dates": prepared_data[split_name]["dates"].copy(),
        }

    return {
        "preprocessor": preprocessor,
        "datasets": transformed,
        "feature_names": preprocessor.get_feature_names_out(),
    }


def train_xgboost_model(X_train, y_train, params, random_state=42):
    model = XGBRegressor(
        **params,
        objective="reg:squarederror",
        eval_metric="rmse",
        random_state=random_state,
        n_jobs=2,
        tree_method="hist",
    )
    model.fit(X_train, y_train)
    return model


def train_horizon_models(processed_data, model_params=XGB_PARAMS):
    """Train one model per horizon."""
    models = {}
    for horizon, data in processed_data.items():
        if horizon not in model_params:
            raise KeyError(f"No XGBoost parameters configured for {horizon}.")
        models[horizon] = train_xgboost_model(
            X_train=data["datasets"]["train"]["X"],
            y_train=data["datasets"]["train"]["y"],
            params=model_params[horizon],
        )
    return models


def generate_stock_predictions(
    model, X, dates, metadata, prediction_column
):
    predictions = pd.DataFrame({
        "Date": pd.to_datetime(dates["Date"]).to_numpy(),
        "Original_Symbol": dates["Original_Symbol"].to_numpy(),
        prediction_column: model.predict(X),
    })

    metadata = metadata[["Date", "Original_Symbol", "Sector"]].copy()
    metadata["Date"] = pd.to_datetime(metadata["Date"])

    return predictions.merge(
        metadata.drop_duplicates(["Date", "Original_Symbol"]),
        on=["Date", "Original_Symbol"],
        how="left",
        validate="one_to_one",
    )


def generate_horizon_predictions(
    models, processed_data, original_data, prediction_set="validation"
):
    predictions = {}
    metadata = original_data[["Date", "Original_Symbol", "Sector"]].copy()
    metadata["Date"] = pd.to_datetime(metadata["Date"])
    metadata = metadata.drop_duplicates(["Date", "Original_Symbol"])

    for horizon, model in models.items():
        selected_data = processed_data[horizon]["datasets"][prediction_set]
        predictions[horizon] = generate_stock_predictions(
            model=model,
            X=selected_data["X"],
            dates=selected_data["dates"],
            metadata=metadata,
            prediction_column=f"Predicted_Attractiveness_{horizon}",
        )
    return predictions
