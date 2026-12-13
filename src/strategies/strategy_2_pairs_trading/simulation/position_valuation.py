# =============================================================================
# STRATEGY 2 — POSITION VALUATION AND EQUITY CURVE
# =============================================================================

import pandas as pd


# ============================================================
# STRATEGY 2 — DAILY POSITION VALUATION FUNCTION
# ============================================================

def BUILD_DAILY_POSITION_VALUATION(
    POSITIONS_DF,
    PRICE_MATRIX,
    PAIR_MAP_DF,
    EXPANDED_PATH_DF,
):
    POSITIONS = POSITIONS_DF.copy()

    POSITIONS = POSITIONS.merge(
        PAIR_MAP_DF,
        on="Pair_ID",
        how="left",
        validate="one_to_one",
    )

    POSITIONS["Entry_Date"] = pd.to_datetime(
        POSITIONS["Entry_Date"]
    )

    POSITIONS["Entry_Date"] = pd.to_datetime(
        POSITIONS["Entry_Date"]
    )

    POSITIONS["Exit_Date"] = pd.to_datetime(
        POSITIONS["Exit_Date"]
    )

    # Open positions have no actual exit date
    POSITIONS.loc[
        POSITIONS["Risk_Status"].eq("OPEN"),
        "Exit_Date"
    ] = pd.NaT

    ENTRY_RECORDS = []

    for ROW in POSITIONS.itertuples(index=False):
        ENTRY_RECORDS.append({
            "Pair_ID": ROW.Pair_ID,
            "Entry_Date": ROW.Entry_Date,
            "Entry_Price_A": PRICE_MATRIX.loc[
                ROW.Entry_Date, ROW.Symbol_A
            ],
            "Entry_Price_B": PRICE_MATRIX.loc[
                ROW.Entry_Date, ROW.Symbol_B
            ],
        })

    POSITIONS = POSITIONS.merge(
        pd.DataFrame(ENTRY_RECORDS),
        on=["Pair_ID", "Entry_Date"],
        how="left",
        validate="one_to_one",
    )

    MODEL_REFERENCE = (
        EXPANDED_PATH_DF
        .sort_values(["Pair_ID", "Date"])
        .drop_duplicates("Pair_ID")
        [["Pair_ID", "Entry_Beta", "Trade_Direction"]]
    )

    POSITIONS = POSITIONS.merge(
        MODEL_REFERENCE,
        on="Pair_ID",
        how="left",
        validate="one_to_one",
    )

    POSITION_PATHS = []

    for ROW in POSITIONS.itertuples(index=False):

        END_DATE = (
            ROW.Exit_Date
            if pd.notna(ROW.Exit_Date)
            else PRICE_MATRIX.index.max()
        )

        DATES = PRICE_MATRIX.index[
            (PRICE_MATRIX.index >= ROW.Entry_Date)
            & (PRICE_MATRIX.index <= END_DATE)
        ]

        PATH = pd.DataFrame({
            "Date": DATES,
            "Pair_ID": ROW.Pair_ID,
            "Entry_Date": ROW.Entry_Date,
            "Exit_Date": ROW.Exit_Date,
            "Entry_Price_A": ROW.Entry_Price_A,
            "Entry_Price_B": ROW.Entry_Price_B,
            "Entry_Beta": ROW.Entry_Beta,
            "Trade_Direction": ROW.Trade_Direction,
            "Allocation": ROW.Allocation,
            "Adj_Close_A": PRICE_MATRIX.loc[
                DATES, ROW.Symbol_A
            ].to_numpy(),
            "Adj_Close_B": PRICE_MATRIX.loc[
                DATES, ROW.Symbol_B
            ].to_numpy(),
        })

        PATH["Return_A"] = (
            PATH["Adj_Close_A"] / PATH["Entry_Price_A"] - 1
        )

        PATH["Return_B"] = (
            PATH["Adj_Close_B"] / PATH["Entry_Price_B"] - 1
        )

        PATH["Pair_Return_Since_Entry"] = (
            PATH["Trade_Direction"]
            * (
                PATH["Return_A"]
                - PATH["Entry_Beta"] * PATH["Return_B"]
            )
            / (1 + PATH["Entry_Beta"].abs())
        )

        PATH["Unrealized_PnL"] = (
            PATH["Allocation"]
            * PATH["Pair_Return_Since_Entry"]
        )

        POSITION_PATHS.append(PATH)

    if not POSITION_PATHS:
        return pd.DataFrame()

    return pd.concat(
        POSITION_PATHS,
        ignore_index=True,
    )


# ============================================================
# STRATEGY 2 — DAILY EQUITY CURVE FUNCTION
# ============================================================

def BUILD_DAILY_EQUITY_CURVE(
    POSITIONS_DF,
    TRADES_DF,
    DAILY_PATH_DF,
    TRADING_DATES,
    INITIAL_CAPITAL,
):
    POSITIONS = POSITIONS_DF.copy()
    TRADES = TRADES_DF.copy()
    PATH = DAILY_PATH_DF.copy()

    POSITIONS["Entry_Date"] = pd.to_datetime(POSITIONS["Entry_Date"])
    POSITIONS["Exit_Date"] = pd.to_datetime(POSITIONS["Exit_Date"])
    TRADES["Exit_Date"] = pd.to_datetime(TRADES["Exit_Date"])
    PATH["Date"] = pd.to_datetime(PATH["Date"])

    # Open positions must not have an actual exit date
    POSITIONS.loc[
        POSITIONS["Risk_Status"].eq("OPEN"),
        "Exit_Date"
    ] = pd.NaT

    TRADING_DATES = pd.DatetimeIndex(TRADING_DATES)

    # --------------------------------------------------------
    # Cash flows
    # --------------------------------------------------------

    ENTRY_FLOWS = (
        POSITIONS.groupby("Entry_Date")["Allocation"]
        .sum()
    )

    EXIT_FLOWS = (
        TRADES.assign(
            Exit_Proceeds=TRADES["Allocation"] + TRADES["Net_PnL"]
        )
        .groupby("Exit_Date")["Exit_Proceeds"]
        .sum()
    )

    CASH_FLOWS = pd.DataFrame(index=TRADING_DATES)

    CASH_FLOWS["Entries"] = ENTRY_FLOWS.reindex(
        TRADING_DATES, fill_value=0.0
    )

    CASH_FLOWS["Exits"] = EXIT_FLOWS.reindex(
        TRADING_DATES, fill_value=0.0
    )

    CASH = (
        INITIAL_CAPITAL
        + (CASH_FLOWS["Exits"] - CASH_FLOWS["Entries"]).cumsum()
    )

    # --------------------------------------------------------
    # Active deployed capital
    # --------------------------------------------------------

    DEPLOYED_CAPITAL = pd.Series(0.0, index=TRADING_DATES)

    for ROW in POSITIONS.itertuples(index=False):

        ACTIVE_DATES = TRADING_DATES[
            (TRADING_DATES >= ROW.Entry_Date)
            & (
                pd.isna(ROW.Exit_Date)
                | (TRADING_DATES < ROW.Exit_Date)
            )
        ]

        DEPLOYED_CAPITAL.loc[ACTIVE_DATES] += ROW.Allocation

    # --------------------------------------------------------
    # Daily unrealized PnL
    # --------------------------------------------------------

    ACTIVE_PATH = PATH[
        PATH["Exit_Date"].isna()
        | (PATH["Date"] < PATH["Exit_Date"])
    ].copy()

    DAILY_UNREALIZED = (
        ACTIVE_PATH.groupby("Date")["Unrealized_PnL"]
        .sum()
        .reindex(TRADING_DATES, fill_value=0.0)
    )

    # --------------------------------------------------------
    # Equity — realized PnL is already included in cash
    # --------------------------------------------------------

    EQUITY = (
        CASH
        + DEPLOYED_CAPITAL
        + DAILY_UNREALIZED
    )

    EQUITY_CURVE_DF = pd.DataFrame({
        "Date": TRADING_DATES,
        "Cash": CASH.to_numpy(),
        "Deployed_Capital": DEPLOYED_CAPITAL.to_numpy(),
        "Unrealized_PnL": DAILY_UNREALIZED.to_numpy(),
        "Equity": EQUITY.to_numpy(),
    })

    EQUITY_CURVE_DF["Daily_Return"] = (
        EQUITY_CURVE_DF["Equity"].pct_change().fillna(0.0)
    )

    EQUITY_CURVE_DF["Cumulative_Return"] = (
        EQUITY_CURVE_DF["Equity"] / INITIAL_CAPITAL - 1
    )

    return EQUITY_CURVE_DF