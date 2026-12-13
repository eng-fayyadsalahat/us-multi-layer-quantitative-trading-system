# =============================================================================
# STRATEGY 2 — PREDICTION GENERATION AND INTEGRATION
# =============================================================================

import numpy as np
import pandas as pd


# =============================================================================
# STOCK-LEVEL PREDICTIONS
# =============================================================================

def generate_stock_predictions(
    identifiers_df: pd.DataFrame,
    predictions,
    prediction_column: str = "Predicted_Future_Adj_Close_60D",
) -> pd.DataFrame:
    """
    Build a stock-level prediction dataset.
    """

    required_columns = ["Date", "Original_Symbol"]

    if not isinstance(identifiers_df, pd.DataFrame):
        raise TypeError("identifiers_df must be a pandas DataFrame.")

    if not all(
        column in identifiers_df.columns
        for column in required_columns
    ):
        raise ValueError("Required identifier columns are missing.")

    predictions = np.asarray(predictions).reshape(-1)

    if len(identifiers_df) != len(predictions):
        raise ValueError(
            "Identifiers and predictions have different lengths."
        )

    if not np.isfinite(predictions).all():
        raise ValueError(
            "Predictions contain NaN or infinite values."
        )

    stock_predictions_df = identifiers_df[
        required_columns
    ].copy().reset_index(drop=True)

    stock_predictions_df[prediction_column] = predictions.astype(
        np.float64
    )

    if stock_predictions_df.duplicated(
        ["Date", "Original_Symbol"]
    ).any():
        raise ValueError(
            "Duplicate Date-Symbol combinations detected."
        )

    return stock_predictions_df


# =============================================================================
# PAIR STRATEGY INPUT INTEGRATION
# =============================================================================

def generate_pair_strategy_input(
    pair_df: pd.DataFrame,
    stock_predictions_df: pd.DataFrame,
    pair_predictions,
    pair_target_column: str = "Target_Pair_Return_63D",
) -> tuple[pd.DataFrame, dict]:
    """
    Integrate stock-level and pair-level model predictions.

    Each pair receives:
    - Predicted future adjusted close for Leg A.
    - Predicted future adjusted close for Leg B.
    - Predicted pair return over 63 sessions.

    Rows without predictions for both stock legs are excluded.
    """

    required_pair_columns = [
        "Date",
        "Pair_ID",
        "Symbol_A",
        "Symbol_B",
    ]

    required_stock_columns = [
        "Date",
        "Original_Symbol",
        "Predicted_Future_Adj_Close_60D",
    ]

    if not all(
        column in pair_df.columns
        for column in required_pair_columns
    ):
        raise ValueError(
            "Required pair identifier columns are missing."
        )

    if not all(
        column in stock_predictions_df.columns
        for column in required_stock_columns
    ):
        raise ValueError(
            "Required stock prediction columns are missing."
        )

    pair_predictions = np.asarray(
        pair_predictions
    ).reshape(-1)

    if len(pair_df) != len(pair_predictions):
        raise ValueError(
            "Pair predictions are not aligned with pair_df."
        )

    if not np.isfinite(pair_predictions).all():
        raise ValueError(
            "Pair predictions contain non-finite values."
        )

    if stock_predictions_df.duplicated(
        ["Date", "Original_Symbol"]
    ).any():
        raise ValueError(
            "Duplicate stock prediction keys detected."
        )

    if pair_df.duplicated(
        ["Date", "Pair_ID"]
    ).any():
        raise ValueError(
            "Duplicate Date-Pair_ID combinations detected."
        )

    # ---------------------------------------------------------
    # 1. Prepare pair-level predictions
    # ---------------------------------------------------------

    strategy_df = pair_df.drop(
        columns=[pair_target_column],
        errors="ignore",
    ).copy()

    strategy_df["Predicted_Pair_Return_63D"] = (
        pair_predictions
    )

    # ---------------------------------------------------------
    # 2. Integrate Leg A predictions
    # ---------------------------------------------------------

    stock_a_predictions = stock_predictions_df[
        required_stock_columns
    ].rename(
        columns={
            "Original_Symbol": "Symbol_A",
            "Predicted_Future_Adj_Close_60D":
                "Predicted_Future_Adj_Close_60D_A",
        }
    )

    strategy_df = strategy_df.merge(
        stock_a_predictions,
        on=["Date", "Symbol_A"],
        how="left",
        validate="many_to_one",
    )

    # ---------------------------------------------------------
    # 3. Integrate Leg B predictions
    # ---------------------------------------------------------

    stock_b_predictions = stock_predictions_df[
        required_stock_columns
    ].rename(
        columns={
            "Original_Symbol": "Symbol_B",
            "Predicted_Future_Adj_Close_60D":
                "Predicted_Future_Adj_Close_60D_B",
        }
    )

    strategy_df = strategy_df.merge(
        stock_b_predictions,
        on=["Date", "Symbol_B"],
        how="left",
        validate="many_to_one",
    )

    # ---------------------------------------------------------
    # 4. Retain pairs with both stock predictions
    # ---------------------------------------------------------

    complete_predictions_mask = (
        strategy_df[
            "Predicted_Future_Adj_Close_60D_A"
        ].notna()
        &
        strategy_df[
            "Predicted_Future_Adj_Close_60D_B"
        ].notna()
    )

    incomplete_rows = int(
        (~complete_predictions_mask).sum()
    )

    strategy_df = strategy_df.loc[
        complete_predictions_mask
    ].copy().reset_index(drop=True)

    # ---------------------------------------------------------
    # 5. Final integrity checks
    # ---------------------------------------------------------

    if strategy_df.empty:
        raise ValueError(
            "No pairs have complete stock predictions."
        )

    if strategy_df["Date"].isna().any():
        raise ValueError(
            "Missing decision dates detected."
        )

    prediction_columns = [
        "Predicted_Pair_Return_63D",
        "Predicted_Future_Adj_Close_60D_A",
        "Predicted_Future_Adj_Close_60D_B",
    ]

    if not np.isfinite(
        strategy_df[prediction_columns].to_numpy(
            dtype=np.float64
        )
    ).all():
        raise ValueError(
            "Non-finite predictions detected."
        )

    integration_audit = {
        "Input_Pairs": int(len(pair_df)),
        "Integrated_Pairs": int(len(strategy_df)),
        "Pairs_Without_Both_Stock_Predictions": incomplete_rows,
        "Unique_Pairs": int(
            strategy_df["Pair_ID"].nunique()
        ),
        "Unique_Dates": int(
            strategy_df["Date"].nunique()
        ),
        "Start_Date": str(
            strategy_df["Date"].min()
        ),
        "End_Date": str(
            strategy_df["Date"].max()
        ),
    }

    return strategy_df, integration_audit