# =============================================================================
# STRATEGY 2 — PAIR SIGNAL GENERATION
# =============================================================================

import numpy as np
import pandas as pd


def GENERATE_PAIR_SIGNALS(
    PAIR_DF,
    ZSCORE_COLUMN="Spread_ZScore_60D",
    LONG_THRESHOLD=-2.0,
    SHORT_THRESHOLD=2.0
):
    REQUIRED_COLUMNS = [
        "Date",
        "Pair_ID",
        "Symbol_A",
        "Symbol_B",
        ZSCORE_COLUMN
    ]

    MISSING_COLUMNS = [
        COLUMN for COLUMN in REQUIRED_COLUMNS
        if COLUMN not in PAIR_DF.columns
    ]

    if MISSING_COLUMNS:
        raise ValueError(
            f"Missing required columns: {MISSING_COLUMNS}"
        )

    if LONG_THRESHOLD >= SHORT_THRESHOLD:
        raise ValueError("Invalid signal thresholds.")

    SIGNALS_DF = PAIR_DF.copy()

    if SIGNALS_DF.duplicated(["Date", "Pair_ID"]).any():
        raise ValueError("Duplicate Date-Pair_ID combinations found.")

    ZSCORE = pd.to_numeric(
        SIGNALS_DF[ZSCORE_COLUMN],
        errors="coerce"
    )

    SIGNALS_DF["Trade_Signal"] = np.select(
        [
            ZSCORE <= LONG_THRESHOLD,
            ZSCORE >= SHORT_THRESHOLD
        ],
        [
            "LONG_SPREAD",
            "SHORT_SPREAD"
        ],
        default="NO_TRADE"
    )

    SIGNALS_DF["Trade_Signal"] = SIGNALS_DF[
        "Trade_Signal"
    ].where(ZSCORE.notna(), "NO_TRADE")

    SIGNALS_DF["Signal_Strength"] = ZSCORE.abs()

    AUDIT = {
        "Input_Rows": len(SIGNALS_DF),
        "Long_Signals": int(
            (SIGNALS_DF["Trade_Signal"] == "LONG_SPREAD").sum()
        ),
        "Short_Signals": int(
            (SIGNALS_DF["Trade_Signal"] == "SHORT_SPREAD").sum()
        ),
        "No_Trade": int(
            (SIGNALS_DF["Trade_Signal"] == "NO_TRADE").sum()
        ),
        "Missing_ZScore": int(ZSCORE.isna().sum()),
        "Unique_Pairs": int(SIGNALS_DF["Pair_ID"].nunique()),
        "Unique_Dates": int(SIGNALS_DF["Date"].nunique())
    }

    return SIGNALS_DF, AUDIT


# =============================================================================
# STRATEGY 2 — PAIR LIQUIDITY FILTER
# =============================================================================

def APPLY_PAIR_LIQUIDITY_FILTER(PAIR_SIGNALS_DF):

    REQUIRED_COLUMNS = [
        "Date",
        "Pair_ID",
        "Trade_Signal",
        "Both_Legs_ADV20_Valid",
        "Both_Legs_ADV63_Valid"
    ]

    MISSING_COLUMNS = [
        COLUMN for COLUMN in REQUIRED_COLUMNS
        if COLUMN not in PAIR_SIGNALS_DF.columns
    ]

    if MISSING_COLUMNS:
        raise ValueError(f"Missing columns: {MISSING_COLUMNS}")

    RESULT_DF = PAIR_SIGNALS_DF.copy()

    for COLUMN in ["Both_Legs_ADV20_Valid", "Both_Legs_ADV63_Valid"]:
        if not RESULT_DF[COLUMN].dropna().isin([True, False]).all():
            raise ValueError(f"Invalid values in {COLUMN}.")

    RESULT_DF["Liquidity_Eligible"] = (
        RESULT_DF["Both_Legs_ADV20_Valid"].eq(True)
        & RESULT_DF["Both_Legs_ADV63_Valid"].eq(True)
    )

    SIGNAL_MASK = RESULT_DF["Trade_Signal"].isin(
        ["LONG_SPREAD", "SHORT_SPREAD"]
    )

    ELIGIBLE_DF = (
        RESULT_DF.loc[
            SIGNAL_MASK & RESULT_DF["Liquidity_Eligible"]
        ]
        .copy()
        .reset_index(drop=True)
    )

    AUDIT = {
        "Input_Signals": int(SIGNAL_MASK.sum()),
        "Liquidity_Eligible": int(
            (SIGNAL_MASK & RESULT_DF["Liquidity_Eligible"]).sum()
        ),
        "Liquidity_Rejected": int(
            (SIGNAL_MASK & ~RESULT_DF["Liquidity_Eligible"]).sum()
        ),
        "Both_Legs_ADV20_Valid": int(
            RESULT_DF["Both_Legs_ADV20_Valid"].eq(True).sum()
        ),
        "Both_Legs_ADV63_Valid": int(
            RESULT_DF["Both_Legs_ADV63_Valid"].eq(True).sum()
        ),
        "Eligible_Long": int(
            (ELIGIBLE_DF["Trade_Signal"] == "LONG_SPREAD").sum()
        ),
        "Eligible_Short": int(
            (ELIGIBLE_DF["Trade_Signal"] == "SHORT_SPREAD").sum()
        ),
        "Unique_Pairs": int(ELIGIBLE_DF["Pair_ID"].nunique()),
        "Unique_Dates": int(ELIGIBLE_DF["Date"].nunique())
    }

    return ELIGIBLE_DF, AUDIT