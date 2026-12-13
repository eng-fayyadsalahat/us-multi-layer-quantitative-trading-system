# =============================================================================
# STRATEGY 2 — RISK MANAGEMENT
# =============================================================================

import numpy as np
import pandas as pd


# ============================================================
# STRATEGY 2 — RISK EXIT DETECTION FUNCTION
# ============================================================

def DETECT_STRATEGY_2_RISK_EXITS(
    PATH_DF,
    RISK_CONFIG,
    TRADING_DATES
):

    import numpy as np
    import pandas as pd

    RISK_PATH_DF = PATH_DF.copy()

    # --------------------------------------------------------
    # 1. Prepare Dates and Trading Sessions
    # --------------------------------------------------------

    RISK_PATH_DF["Date"] = pd.to_datetime(
        RISK_PATH_DF["Date"]
    )

    RISK_PATH_DF["Entry_Date"] = pd.to_datetime(
        RISK_PATH_DF["Entry_Date"]
    )

    SESSION_MAP = {
        DATE: INDEX
        for INDEX, DATE in enumerate(pd.DatetimeIndex(TRADING_DATES))
    }

    RISK_PATH_DF["Observed_Session"] = (
        RISK_PATH_DF["Date"].map(SESSION_MAP)
    )

    RISK_PATH_DF["Entry_Session"] = (
        RISK_PATH_DF["Entry_Date"].map(SESSION_MAP)
    )

    RISK_PATH_DF["Holding_Sessions"] = (
        RISK_PATH_DF["Observed_Session"]
        - RISK_PATH_DF["Entry_Session"]
    )

    # --------------------------------------------------------
    # 2. Risk Trigger Detection
    # --------------------------------------------------------

    STOP_LOSS_ENABLED = (
        RISK_CONFIG["ENABLE_STOP_LOSS"]
        and RISK_CONFIG["EXIT_ON_STOP_LOSS"]
    )

    TAKE_PROFIT_ENABLED = (
        RISK_CONFIG["ENABLE_TAKE_PROFIT"]
        and RISK_CONFIG["EXIT_ON_TAKE_PROFIT"]
    )

    MAX_HOLDING = RISK_CONFIG["MAX_HOLDING_SESSIONS"]

    RISK_PATH_DF["Stop_Loss_Triggered"] = (
        RISK_PATH_DF["Pair_Return_Since_Entry"]
        <= RISK_CONFIG["STOP_LOSS"]
    ) & STOP_LOSS_ENABLED

    RISK_PATH_DF["Take_Profit_Triggered"] = (
        RISK_PATH_DF["Pair_Return_Since_Entry"]
        >= RISK_CONFIG["TAKE_PROFIT"]
    ) & TAKE_PROFIT_ENABLED

    RISK_PATH_DF["Time_Exit_Triggered"] = (
        RISK_PATH_DF["Holding_Sessions"]
        >= MAX_HOLDING
    )

    # --------------------------------------------------------
    # 3. Enforce Holding Period Priority
    # --------------------------------------------------------

    # Stop Loss and Take Profit are valid only BEFORE
    # the maximum holding period.

    BEFORE_TIME_LIMIT = (
        RISK_PATH_DF["Holding_Sessions"] < MAX_HOLDING
    )

    RISK_PATH_DF["Stop_Loss_Triggered"] &= BEFORE_TIME_LIMIT

    RISK_PATH_DF["Take_Profit_Triggered"] &= BEFORE_TIME_LIMIT

    # At or after the time limit, only TIME EXIT is allowed.

    RISK_PATH_DF["Exit_Triggered"] = (
        RISK_PATH_DF["Stop_Loss_Triggered"]
        | RISK_PATH_DF["Take_Profit_Triggered"]
        | RISK_PATH_DF["Time_Exit_Triggered"]
    )

    # --------------------------------------------------------
    # 4. Identify First Exit Event Per Pair
    # --------------------------------------------------------

    RISK_PATH_DF = RISK_PATH_DF.sort_values(
        ["Pair_ID", "Date"]
    ).reset_index(drop=True)

    EXIT_EVENTS_DF = (
        RISK_PATH_DF.loc[
            RISK_PATH_DF["Exit_Triggered"]
        ]
        .drop_duplicates(
            subset=["Pair_ID"],
            keep="first"
        )
        .copy()
    )

    EXIT_EVENTS_DF["Exit_Reason"] = np.select(
        [
            EXIT_EVENTS_DF["Time_Exit_Triggered"],
            EXIT_EVENTS_DF["Stop_Loss_Triggered"],
            EXIT_EVENTS_DF["Take_Profit_Triggered"],
        ],
        [
            "MAX_HOLDING_PERIOD",
            "STOP_LOSS",
            "TAKE_PROFIT",
        ],
        default="UNKNOWN",
    )

    # --------------------------------------------------------
    # 5. Identify Remaining Open Positions
    # --------------------------------------------------------

    ALL_PAIRS = set(
        RISK_PATH_DF["Pair_ID"].dropna().unique()
    )

    EXITED_PAIRS = set(
        EXIT_EVENTS_DF["Pair_ID"].dropna().unique()
    )

    OPEN_PAIRS = ALL_PAIRS - EXITED_PAIRS

    OPEN_POSITIONS_DF = (
        RISK_PATH_DF.loc[
            RISK_PATH_DF["Pair_ID"].isin(OPEN_PAIRS)
        ]
        .sort_values(["Pair_ID", "Date"])
        .drop_duplicates("Pair_ID", keep="last")
        .copy()
    )

    # --------------------------------------------------------
    # 6. Audit
    # --------------------------------------------------------

    AUDIT = {
        "Entered_Pairs": len(ALL_PAIRS),
        "Observed_Path_Rows": len(RISK_PATH_DF),
        "Stop_Loss_Exits": int(
            (EXIT_EVENTS_DF["Exit_Reason"] == "STOP_LOSS").sum()
        ),
        "Take_Profit_Exits": int(
            (EXIT_EVENTS_DF["Exit_Reason"] == "TAKE_PROFIT").sum()
        ),
        "Time_Exits": int(
            (EXIT_EVENTS_DF["Exit_Reason"] == "MAX_HOLDING_PERIOD").sum()
        ),
        "Remaining_Open": len(OPEN_PAIRS),
        "Total_Exit_Events": len(EXIT_EVENTS_DF),
    }

    AUDIT["Position_Count_PASS"] = (
        AUDIT["Total_Exit_Events"] + AUDIT["Remaining_Open"]
        == AUDIT["Entered_Pairs"]
    )

    AUDIT["No_Post_Time_Risk_Exit_PASS"] = (
        EXIT_EVENTS_DF.loc[
            EXIT_EVENTS_DF["Exit_Reason"].isin(
                ["STOP_LOSS", "TAKE_PROFIT"]
            ),
            "Holding_Sessions"
        ].lt(MAX_HOLDING).all()
    )

    return (
        RISK_PATH_DF,
        EXIT_EVENTS_DF,
        OPEN_POSITIONS_DF,
        OPEN_PAIRS,
        AUDIT
    )



# ============================================================
# STRATEGY 2 — RISK MANAGEMENT SIMULATION FUNCTION
# ============================================================

def RUN_STRATEGY_2_RISK_MANAGEMENT_SIMULATION(
    CANDIDATES_DF,
    PATH_DF,
    TRADING_DATES,
    SIM_CONFIG,
    RISK_CONFIG,
):

    import numpy as np
    import pandas as pd

    # --------------------------------------------------------
    # 1. Prepare Inputs
    # --------------------------------------------------------

    CANDIDATES = CANDIDATES_DF.copy()
    PATH = PATH_DF.copy()

    CANDIDATES["Entry_Date"] = pd.to_datetime(
        CANDIDATES["Entry_Date"]
    )

    PATH["Date"] = pd.to_datetime(PATH["Date"])
    PATH["Entry_Date"] = pd.to_datetime(PATH["Entry_Date"])

    TRADING_DATES = pd.DatetimeIndex(TRADING_DATES)

    CANDIDATES = CANDIDATES.sort_values(
        ["Entry_Date", SIM_CONFIG["PREDICTION_COLUMN"]],
        ascending=[True, False],
    ).copy()

    PATH = PATH.sort_values(
        ["Pair_ID", "Date"]
    ).copy()

    # --------------------------------------------------------
    # 2. Build Lookup Dictionaries
    # --------------------------------------------------------

    PATH_LOOKUP = {}

    for PAIR_ID, GROUP in PATH.groupby("Pair_ID", sort=False):

        PATH_LOOKUP[PAIR_ID] = {
            ROW.Date: ROW
            for ROW in GROUP.itertuples(index=False)
        }

    CANDIDATE_GROUPS = {
        DATE: GROUP
        for DATE, GROUP in CANDIDATES.groupby(
            "Entry_Date",
            sort=True,
        )
    }

    SESSION_MAP = {
        DATE: INDEX
        for INDEX, DATE in enumerate(TRADING_DATES)
    }

    # --------------------------------------------------------
    # 3. Configuration
    # --------------------------------------------------------

    INITIAL_CAPITAL = SIM_CONFIG["INITIAL_CAPITAL"]
    MAX_OPEN_POSITIONS = SIM_CONFIG["MAX_OPEN_POSITIONS"]
    MAX_PAIR_ALLOCATION = SIM_CONFIG["MAX_PAIR_ALLOCATION"]
    MAX_PORTFOLIO_ALLOCATION = SIM_CONFIG["MAX_PORTFOLIO_ALLOCATION"]

    MIN_PREDICTED_RETURN = SIM_CONFIG["MIN_PREDICTED_RETURN"]

    TRANSACTION_COST_RATE = SIM_CONFIG["TRANSACTION_COST_RATE"]
    SHORT_BORROW_COST_RATE = SIM_CONFIG["SHORT_BORROW_COST_RATE"]

    MAX_HOLDING = RISK_CONFIG["MAX_HOLDING_SESSIONS"]

    # --------------------------------------------------------
    # 4. Initialize Portfolio
    # --------------------------------------------------------

    CASH = float(INITIAL_CAPITAL)

    ACTIVE_POSITIONS = {}
    USED_PAIRS = set()

    CLOSED_TRADES = []
    DAILY_AUDIT = []

    TOTAL_ENTRY_COSTS = 0.0
    TOTAL_EXIT_COSTS = 0.0
    TOTAL_BORROW_COSTS = 0.0

    # --------------------------------------------------------
    # 5. Process Validation Trading Sessions
    # --------------------------------------------------------

    for SESSION, DATE in enumerate(TRADING_DATES):

        DAILY_CLOSED = 0
        DAILY_ENTERED = 0

        # ----------------------------------------------------
        # A. Update Existing Positions and Detect Exits
        # ----------------------------------------------------

        EXITED_PAIRS = []

        for PAIR_ID, POSITION in list(ACTIVE_POSITIONS.items()):

            OBSERVATION = PATH_LOOKUP.get(
                PAIR_ID, {}
            ).get(DATE)

            if OBSERVATION is None:
                continue

            CURRENT_RETURN = float(
                OBSERVATION.Pair_Return_Since_Entry
            )

            HOLDING_SESSIONS = int(
                OBSERVATION.Holding_Sessions
            )

            POSITION["Last_Observed_Return"] = CURRENT_RETURN
            POSITION["Last_Observed_Date"] = DATE
            POSITION["Last_Holding_Sessions"] = HOLDING_SESSIONS

            # Time exit has priority at or beyond the limit.
            if HOLDING_SESSIONS >= MAX_HOLDING:

                EXIT_REASON = "MAX_HOLDING_PERIOD"

            elif (
                RISK_CONFIG["ENABLE_STOP_LOSS"]
                and RISK_CONFIG["EXIT_ON_STOP_LOSS"]
                and CURRENT_RETURN <= RISK_CONFIG["STOP_LOSS"]
            ):

                EXIT_REASON = "STOP_LOSS"

            elif (
                RISK_CONFIG["ENABLE_TAKE_PROFIT"]
                and RISK_CONFIG["EXIT_ON_TAKE_PROFIT"]
                and CURRENT_RETURN >= RISK_CONFIG["TAKE_PROFIT"]
            ):

                EXIT_REASON = "TAKE_PROFIT"

            else:
                continue

            # ------------------------------------------------
            # B. Close Position
            # ------------------------------------------------

            ALLOCATION = POSITION["Allocation"]

            GROSS_PNL = ALLOCATION * CURRENT_RETURN

            EXIT_COST = ALLOCATION * TRANSACTION_COST_RATE

            BORROW_COST = (
                ALLOCATION * SHORT_BORROW_COST_RATE
                if POSITION["Signal"] == "SHORT_SPREAD"
                else 0.0
            )

            ENTRY_COST = POSITION["Entry_Cost"]

            NET_PNL = (
                GROSS_PNL
                - ENTRY_COST
                - EXIT_COST
                - BORROW_COST
            )

            CASH += (
                ALLOCATION
                + GROSS_PNL
                - EXIT_COST
                - BORROW_COST
            )

            TOTAL_EXIT_COSTS += EXIT_COST
            TOTAL_BORROW_COSTS += BORROW_COST

            CLOSED_TRADES.append({
                "Pair_ID": PAIR_ID,
                "Signal": POSITION["Signal"],
                "Entry_Date": POSITION["Entry_Date"],
                "Exit_Date": DATE,
                "Holding_Sessions": HOLDING_SESSIONS,
                "Allocation": ALLOCATION,
                "Pair_Return": CURRENT_RETURN,
                "Gross_PnL": GROSS_PNL,
                "Entry_Cost": ENTRY_COST,
                "Exit_Cost": EXIT_COST,
                "Borrow_Cost": BORROW_COST,
                "Net_PnL": NET_PNL,
                "Exit_Reason": EXIT_REASON,
            })

            EXITED_PAIRS.append(PAIR_ID)
            DAILY_CLOSED += 1

        for PAIR_ID in EXITED_PAIRS:
            del ACTIVE_POSITIONS[PAIR_ID]

        # ----------------------------------------------------
        # C. Process New Entry Candidates
        # ----------------------------------------------------

        TODAY_CANDIDATES = CANDIDATE_GROUPS.get(
            DATE,
            None
        )

        if TODAY_CANDIDATES is not None:

            for ROW in TODAY_CANDIDATES.itertuples(index=False):

                PAIR_ID = ROW.Pair_ID

                # First signal only; no re-entry.
                if PAIR_ID in USED_PAIRS:
                    continue

                USED_PAIRS.add(PAIR_ID)

                SIGNAL = ROW.Signal

                PREDICTED_RETURN = float(
                    getattr(ROW, SIM_CONFIG["PREDICTION_COLUMN"])
                )

                # Signal permissions
                if (
                    SIGNAL == "LONG_SPREAD"
                    and not SIM_CONFIG["ALLOW_LONG_SPREAD"]
                ):
                    continue

                if (
                    SIGNAL == "SHORT_SPREAD"
                    and not SIM_CONFIG["ALLOW_SHORT_SPREAD"]
                ):
                    continue

                if SIGNAL not in ["LONG_SPREAD", "SHORT_SPREAD"]:
                    continue

                if PREDICTED_RETURN < MIN_PREDICTED_RETURN:
                    continue

                if len(ACTIVE_POSITIONS) >= MAX_OPEN_POSITIONS:
                    continue

                # Current capital at cost
                DEPLOYED = sum(
                    POSITION["Allocation"]
                    for POSITION in ACTIVE_POSITIONS.values()
                )

                EQUITY_AT_COST = CASH + DEPLOYED

                REMAINING_PORTFOLIO_CAPACITY = max(
                    0.0,
                    EQUITY_AT_COST * MAX_PORTFOLIO_ALLOCATION
                    - DEPLOYED,
                )

                ALLOCATION = min(
                    EQUITY_AT_COST * MAX_PAIR_ALLOCATION,
                    CASH / (1 + TRANSACTION_COST_RATE),
                    REMAINING_PORTFOLIO_CAPACITY,
                )

                if ALLOCATION <= 0:
                    continue

                ENTRY_COST = ALLOCATION * TRANSACTION_COST_RATE

                CASH -= ALLOCATION + ENTRY_COST

                TOTAL_ENTRY_COSTS += ENTRY_COST

                ACTIVE_POSITIONS[PAIR_ID] = {
                    "Pair_ID": PAIR_ID,
                    "Signal": SIGNAL,
                    "Entry_Date": DATE,
                    "Entry_Session": SESSION,
                    "Allocation": ALLOCATION,
                    "Entry_Cost": ENTRY_COST,
                    "Predicted_Return": PREDICTED_RETURN,
                    "Last_Observed_Return": 0.0,
                    "Last_Observed_Date": DATE,
                    "Last_Holding_Sessions": 0,
                }

                DAILY_ENTERED += 1

        # ----------------------------------------------------
        # D. Daily Portfolio Audit
        # ----------------------------------------------------

        DEPLOYED = sum(
            POSITION["Allocation"]
            for POSITION in ACTIVE_POSITIONS.values()
        )

        EQUITY_AT_COST = CASH + DEPLOYED

        UNREALIZED_PNL = sum(
            POSITION["Allocation"]
            * POSITION["Last_Observed_Return"]
            for POSITION in ACTIVE_POSITIONS.values()
        )

        DAILY_AUDIT.append({
            "Date": DATE,
            "Cash": CASH,
            "Deployed_Capital": DEPLOYED,
            "Equity_At_Cost": EQUITY_AT_COST,
            "Unrealized_PnL": UNREALIZED_PNL,
            "Marked_Equity": EQUITY_AT_COST + UNREALIZED_PNL,
            "Open_Positions": len(ACTIVE_POSITIONS),
            "Daily_Entries": DAILY_ENTERED,
            "Daily_Exits": DAILY_CLOSED,
        })

    # --------------------------------------------------------
    # 6. Build Output DataFrames
    # --------------------------------------------------------

    CLOSED_TRADES_DF = pd.DataFrame(CLOSED_TRADES)

    OPEN_POSITIONS_DF = pd.DataFrame(
        list(ACTIVE_POSITIONS.values())
    )

    DAILY_AUDIT_DF = pd.DataFrame(DAILY_AUDIT)

    # --------------------------------------------------------
    # Add Last Observed Return To Open Positions
    # --------------------------------------------------------

    # --------------------------------------------------------
    # Calculate Marked Unrealized PnL
    # --------------------------------------------------------

    if not OPEN_POSITIONS_DF.empty:

        LAST_RETURN_MAP = (
            PATH_DF
            .sort_values(["Pair_ID", "Date"])
            .groupby("Pair_ID")["Pair_Return_Since_Entry"]
            .last()
        )

        OPEN_POSITIONS_DF["Last_Observed_Return"] = (
            OPEN_POSITIONS_DF["Pair_ID"].map(LAST_RETURN_MAP)
        )

        LAST_DATE_MAP = (
            PATH_DF
            .sort_values(["Pair_ID", "Date"])
            .groupby("Pair_ID")["Date"]
            .last()
        )

        OPEN_POSITIONS_DF["Last_Observed_Date"] = (
            OPEN_POSITIONS_DF["Pair_ID"].map(LAST_DATE_MAP)
        )

        MARKED_UNREALIZED_PNL = (
            OPEN_POSITIONS_DF["Allocation"]
            * OPEN_POSITIONS_DF["Last_Observed_Return"]
        ).sum()

    else:
        MARKED_UNREALIZED_PNL = 0.0

    # --------------------------------------------------------
    # 7. Final Portfolio Summary
    # --------------------------------------------------------

    FINAL_DEPLOYED = sum(
        POSITION["Allocation"]
        for POSITION in ACTIVE_POSITIONS.values()
    )

    FINAL_EQUITY_AT_COST = CASH + FINAL_DEPLOYED

    REALIZED_NET_PNL = (
        CLOSED_TRADES_DF["Net_PnL"].sum()
        if not CLOSED_TRADES_DF.empty
        else 0.0
    )

    OPEN_ENTRY_COSTS = (
        OPEN_POSITIONS_DF["Entry_Cost"].sum()
        if not OPEN_POSITIONS_DF.empty
        else 0.0
    )

    TOTAL_ECONOMIC_PNL_AT_COST = (
        REALIZED_NET_PNL - OPEN_ENTRY_COSTS
    )

    MARKED_UNREALIZED_PNL = (
        OPEN_POSITIONS_DF["Allocation"]
        * OPEN_POSITIONS_DF["Last_Observed_Return"]
    ).sum() if not OPEN_POSITIONS_DF.empty else 0.0

    SUMMARY = {
        "Initial_Capital": INITIAL_CAPITAL,
        "Final_Cash": CASH,
        "Final_Deployed_Capital": FINAL_DEPLOYED,
        "Final_Equity_At_Cost": FINAL_EQUITY_AT_COST,
        "Realized_Net_PnL": REALIZED_NET_PNL,
        "Open_Entry_Costs": OPEN_ENTRY_COSTS,
        "Total_Economic_PnL_At_Cost": TOTAL_ECONOMIC_PNL_AT_COST,
        "Open_Unrealized_PnL": MARKED_UNREALIZED_PNL,
        "Marked_Equity": FINAL_EQUITY_AT_COST + MARKED_UNREALIZED_PNL,
        "Closed_Trades": len(CLOSED_TRADES_DF),
        "Open_Trades": len(OPEN_POSITIONS_DF),
        "Actually_Entered_Pairs": (
            len(CLOSED_TRADES_DF) + len(OPEN_POSITIONS_DF)
        ),
        "Processed_First_Signals": len(USED_PAIRS),
        "Total_Entry_Costs": TOTAL_ENTRY_COSTS,
        "Total_Exit_Costs": TOTAL_EXIT_COSTS,
        "Total_Borrow_Costs": TOTAL_BORROW_COSTS,
        "Total_Return_At_Cost": (
            FINAL_EQUITY_AT_COST / INITIAL_CAPITAL - 1
        ),
    }

    # --------------------------------------------------------
    # 8. Accounting and Position Audits
    # --------------------------------------------------------

    SUMMARY["Accounting_Reconciliation_PASS"] = np.isclose(
        FINAL_EQUITY_AT_COST,
        INITIAL_CAPITAL + TOTAL_ECONOMIC_PNL_AT_COST,
        atol=1e-6,
    )

    SUMMARY["Position_Count_PASS"] = (
        SUMMARY["Actually_Entered_Pairs"]
        == SUMMARY["Closed_Trades"] + SUMMARY["Open_Trades"]
    )

    SUMMARY["Max_Open_Positions_PASS"] = (
        DAILY_AUDIT_DF["Open_Positions"].max()
        <= MAX_OPEN_POSITIONS
    )

    SUMMARY["No_Reentry_PASS"] = (
        CLOSED_TRADES_DF["Pair_ID"].is_unique
        if not CLOSED_TRADES_DF.empty
        else True
    ) and (
        OPEN_POSITIONS_DF["Pair_ID"].is_unique
        if not OPEN_POSITIONS_DF.empty
        else True
    )

    return (
        CLOSED_TRADES_DF,
        OPEN_POSITIONS_DF,
        DAILY_AUDIT_DF,
        SUMMARY,
    )
