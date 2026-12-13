# =============================================================================
# STRATEGY 2 — PORTFOLIO CONFIGURATION
# =============================================================================

import numpy as np
import pandas as pd


PORTFOLIO_CONFIG = {
    # Pair Selection
    "MAX_OPEN_PAIRS": 10,
    "MIN_EXPECTED_RETURN": 0.00,
    "RANKING_METHOD": "PREDICTED_RETURN",

    # Stock Exposure
    "PREVENT_STOCK_OVERLAP": True,
    "MAX_STOCK_EXPOSURE": 1,

    # Capital Allocation
    "ALLOCATION_METHOD": "EQUAL_WEIGHT",
    "MAX_PORTFOLIO_ALLOCATION": 1.00,
    "MAX_PAIR_ALLOCATION": 0.10,

    # Portfolio Constraints
    "ALLOW_LONG_SPREAD": True,
    "ALLOW_SHORT_SPREAD": True,
}


# =============================================================================
# STRATEGY 2 — DAILY PORTFOLIO CONSTRUCTION
# =============================================================================

def BUILD_DAILY_PORTFOLIO(
    RANKED_PAIRS_DF,
    CONFIG,
    PREDICTION_COLUMN="Predicted_Pair_Return_63D"
):
    REQUIRED_COLUMNS = [
        "Date",
        "Pair_ID",
        "Symbol_A",
        "Symbol_B",
        "Trade_Signal",
        PREDICTION_COLUMN
    ]

    MISSING_COLUMNS = [
        COLUMN for COLUMN in REQUIRED_COLUMNS
        if COLUMN not in RANKED_PAIRS_DF.columns
    ]

    if MISSING_COLUMNS:
        raise ValueError(f"Missing columns: {MISSING_COLUMNS}")

    REQUIRED_CONFIG = [
        "MAX_OPEN_PAIRS",
        "MIN_EXPECTED_RETURN",
        "RANKING_METHOD",
        "PREVENT_STOCK_OVERLAP",
        "MAX_STOCK_EXPOSURE",
        "ALLOCATION_METHOD",
        "MAX_PORTFOLIO_ALLOCATION",
        "MAX_PAIR_ALLOCATION",
        "ALLOW_LONG_SPREAD",
        "ALLOW_SHORT_SPREAD"
    ]

    MISSING_CONFIG = [
        KEY for KEY in REQUIRED_CONFIG if KEY not in CONFIG
    ]

    if MISSING_CONFIG:
        raise ValueError(f"Missing configuration: {MISSING_CONFIG}")

    MAX_PAIRS = CONFIG["MAX_OPEN_PAIRS"]
    MIN_RETURN = CONFIG["MIN_EXPECTED_RETURN"]
    RANKING_METHOD = CONFIG["RANKING_METHOD"]
    PREVENT_OVERLAP = CONFIG["PREVENT_STOCK_OVERLAP"]
    MAX_EXPOSURE = CONFIG["MAX_STOCK_EXPOSURE"]
    ALLOCATION_METHOD = CONFIG["ALLOCATION_METHOD"]
    MAX_PORTFOLIO = CONFIG["MAX_PORTFOLIO_ALLOCATION"]
    MAX_PAIR = CONFIG["MAX_PAIR_ALLOCATION"]

    if not isinstance(MAX_PAIRS, (int, np.integer)) or isinstance(MAX_PAIRS, bool) or MAX_PAIRS < 1:
        raise ValueError("MAX_OPEN_PAIRS must be a positive integer.")

    if not isinstance(MAX_EXPOSURE, (int, np.integer)) or isinstance(MAX_EXPOSURE, bool) or MAX_EXPOSURE < 1:
        raise ValueError("MAX_STOCK_EXPOSURE must be a positive integer.")

    if RANKING_METHOD not in ["PREDICTED_RETURN", "SIGNAL_STRENGTH"]:
        raise ValueError("Unsupported RANKING_METHOD.")

    if ALLOCATION_METHOD not in ["EQUAL_WEIGHT", "PREDICTED_RETURN"]:
        raise ValueError("Unsupported ALLOCATION_METHOD.")

    if not all(
        isinstance(CONFIG[KEY], (bool, np.bool_))
        for KEY in [
            "PREVENT_STOCK_OVERLAP",
            "ALLOW_LONG_SPREAD",
            "ALLOW_SHORT_SPREAD"
        ]
    ):
        raise ValueError("Boolean configuration values must be True or False.")

    if not np.isfinite(MIN_RETURN):
        raise ValueError("MIN_EXPECTED_RETURN must be finite.")

    if not (
        np.isfinite(MAX_PORTFOLIO)
        and 0 < MAX_PORTFOLIO <= 1
    ):
        raise ValueError("MAX_PORTFOLIO_ALLOCATION must be in (0, 1].")

    if not (
        np.isfinite(MAX_PAIR)
        and 0 < MAX_PAIR <= 1
    ):
        raise ValueError("MAX_PAIR_ALLOCATION must be in (0, 1].")

    RESULT_DF = RANKED_PAIRS_DF.copy()

    if RESULT_DF.duplicated(["Date", "Pair_ID"]).any():
        raise ValueError("Duplicate Date-Pair_ID combinations found.")

    RESULT_DF[PREDICTION_COLUMN] = pd.to_numeric(
        RESULT_DF[PREDICTION_COLUMN],
        errors="coerce"
    )

    if (
        RESULT_DF[PREDICTION_COLUMN].isna().any()
        or not np.isfinite(RESULT_DF[PREDICTION_COLUMN]).all()
    ):
        raise ValueError("Invalid predicted returns found.")

    if RANKING_METHOD == "PREDICTED_RETURN":
        RESULT_DF["_RANK_SCORE"] = RESULT_DF[PREDICTION_COLUMN]

    else:
        if "Signal_Strength" not in RESULT_DF.columns:
            raise ValueError("Signal_Strength is required for this ranking method.")

        RESULT_DF["_RANK_SCORE"] = pd.to_numeric(
            RESULT_DF["Signal_Strength"],
            errors="coerce"
        )

        if (
            RESULT_DF["_RANK_SCORE"].isna().any()
            or not np.isfinite(RESULT_DF["_RANK_SCORE"]).all()
        ):
            raise ValueError("Invalid Signal_Strength values.")

    if RESULT_DF[["Symbol_A", "Symbol_B"]].isna().any().any():
        raise ValueError("Missing pair symbols found.")

    if (RESULT_DF["Symbol_A"] == RESULT_DF["Symbol_B"]).any():
        raise ValueError("A pair cannot contain the same symbol twice.")

    ALLOWED_SIGNALS = []

    if CONFIG["ALLOW_LONG_SPREAD"]:
        ALLOWED_SIGNALS.append("LONG_SPREAD")

    if CONFIG["ALLOW_SHORT_SPREAD"]:
        ALLOWED_SIGNALS.append("SHORT_SPREAD")

    RESULT_DF = RESULT_DF.loc[
        RESULT_DF["Trade_Signal"].isin(ALLOWED_SIGNALS)
        & (RESULT_DF[PREDICTION_COLUMN] >= MIN_RETURN)
    ].copy()

    RESULT_DF = RESULT_DF.sort_values(
        ["Date", "_RANK_SCORE", PREDICTION_COLUMN, "Pair_ID"],
        ascending=[True, False, False, True]
    )

    SELECTED_GROUPS = []
    DAILY_AUDIT = []

    for DATE, DAILY_DF in RESULT_DF.groupby("Date", sort=True):

        SELECTED_ROWS = []
        STOCK_EXPOSURE = {}

        for _, ROW in DAILY_DF.iterrows():

            if len(SELECTED_ROWS) >= MAX_PAIRS:
                break

            SYMBOL_A = ROW["Symbol_A"]
            SYMBOL_B = ROW["Symbol_B"]

            EXPOSURE_LIMIT = 1 if PREVENT_OVERLAP else MAX_EXPOSURE

            if (
                STOCK_EXPOSURE.get(SYMBOL_A, 0) >= EXPOSURE_LIMIT
                or STOCK_EXPOSURE.get(SYMBOL_B, 0) >= EXPOSURE_LIMIT
            ):
                continue

            SELECTED_ROWS.append(ROW.to_dict())

            STOCK_EXPOSURE[SYMBOL_A] = (
                STOCK_EXPOSURE.get(SYMBOL_A, 0) + 1
            )

            STOCK_EXPOSURE[SYMBOL_B] = (
                STOCK_EXPOSURE.get(SYMBOL_B, 0) + 1
            )

        if not SELECTED_ROWS:
            DAILY_AUDIT.append({
                "Date": DATE,
                "Eligible_Candidates": len(DAILY_DF),
                "Selected_Pairs": 0,
                "Portfolio_Allocation": 0.0
            })
            continue

        SELECTED_DF = pd.DataFrame(SELECTED_ROWS)

        SELECTED_COUNT = len(SELECTED_DF)

        if ALLOCATION_METHOD == "EQUAL_WEIGHT":

            BASE_WEIGHT = min(
                MAX_PORTFOLIO / SELECTED_COUNT,
                MAX_PAIR
            )

            WEIGHTS = np.full(
                SELECTED_COUNT,
                BASE_WEIGHT,
                dtype=np.float64
            )

        else:

            RAW_WEIGHTS = SELECTED_DF[
                PREDICTION_COLUMN
            ].clip(lower=0).to_numpy(dtype=np.float64)

            if RAW_WEIGHTS.sum() == 0:
                RAW_WEIGHTS = np.ones(
                    SELECTED_COUNT,
                    dtype=np.float64
                )

            WEIGHTS = (
                RAW_WEIGHTS / RAW_WEIGHTS.sum()
            ) * MAX_PORTFOLIO

            WEIGHTS = np.minimum(WEIGHTS, MAX_PAIR)

        SELECTED_DF["Portfolio_Weight"] = WEIGHTS

        SELECTED_DF["Daily_Portfolio_Rank"] = np.arange(
            1,
            SELECTED_COUNT + 1
        )

        SELECTED_GROUPS.append(SELECTED_DF)

        DAILY_AUDIT.append({
            "Date": DATE,
            "Eligible_Candidates": len(DAILY_DF),
            "Selected_Pairs": SELECTED_COUNT,
            "Portfolio_Allocation": float(WEIGHTS.sum())
        })

    if SELECTED_GROUPS:
        PORTFOLIO_DF = pd.concat(
            SELECTED_GROUPS,
            ignore_index=True
        )
    else:
        PORTFOLIO_DF = pd.DataFrame(
            columns=list(RANKED_PAIRS_DF.columns)
            + ["Portfolio_Weight", "Daily_Portfolio_Rank"]
        )

    PORTFOLIO_DF = PORTFOLIO_DF.drop(
        columns=["_RANK_SCORE"],
        errors="ignore"
    )

    DAILY_AUDIT_DF = pd.DataFrame(DAILY_AUDIT)

    if not PORTFOLIO_DF.empty:

        if (PORTFOLIO_DF["Portfolio_Weight"] < 0).any():
            raise ValueError("Negative portfolio allocation detected.")

        if (
            PORTFOLIO_DF["Portfolio_Weight"] > MAX_PAIR + 1e-10
        ).any():
            raise ValueError("Pair allocation limit exceeded.")

        TOTAL_ALLOCATION = PORTFOLIO_DF.groupby("Date")[
            "Portfolio_Weight"
        ].sum()

        if (TOTAL_ALLOCATION > MAX_PORTFOLIO + 1e-10).any():
            raise ValueError("Portfolio allocation limit exceeded.")

        if PREVENT_OVERLAP:
            DAILY_SYMBOLS = pd.concat([
                PORTFOLIO_DF[["Date", "Symbol_A"]].rename(
                    columns={"Symbol_A": "Symbol"}
                ),
                PORTFOLIO_DF[["Date", "Symbol_B"]].rename(
                    columns={"Symbol_B": "Symbol"}
                )
            ])

            if DAILY_SYMBOLS.duplicated(["Date", "Symbol"]).any():
                raise ValueError("Stock overlap detected in portfolio.")

    AUDIT = {
        "Input_Rows": len(RANKED_PAIRS_DF),
        "Eligible_Rows": len(RESULT_DF),
        "Selected_Rows": len(PORTFOLIO_DF),
        "Unique_Selected_Pairs": int(
            PORTFOLIO_DF["Pair_ID"].nunique()
        ) if not PORTFOLIO_DF.empty else 0,
        "Portfolio_Dates": int(
            PORTFOLIO_DF["Date"].nunique()
        ) if not PORTFOLIO_DF.empty else 0,
        "Average_Daily_Positions": round(
            float(DAILY_AUDIT_DF["Selected_Pairs"].mean()), 2
        ) if not DAILY_AUDIT_DF.empty else 0,
        "Average_Daily_Allocation": round(
            float(DAILY_AUDIT_DF["Portfolio_Allocation"].mean()), 4
        ) if not DAILY_AUDIT_DF.empty else 0,
        "Maximum_Daily_Allocation": round(
            float(DAILY_AUDIT_DF["Portfolio_Allocation"].max()), 4
        ) if not DAILY_AUDIT_DF.empty else 0
    }

    return PORTFOLIO_DF, DAILY_AUDIT_DF, AUDIT