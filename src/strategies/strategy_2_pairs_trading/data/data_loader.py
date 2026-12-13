# =============================================================================
# STRATEGY 2 — DATA LOADER
# =============================================================================

import json
from pathlib import Path

import pandas as pd

from ..config import (
    STOCK_SOURCE_FILE,
    STOCK_FEATURE_GROUPS_FILE,
    PAIR_DATASET_FILE,
    PAIR_FEATURE_GROUPS_FILE,
)


# =============================================================================
# INTERNAL HELPERS
# =============================================================================

def _validate_file(file_path: Path) -> Path:
    file_path = Path(file_path)

    if not file_path.is_file():
        raise FileNotFoundError(
            f"Required data file not found: {file_path}"
        )

    return file_path


def _load_feature_groups(file_path: Path) -> dict:
    file_path = _validate_file(file_path)

    with file_path.open("r", encoding="utf-8") as file:
        feature_groups = json.load(file)

    if not isinstance(feature_groups, dict):
        raise ValueError(
            f"Feature groups must be a dictionary: {file_path}"
        )

    return feature_groups


# =============================================================================
# STOCK-LEVEL DATA
# =============================================================================

def load_stock_feature_groups(
    file_path: Path = STOCK_FEATURE_GROUPS_FILE,
) -> dict:
    """
    Load approved stock-level feature groups.
    """
    return _load_feature_groups(file_path)


def load_stock_feature_columns(
    feature_groups: dict | None = None,
) -> list:
    """
    Return a flattened list of stock-level feature columns.
    """
    if feature_groups is None:
        feature_groups = load_stock_feature_groups()

    return [
        column
        for columns in feature_groups.values()
        for column in columns
    ]


def load_stock_source(
    columns: list | None = None,
    file_path: Path = STOCK_SOURCE_FILE,
) -> pd.DataFrame:
    """
    Load selected columns from the stock-level source dataset.
    """
    file_path = _validate_file(file_path)

    return pd.read_parquet(
        file_path,
        columns=columns,
    )


# =============================================================================
# PAIR-LEVEL DATA
# =============================================================================

def load_pair_feature_groups(
    file_path: Path = PAIR_FEATURE_GROUPS_FILE,
) -> dict:
    """
    Load approved pair-level feature groups.
    """
    return _load_feature_groups(file_path)


def load_pair_training_data(
    file_path: Path = PAIR_DATASET_FILE,
) -> pd.DataFrame:
    """
    Load the pair-level training dataset.
    """
    file_path = _validate_file(file_path)

    return pd.read_parquet(file_path)


# =============================================================================
# COMPLETE DATA LOADING
# =============================================================================

def load_strategy_2_data() -> dict:
    """
    Load the primary datasets and feature definitions
    required by Strategy 2.
    """
    stock_groups = load_stock_feature_groups()
    pair_groups = load_pair_feature_groups()

    return {
        "stock_feature_groups": stock_groups,
        "stock_feature_columns": load_stock_feature_columns(
            stock_groups
        ),
        "pair_feature_groups": pair_groups,
        "pair_training_df": load_pair_training_data(),
    }