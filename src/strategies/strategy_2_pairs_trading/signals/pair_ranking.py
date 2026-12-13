# =============================================================================
# STRATEGY 2 — DAILY PAIR RANKING
# =============================================================================

import numpy as np
import pandas as pd


def RANK_PAIRS_DAILY(
    PAIR_DF,
    PREDICTION_COLUMN="Predicted_Pair_Return_63D"
):
    REQUIRED_COLUMNS = [
        "Date",
        "Pair_ID",
        "Trade_Signal",
        PREDICTION_COLUMN
    ]

    MISSING_COLUMNS = [
        COLUMN for COLUMN in REQUIRED_COLUMNS
        if COLUMN not in PAIR_DF.columns
    ]

    if MISSING_COLUMNS:
        raise ValueError(f"Missing columns: {MISSING_COLUMNS}")

    RESULT_DF = PAIR_DF.copy()

    if RESULT_DF.duplicated(["Date", "Pair_ID"]).any():
        raise ValueError("Duplicate Date-Pair_ID combinations found.")

    if not RESULT_DF["Trade_Signal"].isin(
        ["LONG_SPREAD", "SHORT_SPREAD"]
    ).all():
        raise ValueError("Unexpected or non-trading signals found.")

    PREDICTIONS = pd.to_numeric(
        RESULT_DF[PREDICTION_COLUMN],
        errors="coerce"
    )

    if PREDICTIONS.isna().any() or not np.isfinite(PREDICTIONS).all():
        raise ValueError("Invalid pair return predictions found.")

    RESULT_DF[PREDICTION_COLUMN] = PREDICTIONS

    RESULT_DF["Daily_Pair_Rank"] = (
        RESULT_DF.groupby("Date")[PREDICTION_COLUMN]
        .rank(method="first", ascending=False)
        .astype("int32")
    )

    RESULT_DF["Daily_Pair_Rank_Percentile"] = (
        RESULT_DF.groupby("Date")["Daily_Pair_Rank"]
        .rank(method="max", ascending=False, pct=True)
    )

    RESULT_DF = RESULT_DF.sort_values(
        ["Date", "Daily_Pair_Rank"],
        ascending=[True, True]
    ).reset_index(drop=True)

    DAILY_COUNTS = RESULT_DF.groupby("Date").size()

    AUDIT = {
        "Input_Rows": len(RESULT_DF),
        "Unique_Pairs": int(RESULT_DF["Pair_ID"].nunique()),
        "Unique_Dates": int(RESULT_DF["Date"].nunique()),
        "Minimum_Daily_Candidates": int(DAILY_COUNTS.min()),
        "Maximum_Daily_Candidates": int(DAILY_COUNTS.max()),
        "Mean_Daily_Candidates": round(float(DAILY_COUNTS.mean()), 2),
        "Duplicate_Daily_Ranks": int(
            RESULT_DF.duplicated(
                ["Date", "Daily_Pair_Rank"]
            ).sum()
        )
    }

    return RESULT_DF, AUDIT