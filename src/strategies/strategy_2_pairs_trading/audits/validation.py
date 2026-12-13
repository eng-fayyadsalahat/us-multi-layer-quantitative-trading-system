# =============================================================================
# STRATEGY 2 — VALIDATION AND AUDIT FUNCTIONS
# =============================================================================

import hashlib
import numpy as np
import pandas as pd


# =============================================================================
# 1. ENTRY BETA AND DIRECTION AUDIT
# Source: Notebook Cell 160
# =============================================================================

def AUDIT_ENTRY_BETA_AND_DIRECTION(
    POSITIONS_DF,
    EXPANDED_PATH_DF,
    DAILY_POSITION_PATH_DF,
):

    POSITIONS = POSITIONS_DF.copy()
    POSITIONS["Entry_Date"] = pd.to_datetime(
        POSITIONS["Entry_Date"]
    )

    EXPANDED = EXPANDED_PATH_DF.copy()
    EXPANDED["Date"] = pd.to_datetime(EXPANDED["Date"])

    ENTRY_REFERENCE = POSITIONS[
        ["Pair_ID", "Entry_Date"]
    ].merge(
        EXPANDED[
            ["Pair_ID", "Date", "Entry_Beta", "Trade_Direction"]
        ],
        left_on=["Pair_ID", "Entry_Date"],
        right_on=["Pair_ID", "Date"],
        how="left",
        validate="one_to_one",
    )

    USED_REFERENCE = (
        DAILY_POSITION_PATH_DF
        .sort_values("Date")
        .drop_duplicates("Pair_ID")
        [["Pair_ID", "Entry_Beta", "Trade_Direction"]]
        .rename(columns={
            "Entry_Beta": "Used_Entry_Beta",
            "Trade_Direction": "Used_Trade_Direction",
        })
    )

    ENTRY_AUDIT = ENTRY_REFERENCE.merge(
        USED_REFERENCE,
        on="Pair_ID",
        how="left",
        validate="one_to_one",
    )

    ENTRY_AUDIT["Beta_Match"] = np.isclose(
        ENTRY_AUDIT["Entry_Beta"],
        ENTRY_AUDIT["Used_Entry_Beta"],
        equal_nan=True,
    )

    ENTRY_AUDIT["Direction_Match"] = (
        ENTRY_AUDIT["Trade_Direction"]
        == ENTRY_AUDIT["Used_Trade_Direction"]
    )

    CHECKS = {
        "All entry references found":
            ENTRY_AUDIT["Entry_Beta"].notna().all(),

        "All beta values match":
            ENTRY_AUDIT["Beta_Match"].all(),

        "All directions match":
            ENTRY_AUDIT["Direction_Match"].all(),
    }

    return {
        "Audit_DataFrame": ENTRY_AUDIT,
        "Checks": CHECKS,
        "Status": "PASS" if all(CHECKS.values()) else "REVIEW",
    }


# =============================================================================
# 2. DAILY EQUITY CURVE RECONCILIATION AUDIT
# Source: Notebook Cell 162
# =============================================================================

def AUDIT_DAILY_EQUITY_CURVE_RECONCILIATION(
    EQUITY_CURVE_DF,
    POSITIONS_DF,
    TRADES_DF,
    DAILY_POSITION_PATH_DF,
    INITIAL_CAPITAL,
    TRADING_DATES,
    TOLERANCE=0.01,
):

    EQUITY = EQUITY_CURVE_DF.copy()
    POSITIONS = POSITIONS_DF.copy()
    TRADES = TRADES_DF.copy()
    PATH = DAILY_POSITION_PATH_DF.copy()

    EQUITY["Date"] = pd.to_datetime(EQUITY["Date"])
    POSITIONS["Entry_Date"] = pd.to_datetime(POSITIONS["Entry_Date"])
    POSITIONS["Exit_Date"] = pd.to_datetime(POSITIONS["Exit_Date"])
    TRADES["Exit_Date"] = pd.to_datetime(TRADES["Exit_Date"])
    PATH["Date"] = pd.to_datetime(PATH["Date"])

    # -------------------------------------------------------------------------
    # Reconstruct deployed capital independently
    # -------------------------------------------------------------------------

    EXPECTED_DEPLOYED = pd.Series(
        0.0,
        index=EQUITY["Date"],
    )

    for ROW in POSITIONS.itertuples(index=False):

        ACTIVE = (
            (EQUITY["Date"] >= ROW.Entry_Date)
            & (
                (
                    pd.isna(ROW.Exit_Date)
                    | (EQUITY["Date"] < ROW.Exit_Date)
                )
                if ROW.Risk_Status == "CLOSED"
                else True
            )
        )

        EXPECTED_DEPLOYED.loc[ACTIVE.to_numpy()] += ROW.Allocation

    # -------------------------------------------------------------------------
    # Reconstruct unrealized PnL independently
    # -------------------------------------------------------------------------

    ACTIVE_PATH = PATH[
        PATH["Exit_Date"].isna()
        | (PATH["Date"] < PATH["Exit_Date"])
    ]

    EXPECTED_UNREALIZED = (
        ACTIVE_PATH.groupby("Date")["Unrealized_PnL"]
        .sum()
        .reindex(EQUITY["Date"], fill_value=0.0)
        .to_numpy()
    )

    # -------------------------------------------------------------------------
    # Reconstruct cash independently
    # -------------------------------------------------------------------------

    ENTRY_FLOW = (
        POSITIONS.groupby("Entry_Date")["Allocation"]
        .sum()
        .reindex(EQUITY["Date"], fill_value=0.0)
    )

    EXIT_FLOW = (
        TRADES.assign(
            Exit_Proceeds=TRADES["Allocation"] + TRADES["Net_PnL"]
        )
        .groupby("Exit_Date")["Exit_Proceeds"]
        .sum()
        .reindex(EQUITY["Date"], fill_value=0.0)
    )

    EXPECTED_CASH = (
        INITIAL_CAPITAL
        + (EXIT_FLOW - ENTRY_FLOW).cumsum()
    )

    # -------------------------------------------------------------------------
    # Compare reconstructed values
    # -------------------------------------------------------------------------

    CASH_DIFF = np.abs(
        EQUITY["Cash"].to_numpy()
        - EXPECTED_CASH.to_numpy()
    )

    DEPLOYED_DIFF = np.abs(
        EQUITY["Deployed_Capital"].to_numpy()
        - EXPECTED_DEPLOYED.to_numpy()
    )

    UNREALIZED_DIFF = np.abs(
        EQUITY["Unrealized_PnL"].to_numpy()
        - EXPECTED_UNREALIZED
    )

    EQUITY_DIFF = np.abs(
        EQUITY["Equity"].to_numpy()
        - (
            EQUITY["Cash"]
            + EQUITY["Deployed_Capital"]
            + EQUITY["Unrealized_PnL"]
        ).to_numpy()
    )

    INITIAL_EQUITY = np.isclose(
        EQUITY.iloc[0]["Equity"],
        INITIAL_CAPITAL,
        atol=TOLERANCE,
    )

    CHECKS = {
        "Cash reconciliation":
            CASH_DIFF.max() < TOLERANCE,

        "Deployed capital reconciliation":
            DEPLOYED_DIFF.max() < TOLERANCE,

        "Unrealized PnL reconciliation":
            UNREALIZED_DIFF.max() < TOLERANCE,

        "Equity identity":
            EQUITY_DIFF.max() < TOLERANCE,

        "Initial equity":
            INITIAL_EQUITY,

        "Non-negative cash":
            (EQUITY["Cash"] >= -TOLERANCE).all(),

        "Unique trading dates":
            EQUITY["Date"].is_unique,

        "Complete trading sessions":
            len(EQUITY) == len(TRADING_DATES),
    }

    DIFFERENCES = {
        "Cash": float(CASH_DIFF.max()),
        "Deployed": float(DEPLOYED_DIFF.max()),
        "Unrealized": float(UNREALIZED_DIFF.max()),
        "Equity": float(EQUITY_DIFF.max()),
    }

    return {
        "Checks": CHECKS,
        "Maximum_Differences": DIFFERENCES,
        "Status": "PASS" if all(CHECKS.values()) else "REVIEW",
    }


# =============================================================================
# 3. SAVED DATAFRAME VERIFICATION
# Source: Notebook Cell 180
# =============================================================================

def VERIFY_SAVED_DATAFRAME(
    ORIGINAL_DF,
    FILE_PATH,
):

    RELOADED_DF = pd.read_parquet(FILE_PATH)

    SHAPE_MATCH = (
        RELOADED_DF.shape == ORIGINAL_DF.shape
    )

    COLUMNS_MATCH = (
        list(RELOADED_DF.columns)
        == list(ORIGINAL_DF.columns)
    )

    FILE_EXISTS = FILE_PATH.exists()
    FILE_SIZE_VALID = (
        FILE_EXISTS and FILE_PATH.stat().st_size > 0
    )

    SHA256 = hashlib.sha256(
        FILE_PATH.read_bytes()
    ).hexdigest() if FILE_EXISTS else None

    CHECKS = {
        "File exists": FILE_EXISTS,
        "File is not empty": FILE_SIZE_VALID,
        "Shape matches": SHAPE_MATCH,
        "Columns match": COLUMNS_MATCH,
    }

    return {
        "Checks": CHECKS,
        "Shape": RELOADED_DF.shape,
        "SHA256": SHA256,
        "Status": "PASS" if all(CHECKS.values()) else "FAIL",
    }


# =============================================================================
# 4. FILE SHA256 AUDIT
# Source: Notebook Cells 178 and 180
# =============================================================================

def BUILD_FILE_SHA256_AUDIT(
    FILE_PATHS,
    PROJECT_ROOT,
):

    FILE_AUDIT = {}

    for FILE_PATH in FILE_PATHS:

        SHA256 = hashlib.sha256(
            FILE_PATH.read_bytes()
        ).hexdigest()

        FILE_AUDIT[FILE_PATH.name] = {
            "Path": str(
                FILE_PATH.relative_to(PROJECT_ROOT)
            ),
            "Size_Bytes": FILE_PATH.stat().st_size,
            "SHA256": SHA256,
        }

    return FILE_AUDIT