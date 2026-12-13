# =============================================================================
# STRATEGY 2 — STOCK DATASET CONSTRUCTION
# =============================================================================

import pandas as pd

from .data_loader import (
    load_stock_feature_groups,
)
from ..config import (
    STOCK_SOURCE_FILE,
    STOCK_IDENTIFIER_COLUMNS,
    STOCK_TARGET_SOURCE,
    STOCK_TARGET_COLUMN,
    STOCK_FUTURE_DATE_COLUMN,
    STOCK_TARGET_HORIZON,
)


# =============================================================================
# STOCK FEATURE CONFIGURATION
# =============================================================================

EXCLUDED_STOCK_FEATURES = [
    "ECON_FRED_BAMLH0A0HYM2_Calendar_Days_Since_Availability",
    "ECON_FRED_BAMLH0A0HYM2_Calendar_Days_Since_Observation",
    "ECON_FRED_BAMLH0A0HYM2_Value",
]


def get_stock_feature_columns(
    feature_groups: dict | None = None,
    exclude_features: list | None = None,
) -> list:
    """
    Return the approved stock feature columns.
    """
    if feature_groups is None:
        feature_groups = load_stock_feature_groups()

    if exclude_features is None:
        exclude_features = EXCLUDED_STOCK_FEATURES

    feature_columns = [
        column
        for columns in feature_groups.values()
        for column in columns
    ]

    return [
        column
        for column in feature_columns
        if column not in exclude_features
    ]


# =============================================================================
# STOCK-LEVEL DATASET
# =============================================================================

def build_stock_training_dataset(
    source_file=STOCK_SOURCE_FILE,
    feature_groups: dict | None = None,
) -> pd.DataFrame:
    """
    Build the stock-level training dataset.

    Target:
        Future adjusted close after 60 trading sessions.

    Target construction is performed independently
    for each stock.
    """

    if feature_groups is None:
        feature_groups = load_stock_feature_groups()

    original_features = [
        column
        for columns in feature_groups.values()
        for column in columns
    ]

    required_columns = list(dict.fromkeys(
        STOCK_IDENTIFIER_COLUMNS
        + [STOCK_TARGET_SOURCE]
        + original_features
    ))

    training_df = pd.read_parquet(
        source_file,
        columns=required_columns,
    )

    # ---------------------------------------------------------
    # Data preparation
    # ---------------------------------------------------------

    training_df["Date"] = pd.to_datetime(
        training_df["Date"]
    )

    training_df = training_df.sort_values(
        ["Original_Symbol", "Date"]
    ).reset_index(drop=True)

    # ---------------------------------------------------------
    # Target construction
    # ---------------------------------------------------------

    grouped_prices = training_df.groupby(
        "Original_Symbol",
        sort=False,
    )

    training_df[STOCK_TARGET_COLUMN] = grouped_prices[
        STOCK_TARGET_SOURCE
    ].shift(-STOCK_TARGET_HORIZON)

    training_df[STOCK_FUTURE_DATE_COLUMN] = grouped_prices[
        "Date"
    ].shift(-STOCK_TARGET_HORIZON)

    # ---------------------------------------------------------
    # Remove unavailable future targets
    # ---------------------------------------------------------

    training_df = training_df.dropna(
        subset=[
            STOCK_TARGET_COLUMN,
            STOCK_FUTURE_DATE_COLUMN,
        ]
    ).copy()

    training_df = training_df.sort_values(
        ["Date", "Original_Symbol"]
    ).reset_index(drop=True)

    return training_df