"""Data loading, feature selection, merging, and chronological splitting."""

from pathlib import Path

import pandas as pd

from strategy_1_config import FEATURES_PATH, TARGETS_PATH

ID_COLUMNS = ["Date", "Original_Symbol"]
TARGET_COLUMNS = [
    "Target_Stock_Attractiveness_21D",
    "Target_Stock_Attractiveness_63D",
]

ETF_TICKERS = [
    "DIA", "IWM", "QQQ", "SPY",
    "XLB", "XLC", "XLE", "XLF", "XLI",
    "XLK", "XLP", "XLRE", "XLU", "XLV", "XLY",
]

RAW_MARKET_SUFFIXES = {
    "Open", "High", "Low", "Close", "Adj_Close",
    "Volume", "Capital_Gains", "Dividends", "Stock_Splits",
}

TREASURY_METADATA_COLUMNS = {
    "ECON_TREASURY_Publication_Date",
    "ECON_TREASURY_Following_Business_Day",
    "ECON_TREASURY_Available_From_Date",
    "ECON_TREASURY_Calendar_Days_Since_Availability",
    "ECON_TREASURY_Trading_Sessions_Since_Availability",
}

BOOLEAN_COLUMNS = [
    "Sector_Top3_Leader",
    "Sector_Consecutive_Top3",
]
CATEGORICAL_COLUMNS = ["Sector", "Industry"]


def load_datasets(features_path=FEATURES_PATH, targets_path=TARGETS_PATH):
    """Load the approved feature and target Parquet datasets."""
    features_path = Path(features_path)
    targets_path = Path(targets_path)

    if not features_path.is_file():
        raise FileNotFoundError(f"Features file not found: {features_path}")
    if not targets_path.is_file():
        raise FileNotFoundError(f"Targets file not found: {targets_path}")

    features = pd.read_parquet(features_path)
    targets = pd.read_parquet(targets_path)

    required_features = set(ID_COLUMNS + CATEGORICAL_COLUMNS)
    required_targets = set(ID_COLUMNS + TARGET_COLUMNS)

    missing_features = required_features - set(features.columns)
    missing_targets = required_targets - set(targets.columns)
    if missing_features:
        raise ValueError(f"Missing feature dataset columns: {sorted(missing_features)}")
    if missing_targets:
        raise ValueError(f"Missing target dataset columns: {sorted(missing_targets)}")

    features["Date"] = pd.to_datetime(features["Date"])
    targets["Date"] = pd.to_datetime(targets["Date"])
    return features, targets


def identify_feature_groups(features_df):
    """Identify numeric, boolean, and categorical model input columns."""
    candidate_columns = []

    for column in features_df.columns:
        if (
            column.startswith("ECON_FRED_")
            and column.endswith("_Value")
            and not column.startswith("ECON_FRED_USREC_")
        ):
            candidate_columns.append(column)
        elif (
            column.startswith("ECON_TREASURY_")
            and column not in TREASURY_METADATA_COLUMNS
        ):
            candidate_columns.append(column)
        elif column.startswith("Market_"):
            candidate_columns.append(column)
        elif (
            column.startswith("Return_")
            or "_CS_Rank" in column
            or "_CS_ZScore" in column
        ):
            candidate_columns.append(column)
        elif column.startswith(tuple(f"{ticker}_" for ticker in ETF_TICKERS)):
            suffix = column.split("_", 1)[1]
            if suffix not in RAW_MARKET_SUFFIXES:
                candidate_columns.append(column)
        elif column.startswith("Sector_"):
            candidate_columns.append(column)

    # Preserve source order while removing any accidental duplicates.
    candidate_columns = list(dict.fromkeys(candidate_columns))

    numeric_columns = [
        column for column in candidate_columns
        if column not in BOOLEAN_COLUMNS
        and pd.api.types.is_numeric_dtype(features_df[column])
    ]

    missing_boolean = set(BOOLEAN_COLUMNS) - set(features_df.columns)
    missing_categorical = set(CATEGORICAL_COLUMNS) - set(features_df.columns)
    if missing_boolean or missing_categorical:
        raise ValueError(
            "Required feature columns missing. "
            f"Boolean: {sorted(missing_boolean)}; "
            f"categorical: {sorted(missing_categorical)}"
        )

    feature_columns = numeric_columns + BOOLEAN_COLUMNS + CATEGORICAL_COLUMNS
    return {
        "candidate_columns": candidate_columns,
        "numeric": numeric_columns,
        "boolean": BOOLEAN_COLUMNS.copy(),
        "categorical": CATEGORICAL_COLUMNS.copy(),
        "all": feature_columns,
    }


def merge_features_targets(features_df, targets_df):
    """Merge features and targets with one-to-one Date/Symbol validation."""
    merged = features_df.merge(
        targets_df[ID_COLUMNS + TARGET_COLUMNS],
        on=ID_COLUMNS,
        how="inner",
        validate="one_to_one",
    )
    merged["Date"] = pd.to_datetime(merged["Date"])
    return merged


def create_chronological_splits(
    df, date_column="Date", train_ratio=0.70, validation_ratio=0.15
):
    """Create ordered date splits without shuffling observations."""
    if not 0 < train_ratio < 1:
        raise ValueError("train_ratio must be between 0 and 1.")
    if not 0 < validation_ratio < 1:
        raise ValueError("validation_ratio must be between 0 and 1.")
    if train_ratio + validation_ratio >= 1:
        raise ValueError("train_ratio + validation_ratio must be below 1.")

    dates = pd.DatetimeIndex(
        pd.to_datetime(df[date_column].dropna().unique())
    ).sort_values()

    train_end = int(len(dates) * train_ratio)
    validation_end = int(len(dates) * (train_ratio + validation_ratio))

    return {
        "train_dates": dates[:train_end],
        "validation_dates": dates[train_end:validation_end],
        "test_dates": dates[validation_end:],
    }


def apply_purged_splits(df, split_dates, target_horizon, date_column="Date"):
    """Remove the horizon-length boundary buffer from train and validation."""
    if target_horizon <= 0:
        raise ValueError("target_horizon must be positive.")

    train_dates = split_dates["train_dates"][:-target_horizon]
    validation_dates = split_dates["validation_dates"][:-target_horizon]
    test_dates = split_dates["test_dates"]

    return {
        "train": df[df[date_column].isin(train_dates)].copy(),
        "validation": df[df[date_column].isin(validation_dates)].copy(),
        "test": df[df[date_column].isin(test_dates)].copy(),
    }
