# =============================================================================
# STRATEGY 2 — PAIR POSITION SIZING
# =============================================================================

import numpy as np
import pandas as pd


# =============================================================================
# POSITION SIZING CONFIGURATION
# =============================================================================

POSITION_SIZING_CONFIG = {
    "INITIAL_CAPITAL": 100_000.00,
    "ALLOW_FRACTIONAL_SHARES": True,
    "SHARE_DECIMALS": 6
}


# =============================================================================
# CALCULATE PAIR POSITION SIZES
# =============================================================================

def CALCULATE_PAIR_POSITION_SIZES(
    PORTFOLIO_DF,
    CONFIG
):

    REQUIRED_COLUMNS = [
        "Date",
        "Pair_ID",
        "Symbol_A",
        "Symbol_B",
        "Trade_Signal",
        "Portfolio_Weight",
        "Adj Close_A",
        "Adj Close_B",
        "Rolling_Price_Hedge_Ratio_60D"
    ]

    MISSING_COLUMNS = [
        COLUMN for COLUMN in REQUIRED_COLUMNS
        if COLUMN not in PORTFOLIO_DF.columns
    ]

    if MISSING_COLUMNS:
        raise ValueError(f"Missing columns: {MISSING_COLUMNS}")

    INITIAL_CAPITAL = CONFIG["INITIAL_CAPITAL"]
    ALLOW_FRACTIONAL = CONFIG["ALLOW_FRACTIONAL_SHARES"]
    SHARE_DECIMALS = CONFIG["SHARE_DECIMALS"]

    if not np.isfinite(INITIAL_CAPITAL) or INITIAL_CAPITAL <= 0:
        raise ValueError("INITIAL_CAPITAL must be positive and finite.")

    if not isinstance(ALLOW_FRACTIONAL, (bool, np.bool_)):
        raise ValueError("ALLOW_FRACTIONAL_SHARES must be boolean.")

    if (
        not isinstance(SHARE_DECIMALS, (int, np.integer))
        or isinstance(SHARE_DECIMALS, bool)
        or SHARE_DECIMALS < 0
    ):
        raise ValueError("SHARE_DECIMALS must be a non-negative integer.")

    RESULT_DF = PORTFOLIO_DF.copy()

    NUMERIC_COLUMNS = [
        "Portfolio_Weight",
        "Adj Close_A",
        "Adj Close_B",
        "Rolling_Price_Hedge_Ratio_60D"
    ]

    for COLUMN in NUMERIC_COLUMNS:
        RESULT_DF[COLUMN] = pd.to_numeric(
            RESULT_DF[COLUMN],
            errors="coerce"
        )

    if RESULT_DF[NUMERIC_COLUMNS].isna().any().any():
        raise ValueError("Missing or invalid position sizing inputs.")

    if not np.isfinite(
        RESULT_DF[NUMERIC_COLUMNS].to_numpy(dtype=np.float64)
    ).all():
        raise ValueError("Infinite position sizing inputs found.")

    if (RESULT_DF["Adj Close_A"] <= 0).any() or (
        RESULT_DF["Adj Close_B"] <= 0
    ).any():
        raise ValueError("Reference prices must be positive.")

    if (RESULT_DF["Portfolio_Weight"] <= 0).any():
        raise ValueError("Portfolio weights must be positive.")

    if (RESULT_DF["Rolling_Price_Hedge_Ratio_60D"] == 0).any():
        raise ValueError("Zero hedge ratios cannot be used for sizing.")

    if not RESULT_DF["Trade_Signal"].isin(
        ["LONG_SPREAD", "SHORT_SPREAD"]
    ).all():
        raise ValueError("Invalid trade signals found.")

    RESULT_DF["Allocated_Gross_Capital"] = (
        INITIAL_CAPITAL * RESULT_DF["Portfolio_Weight"]
    )

    RESULT_DF["Hedge_Ratio_Absolute"] = (
        RESULT_DF["Rolling_Price_Hedge_Ratio_60D"].abs()
    )

    RESULT_DF["Shares_A_Raw"] = (
        RESULT_DF["Allocated_Gross_Capital"]
        /
        (
            RESULT_DF["Adj Close_A"]
            +
            RESULT_DF["Hedge_Ratio_Absolute"]
            * RESULT_DF["Adj Close_B"]
        )
    )

    RESULT_DF["Shares_B_Raw"] = (
        RESULT_DF["Shares_A_Raw"]
        * RESULT_DF["Hedge_Ratio_Absolute"]
    )

    if ALLOW_FRACTIONAL:
        RESULT_DF["Shares_A"] = RESULT_DF["Shares_A_Raw"].round(
            SHARE_DECIMALS
        )

        RESULT_DF["Shares_B"] = RESULT_DF["Shares_B_Raw"].round(
            SHARE_DECIMALS
        )
    else:
        RESULT_DF["Shares_A"] = np.floor(
            RESULT_DF["Shares_A_Raw"]
        )

        RESULT_DF["Shares_B"] = np.floor(
            RESULT_DF["Shares_B_Raw"]
        )

    RESULT_DF["Leg_A_Notional"] = (
        RESULT_DF["Shares_A"] * RESULT_DF["Adj Close_A"]
    )

    RESULT_DF["Leg_B_Notional"] = (
        RESULT_DF["Shares_B"] * RESULT_DF["Adj Close_B"]
    )

    RESULT_DF["Actual_Gross_Exposure"] = (
        RESULT_DF["Leg_A_Notional"]
        + RESULT_DF["Leg_B_Notional"]
    )

    RESULT_DF["Leg_A_Direction"] = np.where(
        RESULT_DF["Trade_Signal"] == "LONG_SPREAD",
        "BUY",
        "SELL"
    )

    RESULT_DF["Leg_B_Direction"] = np.where(
        RESULT_DF["Trade_Signal"] == "LONG_SPREAD",
        np.where(
            RESULT_DF["Rolling_Price_Hedge_Ratio_60D"] > 0,
            "SELL",
            "BUY"
        ),
        np.where(
            RESULT_DF["Rolling_Price_Hedge_Ratio_60D"] > 0,
            "BUY",
            "SELL"
        )
    )

    RESULT_DF["Leg_A_Cash_Flow"] = np.where(
        RESULT_DF["Leg_A_Direction"] == "BUY",
        -RESULT_DF["Leg_A_Notional"],
        RESULT_DF["Leg_A_Notional"]
    )

    RESULT_DF["Leg_B_Cash_Flow"] = np.where(
        RESULT_DF["Leg_B_Direction"] == "BUY",
        -RESULT_DF["Leg_B_Notional"],
        RESULT_DF["Leg_B_Notional"]
    )

    RESULT_DF["Net_Cash_Flow"] = (
        RESULT_DF["Leg_A_Cash_Flow"]
        + RESULT_DF["Leg_B_Cash_Flow"]
    )

    AUDIT = {
        "Portfolio_Rows": len(RESULT_DF),
        "Initial_Capital": float(INITIAL_CAPITAL),
        "Allocated_Gross_Capital": round(
            float(RESULT_DF["Allocated_Gross_Capital"].sum()), 2
        ),
        "Actual_Gross_Exposure": round(
            float(RESULT_DF["Actual_Gross_Exposure"].sum()), 2
        ),
        "Unused_Allocated_Capital": round(
            float(
                (
                    RESULT_DF["Allocated_Gross_Capital"]
                    - RESULT_DF["Actual_Gross_Exposure"]
                ).sum()
            ),
            2
        ),
        "Fractional_Shares_Enabled": bool(ALLOW_FRACTIONAL),
        "Invalid_Share_Quantities": int(
            (
                (RESULT_DF["Shares_A"] <= 0)
                | (RESULT_DF["Shares_B"] <= 0)
            ).sum()
        )
    }

    if AUDIT["Invalid_Share_Quantities"] > 0:
        raise ValueError(
            "Some pairs produced zero share quantities. "
            "Review capital allocation or share rounding."
        )

    return RESULT_DF, AUDIT
    