
# ============================================================
# STRATEGY 2 PORTFOLIO SIMULATION
# ============================================================

import pandas as pd
import numpy as np


def RUN_STRATEGY_2_SIMULATION(
    INPUT_DF,
    TRADING_DATES,
    CONFIG
):
    """
    Event-driven pairs trading simulation.

    Rules:
    - Each Pair_ID can be entered only once.
    - Maximum 10 simultaneously open positions.
    - Fixed 63-trading-session holding horizon.
    - Equal-weight capital allocation.
    - Profits are reinvested.
    - Realized pair returns are used without clipping.
    """

    # --------------------------------------------------------
    # 1. VALIDATE INPUTS
    # --------------------------------------------------------

    REQUIRED_COLUMNS = [
        CONFIG["DATE_COLUMN"],
        CONFIG["PAIR_ID_COLUMN"],
        CONFIG["SIGNAL_COLUMN"],
        CONFIG["PREDICTION_COLUMN"],
        CONFIG["REALIZED_RETURN_COLUMN"],
    ]

    MISSING_COLUMNS = [
        COLUMN
        for COLUMN in REQUIRED_COLUMNS
        if COLUMN not in INPUT_DF.columns
    ]

    if MISSING_COLUMNS:
        raise ValueError(f"Missing columns: {MISSING_COLUMNS}")

    SIMULATION_DF = INPUT_DF.copy()

    SIMULATION_DF[CONFIG["DATE_COLUMN"]] = pd.to_datetime(
        SIMULATION_DF[CONFIG["DATE_COLUMN"]]
    )

    TRADING_CALENDAR = pd.DatetimeIndex(
        pd.to_datetime(TRADING_DATES)
    ).drop_duplicates().sort_values()

    if len(TRADING_CALENDAR) == 0:
        raise ValueError("Trading calendar is empty.")

    DATE_TO_SESSION = {
        DATE: INDEX
        for INDEX, DATE in enumerate(TRADING_CALENDAR)
    }

    SIMULATION_DF["ENTRY_SESSION"] = (
        SIMULATION_DF[CONFIG["DATE_COLUMN"]]
        .map(DATE_TO_SESSION)
    )

    if SIMULATION_DF["ENTRY_SESSION"].isna().any():
        raise ValueError("Some entry dates are missing from trading calendar.")

    # --------------------------------------------------------
    # 2. PREPARE ENTRY CANDIDATES
    # --------------------------------------------------------

    SIMULATION_DF = SIMULATION_DF[
        SIMULATION_DF[CONFIG["SIGNAL_COLUMN"]].isin(
            [
                SIGNAL
                for SIGNAL, ALLOWED in [
                    ("LONG_SPREAD", CONFIG["ALLOW_LONG_SPREAD"]),
                    ("SHORT_SPREAD", CONFIG["ALLOW_SHORT_SPREAD"]),
                ]
                if ALLOWED
            ]
        )
    ].copy()

    SIMULATION_DF = SIMULATION_DF[
        SIMULATION_DF[CONFIG["PREDICTION_COLUMN"]]
        >= CONFIG["MIN_PREDICTED_RETURN"]
    ].copy()

    SIMULATION_DF = SIMULATION_DF.sort_values(
        [
            "ENTRY_SESSION",
            CONFIG["PREDICTION_COLUMN"],
        ],
        ascending=[True, False]
    ).reset_index(drop=True)

    # --------------------------------------------------------
    # 3. INITIALIZE PORTFOLIO
    # --------------------------------------------------------

    CASH = float(CONFIG["INITIAL_CAPITAL"])

    OPEN_POSITIONS = []
    ENTERED_PAIRS = set()

    TRADE_RECORDS = []
    DAILY_AUDIT_RECORDS = []

    # --------------------------------------------------------
    # 4. PROCESS TRADING SESSIONS
    # --------------------------------------------------------

    SESSION_GROUPS = {
        SESSION: GROUP.copy()
        for SESSION, GROUP in SIMULATION_DF.groupby("ENTRY_SESSION")
    }

    for SESSION_INDEX, CURRENT_DATE in enumerate(TRADING_CALENDAR):

        # ----------------------------------------------------
        # 4A. CLOSE EXPIRED POSITIONS
        # ----------------------------------------------------

        EXPIRED_POSITIONS = [
            POSITION
            for POSITION in OPEN_POSITIONS
            if POSITION["EXIT_SESSION"] <= SESSION_INDEX
        ]

        for POSITION in EXPIRED_POSITIONS:

            ALLOCATION = POSITION["ALLOCATED_CAPITAL"]
            REALIZED_RETURN = POSITION["REALIZED_RETURN"]

            TRANSACTION_COST = (
                ALLOCATION * CONFIG["TRANSACTION_COST_RATE"]
            )

            BORROW_COST = (
                ALLOCATION
                * CONFIG["SHORT_BORROW_COST_RATE"]
                * CONFIG["EXIT_AFTER_SESSIONS"] / 252
            )

            NET_PNL = (
                ALLOCATION * REALIZED_RETURN
                - TRANSACTION_COST
                - BORROW_COST
            )

            CASH += ALLOCATION + NET_PNL

            POSITION["EXIT_DATE"] = CURRENT_DATE
            POSITION["NET_PNL"] = NET_PNL
            POSITION["EXIT_CAPITAL"] = ALLOCATION + NET_PNL

            TRADE_RECORDS.append(POSITION.copy())

            OPEN_POSITIONS.remove(POSITION)

        # ----------------------------------------------------
        # 4B. PROCESS NEW ENTRY SIGNALS
        # ----------------------------------------------------

        DAILY_CANDIDATES = SESSION_GROUPS.get(
            SESSION_INDEX,
            pd.DataFrame()
        )

        ACCEPTED_TODAY = 0
        REJECTED_CAPACITY = 0
        REJECTED_REPEAT = 0
        REJECTED_HORIZON = 0

        if not DAILY_CANDIDATES.empty:

            for _, ROW in DAILY_CANDIDATES.iterrows():

                PAIR_ID = ROW[CONFIG["PAIR_ID_COLUMN"]]

                # Each pair can be entered once only.
                if PAIR_ID in ENTERED_PAIRS:
                    REJECTED_REPEAT += 1
                    continue

                # Maximum simultaneous positions.
                if len(OPEN_POSITIONS) >= CONFIG["MAX_OPEN_POSITIONS"]:
                    REJECTED_CAPACITY += 1
                    continue

                EXIT_SESSION = (
                    SESSION_INDEX + CONFIG["EXIT_AFTER_SESSIONS"]
                )

                if EXIT_SESSION >= len(TRADING_CALENDAR):
                    REJECTED_HORIZON += 1
                    continue

                CURRENT_EQUITY = CASH + sum(
                    POSITION["ALLOCATED_CAPITAL"]
                    for POSITION in OPEN_POSITIONS
                )

                if CURRENT_EQUITY <= 0 or CASH <= 0:
                    continue

                ALLOCATION = min(
                    CURRENT_EQUITY * CONFIG["MAX_PAIR_ALLOCATION"],
                    CASH,
                    CURRENT_EQUITY * CONFIG["MAX_PORTFOLIO_ALLOCATION"]
                    - sum(
                        POSITION["ALLOCATED_CAPITAL"]
                        for POSITION in OPEN_POSITIONS
                    )
                )

                if ALLOCATION <= 0:
                    continue

                REALIZED_RETURN = float(
                    ROW[CONFIG["REALIZED_RETURN_COLUMN"]]
                )

                ENTRY_COST = (
                    ALLOCATION * CONFIG["TRANSACTION_COST_RATE"]
                )

                CASH -= ALLOCATION

                POSITION = {
                    "PAIR_ID": PAIR_ID,
                    "ENTRY_DATE": CURRENT_DATE,
                    "EXIT_DATE": pd.NaT,
                    "ENTRY_SESSION": SESSION_INDEX,
                    "EXIT_SESSION": EXIT_SESSION,
                    "SIGNAL": ROW[CONFIG["SIGNAL_COLUMN"]],
                    "PREDICTED_RETURN": float(
                        ROW[CONFIG["PREDICTION_COLUMN"]]
                    ),
                    "REALIZED_RETURN": REALIZED_RETURN,
                    "ALLOCATED_CAPITAL": ALLOCATION,
                    "ENTRY_COST": ENTRY_COST,
                    "NET_PNL": np.nan,
                    "EXIT_CAPITAL": np.nan,
                }

                # Deduct entry cost from available cash.
                CASH -= ENTRY_COST

                OPEN_POSITIONS.append(POSITION)
                ENTERED_PAIRS.add(PAIR_ID)

                ACCEPTED_TODAY += 1

        # ----------------------------------------------------
        # 4C. DAILY PORTFOLIO AUDIT
        # ----------------------------------------------------

        DEPLOYED_CAPITAL = sum(
            POSITION["ALLOCATED_CAPITAL"]
            for POSITION in OPEN_POSITIONS
        )

        DAILY_AUDIT_RECORDS.append({
            "Date": CURRENT_DATE,
            "Cash": CASH,
            "Open_Positions": len(OPEN_POSITIONS),
            "Deployed_Capital": DEPLOYED_CAPITAL,
            "Portfolio_Equity_At_Cost": CASH + DEPLOYED_CAPITAL,
            "Entries_Accepted": ACCEPTED_TODAY,
            "Rejected_Repeat": REJECTED_REPEAT,
            "Rejected_Capacity": REJECTED_CAPACITY,
            "Rejected_Horizon": REJECTED_HORIZON,
        })

    # --------------------------------------------------------
    # 5. FINALIZE OUTPUTS
    # --------------------------------------------------------

    STRATEGY_2_SIMULATION_DF = pd.DataFrame(TRADE_RECORDS)

    STRATEGY_2_SIMULATION_AUDIT = pd.DataFrame(
        DAILY_AUDIT_RECORDS
    )

    OPEN_POSITIONS_DF = pd.DataFrame(OPEN_POSITIONS)

    FINAL_CASH = CASH

    FINAL_DEPLOYED_CAPITAL = sum(
        POSITION["ALLOCATED_CAPITAL"]
        for POSITION in OPEN_POSITIONS
    )

    FINAL_EQUITY_AT_COST = (
        FINAL_CASH + FINAL_DEPLOYED_CAPITAL
    )

    TOTAL_REALIZED_PNL = (
        STRATEGY_2_SIMULATION_DF["NET_PNL"].sum()
        if not STRATEGY_2_SIMULATION_DF.empty
        else 0.0
    )

    SIMULATION_AUDIT = {
        "Executed_Trades": len(STRATEGY_2_SIMULATION_DF),
        "Unique_Entered_Pairs": len(ENTERED_PAIRS),
        "Open_Positions_At_End": len(OPEN_POSITIONS_DF),
        "Final_Cash": FINAL_CASH,
        "Final_Deployed_Capital": FINAL_DEPLOYED_CAPITAL,
        "Final_Equity_At_Cost": FINAL_EQUITY_AT_COST,
        "Total_Realized_PnL": TOTAL_REALIZED_PNL,
    }

    return (
        STRATEGY_2_SIMULATION_DF,
        STRATEGY_2_SIMULATION_AUDIT,
        OPEN_POSITIONS_DF,
        SIMULATION_AUDIT,
    )


print("Strategy 2 simulation function defined.")

# ============================================================
# STRATEGY 2 — VECTORIZED SIMULATION
# ============================================================

def RUN_STRATEGY_2_VECTORIZED_SIMULATION(
    INPUT_DF,
    TRADING_DATES,
    CONFIG
):

    DF = INPUT_DF.copy()

    CALENDAR = pd.DatetimeIndex(TRADING_DATES)
    DATE_TO_SESSION = {
        DATE: INDEX
        for INDEX, DATE in enumerate(CALENDAR)
    }

    DF["Entry_Date"] = pd.to_datetime(DF["Date"])

    DF["Entry_Session"] = DF["Entry_Date"].map(
        DATE_TO_SESSION
    )

    DF["Exit_Session"] = (
        DF["Entry_Session"]
        + CONFIG["EXIT_AFTER_SESSIONS"]
    )

    DF["Exit_Date"] = DF["Exit_Session"].map(
        dict(enumerate(CALENDAR))
    )

    DF = (
        DF.sort_values(
            ["Entry_Session", CONFIG["PREDICTION_COLUMN"]],
            ascending=[True, False]
        )
        .drop_duplicates(
            CONFIG["PAIR_ID_COLUMN"],
            keep="first"
        )
        .reset_index(drop=True)
    )

    # --------------------------------------------------------
    # INITIALIZE CAPITAL
    # --------------------------------------------------------

    CASH = float(CONFIG["INITIAL_CAPITAL"])

    OPEN_POSITIONS = pd.DataFrame()
    CLOSED_TRADES = []
    DAILY_RECORDS = []

    ENTERED_PAIRS = set()

    SESSION_GROUPS = {
        SESSION: GROUP.copy()
        for SESSION, GROUP in DF.groupby("Entry_Session")
    }

    # --------------------------------------------------------
    # SESSION-BASED VECTORIZED PROCESSING
    # --------------------------------------------------------

    for SESSION, CURRENT_DATE in enumerate(CALENDAR):

        # ----------------------------------------------------
        # 1. CLOSE EXPIRED POSITIONS
        # ----------------------------------------------------

        if not OPEN_POSITIONS.empty:

            EXIT_MASK = (
                OPEN_POSITIONS["Exit_Session"] == SESSION
            )

            EXPIRED = OPEN_POSITIONS.loc[EXIT_MASK].copy()

            if not EXPIRED.empty:

                ALLOCATION = EXPIRED["Allocated_Capital"]

                RETURNS = EXPIRED[
                    CONFIG["REALIZED_RETURN_COLUMN"]
                ]

                EXIT_COST = (
                    ALLOCATION * CONFIG["TRANSACTION_COST_RATE"]
                )

                BORROW_COST = (
                    ALLOCATION
                    * CONFIG["SHORT_BORROW_COST_RATE"]
                    * CONFIG["EXIT_AFTER_SESSIONS"] / 252
                )

                GROSS_PNL = ALLOCATION * RETURNS

                NET_PNL = (
                    GROSS_PNL
                    - EXPIRED["Entry_Cost"]
                    - EXIT_COST
                    - BORROW_COST
                )

                CASH += (
                    ALLOCATION
                    + GROSS_PNL
                    - EXIT_COST
                    - BORROW_COST
                ).sum()

                EXPIRED["Exit_Date"] = CURRENT_DATE
                EXPIRED["Gross_PnL"] = GROSS_PNL
                EXPIRED["Exit_Cost"] = EXIT_COST
                EXPIRED["Borrow_Cost"] = BORROW_COST
                EXPIRED["Net_PnL"] = NET_PNL
                EXPIRED["Position_Status"] = "CLOSED"

                CLOSED_TRADES.append(EXPIRED)

                OPEN_POSITIONS = (
                    OPEN_POSITIONS.loc[~EXIT_MASK].copy()
                )

        # ----------------------------------------------------
        # 2. PROCESS NEW ENTRIES
        # ----------------------------------------------------

        CANDIDATES = SESSION_GROUPS.get(
            SESSION,
            pd.DataFrame()
        )

        ACCEPTED = 0

        if not CANDIDATES.empty:

            CANDIDATES = CANDIDATES.loc[
                ~CANDIDATES[CONFIG["PAIR_ID_COLUMN"]].isin(
                    ENTERED_PAIRS
                )
            ]

            AVAILABLE_SLOTS = (
                CONFIG["MAX_OPEN_POSITIONS"]
                - len(OPEN_POSITIONS)
            )

            CANDIDATES = CANDIDATES.head(
                max(0, AVAILABLE_SLOTS)
            )

            if not CANDIDATES.empty:

                CURRENT_DEPLOYED = (
                    OPEN_POSITIONS["Allocated_Capital"].sum()
                    if not OPEN_POSITIONS.empty
                    else 0.0
                )

                CURRENT_EQUITY = CASH + CURRENT_DEPLOYED

                REMAINING_CAPITAL = max(
                    0.0,
                    CURRENT_EQUITY
                    * CONFIG["MAX_PORTFOLIO_ALLOCATION"]
                    - CURRENT_DEPLOYED
                )

                NUMBER_OF_ENTRIES = len(CANDIDATES)

                if CASH > 0 and CURRENT_EQUITY > 0:

                    ALLOCATION = min(
                        CURRENT_EQUITY
                        * CONFIG["MAX_PAIR_ALLOCATION"],

                        CASH / (
                            NUMBER_OF_ENTRIES
                            * (1 + CONFIG["TRANSACTION_COST_RATE"])
                        ),

                        REMAINING_CAPITAL / NUMBER_OF_ENTRIES
                    )

                    if ALLOCATION > 0:

                        NEW_POSITIONS = CANDIDATES.copy()

                        NEW_POSITIONS["Allocated_Capital"] = ALLOCATION

                        NEW_POSITIONS["Entry_Cost"] = (
                            ALLOCATION
                            * CONFIG["TRANSACTION_COST_RATE"]
                        )

                        NEW_POSITIONS["Position_Status"] = "OPEN"

                        NEW_POSITIONS["Gross_PnL"] = np.nan
                        NEW_POSITIONS["Net_PnL"] = np.nan
                        NEW_POSITIONS["Exit_Cost"] = np.nan
                        NEW_POSITIONS["Borrow_Cost"] = np.nan

                        CASH -= (
                            NEW_POSITIONS["Allocated_Capital"].sum()
                            + NEW_POSITIONS["Entry_Cost"].sum()
                        )

                        OPEN_POSITIONS = pd.concat(
                            [OPEN_POSITIONS, NEW_POSITIONS],
                            ignore_index=True
                        )

                        ENTERED_PAIRS.update(
                            NEW_POSITIONS[
                                CONFIG["PAIR_ID_COLUMN"]
                            ].tolist()
                        )

                        ACCEPTED = NUMBER_OF_ENTRIES

        # ----------------------------------------------------
        # 3. DAILY AUDIT
        # ----------------------------------------------------

        DEPLOYED = (
            OPEN_POSITIONS["Allocated_Capital"].sum()
            if not OPEN_POSITIONS.empty
            else 0.0
        )

        DAILY_RECORDS.append({
            "Date": CURRENT_DATE,
            "Cash": CASH,
            "Open_Positions": len(OPEN_POSITIONS),
            "Deployed_Capital": DEPLOYED,
            "Equity_At_Cost": CASH + DEPLOYED,
            "Entries_Accepted": ACCEPTED
        })

    # --------------------------------------------------------
    # FINAL OUTPUTS
    # --------------------------------------------------------

    STRATEGY_2_CLOSED_TRADES = (
        pd.concat(CLOSED_TRADES, ignore_index=True)
        if CLOSED_TRADES
        else pd.DataFrame()
    )

    STRATEGY_2_OPEN_POSITIONS = OPEN_POSITIONS.copy()

    STRATEGY_2_DAILY_AUDIT = pd.DataFrame(
        DAILY_RECORDS
    )

    FINAL_DEPLOYED = (
        STRATEGY_2_OPEN_POSITIONS["Allocated_Capital"].sum()
        if not STRATEGY_2_OPEN_POSITIONS.empty
        else 0.0
    )

    FINAL_EQUITY = CASH + FINAL_DEPLOYED

    INITIAL_CAPITAL = CONFIG["INITIAL_CAPITAL"]

    SUMMARY = {
        "Initial_Capital": INITIAL_CAPITAL,
        "Final_Cash": CASH,
        "Final_Deployed_Capital": FINAL_DEPLOYED,
        "Final_Equity_At_Cost": FINAL_EQUITY,
        "Total_Realized_PnL": (
            STRATEGY_2_CLOSED_TRADES["Net_PnL"].sum()
            if not STRATEGY_2_CLOSED_TRADES.empty
            else 0.0
        ),
        "Closed_Trades": len(STRATEGY_2_CLOSED_TRADES),
        "Open_Trades": len(STRATEGY_2_OPEN_POSITIONS),
        "Unique_Entered_Pairs": len(ENTERED_PAIRS),
        "Total_Return_At_Cost": (
            FINAL_EQUITY / INITIAL_CAPITAL - 1
        )
    }

    return (
        STRATEGY_2_CLOSED_TRADES,
        STRATEGY_2_OPEN_POSITIONS,
        STRATEGY_2_DAILY_AUDIT,
        SUMMARY
    )


# ============================================================
# STRATEGY 2 — EXACT CAPITAL SIMULATION
# ============================================================

def RUN_STRATEGY_2_EXACT_SIMULATION(
    INPUT_DF,
    TRADING_DATES,
    CONFIG
):

    import numpy as np
    import pandas as pd

    # --------------------------------------------------------
    # 1. PREPARE INPUT
    # --------------------------------------------------------

    REQUIRED_COLUMNS = [
        CONFIG["DATE_COLUMN"],
        CONFIG["PAIR_ID_COLUMN"],
        CONFIG["SIGNAL_COLUMN"],
        CONFIG["PREDICTION_COLUMN"],
        CONFIG["REALIZED_RETURN_COLUMN"],
    ]

    MISSING_COLUMNS = [
        COLUMN for COLUMN in REQUIRED_COLUMNS
        if COLUMN not in INPUT_DF.columns
    ]

    if MISSING_COLUMNS:
        raise ValueError(
            f"Missing required columns: {MISSING_COLUMNS}"
        )

    DATA = INPUT_DF.copy()

    DATA[CONFIG["DATE_COLUMN"]] = pd.to_datetime(
        DATA[CONFIG["DATE_COLUMN"]]
    )

    TRADING_DATES = pd.DatetimeIndex(
        pd.to_datetime(TRADING_DATES)
    ).sort_values().unique()

    DATE_TO_SESSION = {
        DATE: INDEX
        for INDEX, DATE in enumerate(TRADING_DATES)
    }

    DATA = DATA[
        DATA[CONFIG["DATE_COLUMN"]].isin(TRADING_DATES)
    ].copy()

    DATA["Entry_Session"] = DATA[
        CONFIG["DATE_COLUMN"]
    ].map(DATE_TO_SESSION)

    DATA = DATA.sort_values(
        [
            CONFIG["DATE_COLUMN"],
            CONFIG["PREDICTION_COLUMN"],
        ],
        ascending=[True, False]
    ).reset_index(drop=True)

    # Each pair is considered only at its first signal.
    DATA = DATA.drop_duplicates(
        subset=[CONFIG["PAIR_ID_COLUMN"]],
        keep="first"
    ).reset_index(drop=True)

    # --------------------------------------------------------
    # 2. CAPITAL SETTINGS
    # --------------------------------------------------------

    CASH = float(CONFIG["INITIAL_CAPITAL"])
    DEPLOYED_CAPITAL = 0.0
    REALIZED_PNL = 0.0

    OPEN_POSITIONS = {}
    USED_PAIRS = set()

    TRADE_LOG = []
    DAILY_AUDIT = []

    # --------------------------------------------------------
    # 3. SIMULATION SETTINGS
    # --------------------------------------------------------

    MAX_OPEN = int(CONFIG["MAX_OPEN_POSITIONS"])
    MAX_PAIR_WEIGHT = float(CONFIG["MAX_PAIR_ALLOCATION"])
    MAX_PORTFOLIO_WEIGHT = float(
        CONFIG["MAX_PORTFOLIO_ALLOCATION"]
    )

    EXIT_AFTER = int(CONFIG["EXIT_AFTER_SESSIONS"])
    MIN_PREDICTION = float(CONFIG["MIN_PREDICTED_RETURN"])

    TRANSACTION_COST = float(
        CONFIG["TRANSACTION_COST_RATE"]
    )

    BORROW_COST_RATE = float(
        CONFIG["SHORT_BORROW_COST_RATE"]
    )

    # --------------------------------------------------------
    # 4. SESSION-BY-SESSION EXACT EXECUTION
    # --------------------------------------------------------

    for SESSION, CURRENT_DATE in enumerate(TRADING_DATES):

        CLOSED_TODAY = 0
        ENTERED_TODAY = 0

        # ----------------------------------------------------
        # A. CLOSE EXPIRED POSITIONS
        # ----------------------------------------------------

        POSITIONS_TO_CLOSE = [
            PAIR_ID
            for PAIR_ID, POSITION in OPEN_POSITIONS.items()
            if POSITION["Exit_Session"] == SESSION
        ]

        for PAIR_ID in POSITIONS_TO_CLOSE:

            POSITION = OPEN_POSITIONS.pop(PAIR_ID)

            ALLOCATION = POSITION["Allocation"]
            GROSS_PNL = (
                ALLOCATION * POSITION["Realized_Return"]
            )

            HOLDING_SESSIONS = (
                SESSION - POSITION["Entry_Session"]
            )

            EXIT_COST = ALLOCATION * TRANSACTION_COST

            BORROW_COST = (
                ALLOCATION
                * BORROW_COST_RATE
                * HOLDING_SESSIONS
                / 252
            )

            NET_PNL = (
                GROSS_PNL
                - POSITION["Entry_Cost"]
                - EXIT_COST
                - BORROW_COST
            )

            CASH += (
                ALLOCATION
                + GROSS_PNL
                - EXIT_COST
                - BORROW_COST
            )

            DEPLOYED_CAPITAL -= ALLOCATION
            REALIZED_PNL += NET_PNL

            TRADE_LOG.append({
                **POSITION,
                "Exit_Date": CURRENT_DATE,
                "Exit_Session": SESSION,
                "Holding_Sessions": HOLDING_SESSIONS,
                "Gross_PnL": GROSS_PNL,
                "Exit_Cost": EXIT_COST,
                "Borrow_Cost": BORROW_COST,
                "Net_PnL": NET_PNL,
                "Trade_Status": "CLOSED",
            })

            CLOSED_TODAY += 1

        # ----------------------------------------------------
        # B. FIND NEW ENTRIES
        # ----------------------------------------------------

        SESSION_CANDIDATES = DATA[
            DATA["Entry_Session"] == SESSION
        ]

        for _, ROW in SESSION_CANDIDATES.iterrows():

            PAIR_ID = ROW[CONFIG["PAIR_ID_COLUMN"]]

            if PAIR_ID in USED_PAIRS:
                continue

            USED_PAIRS.add(PAIR_ID)

            SIGNAL = ROW[CONFIG["SIGNAL_COLUMN"]]

            if SIGNAL == "LONG_SPREAD":
                if not CONFIG["ALLOW_LONG_SPREAD"]:
                    continue

            elif SIGNAL == "SHORT_SPREAD":
                if not CONFIG["ALLOW_SHORT_SPREAD"]:
                    continue

            else:
                continue

            PREDICTION = ROW[
                CONFIG["PREDICTION_COLUMN"]
            ]

            if pd.isna(PREDICTION):
                continue

            if PREDICTION < MIN_PREDICTION:
                continue

            if len(OPEN_POSITIONS) >= MAX_OPEN:
                continue

            if CASH <= 0:
                break

            CURRENT_EQUITY = CASH + DEPLOYED_CAPITAL

            REMAINING_CAPACITY = (
                CURRENT_EQUITY * MAX_PORTFOLIO_WEIGHT
                - DEPLOYED_CAPITAL
            )

            ALLOCATION = min(
                CURRENT_EQUITY * MAX_PAIR_WEIGHT,
                CASH / (1 + TRANSACTION_COST),
                REMAINING_CAPACITY,
            )

            if ALLOCATION <= 0:
                continue

            REALIZED_RETURN = ROW[
                CONFIG["REALIZED_RETURN_COLUMN"]
            ]

            if pd.isna(REALIZED_RETURN):
                continue

            ENTRY_COST = ALLOCATION * TRANSACTION_COST

            CASH -= ALLOCATION + ENTRY_COST
            DEPLOYED_CAPITAL += ALLOCATION

            EXIT_SESSION = SESSION + EXIT_AFTER

            POSITION = {
                "Pair_ID": PAIR_ID,
                "Entry_Date": CURRENT_DATE,
                "Entry_Session": SESSION,
                "Exit_Session": EXIT_SESSION,
                "Signal": SIGNAL,
                "Predicted_Return": PREDICTION,
                "Realized_Return": REALIZED_RETURN,
                "Allocation": ALLOCATION,
                "Entry_Cost": ENTRY_COST,
            }

            OPEN_POSITIONS[PAIR_ID] = POSITION

            ENTERED_TODAY += 1

        # ----------------------------------------------------
        # C. DAILY CAPITAL AUDIT
        # ----------------------------------------------------

        DAILY_AUDIT.append({
            "Date": CURRENT_DATE,
            "Cash": CASH,
            "Deployed_Capital": DEPLOYED_CAPITAL,
            "Equity_At_Cost": CASH + DEPLOYED_CAPITAL,
            "Open_Positions": len(OPEN_POSITIONS),
            "Closed_Today": CLOSED_TODAY,
            "Entered_Today": ENTERED_TODAY,
            "Realized_PnL": REALIZED_PNL,
        })

    # --------------------------------------------------------
    # 5. COLLECT OPEN POSITIONS
    # --------------------------------------------------------

    OPEN_POSITIONS_DF = pd.DataFrame(
        list(OPEN_POSITIONS.values())
    )

    if not OPEN_POSITIONS_DF.empty:

        OPEN_POSITIONS_DF["Trade_Status"] = "OPEN"
        OPEN_POSITIONS_DF["Exit_Date"] = pd.NaT
        OPEN_POSITIONS_DF["Gross_PnL"] = np.nan
        OPEN_POSITIONS_DF["Net_PnL"] = np.nan

    # --------------------------------------------------------
    # 6. BUILD OUTPUTS
    # --------------------------------------------------------

    TRADES_DF = pd.DataFrame(TRADE_LOG)

    DAILY_AUDIT_DF = pd.DataFrame(DAILY_AUDIT)

    FINAL_EQUITY = CASH + DEPLOYED_CAPITAL

    SUMMARY = {
        "Initial_Capital": float(CONFIG["INITIAL_CAPITAL"]),
        "Final_Cash": CASH,
        "Final_Deployed_Capital": DEPLOYED_CAPITAL,
        "Final_Equity_At_Cost": FINAL_EQUITY,
        "Total_Realized_PnL": REALIZED_PNL,
        "Closed_Trades": len(TRADES_DF),
        "Open_Trades": len(OPEN_POSITIONS_DF),
        "Unique_Entered_Pairs": len(USED_PAIRS),
        "Total_Return_At_Cost": (
            FINAL_EQUITY / CONFIG["INITIAL_CAPITAL"] - 1
        ),
    }

    return (
        TRADES_DF,
        OPEN_POSITIONS_DF,
        DAILY_AUDIT_DF,
        SUMMARY,
    )


print("Strategy 2 Exact Simulation function defined.")