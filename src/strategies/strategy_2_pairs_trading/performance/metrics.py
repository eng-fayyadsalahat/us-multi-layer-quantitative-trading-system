# =============================================================================
# STRATEGY 2 — PERFORMANCE METRICS
# =============================================================================

import numpy as np
import pandas as pd


# =============================================================================
# 1. CLOSED TRADES PERFORMANCE
# Source: Notebook Cell 106
# =============================================================================

def CALCULATE_TRADE_PERFORMANCE(
    TRADES_DF,
    STRATEGY_NAME,
    INITIAL_CAPITAL
):

    NET_PNL = TRADES_DF["Net_PnL"].astype(float)
    GROSS_PNL = TRADES_DF["Gross_PnL"].astype(float)

    WINNING_TRADES = NET_PNL[NET_PNL > 0]
    LOSING_TRADES = NET_PNL[NET_PNL < 0]

    TOTAL_PROFIT = WINNING_TRADES.sum()
    TOTAL_LOSS = abs(LOSING_TRADES.sum())

    PROFIT_FACTOR = (
        TOTAL_PROFIT / TOTAL_LOSS
        if TOTAL_LOSS > 0
        else float("inf")
    )

    METRICS = {
        "Strategy": STRATEGY_NAME,
        "Closed_Trades": len(TRADES_DF),
        "Winning_Trades": int((NET_PNL > 0).sum()),
        "Losing_Trades": int((NET_PNL < 0).sum()),
        "Win_Rate": (NET_PNL > 0).mean() if len(NET_PNL) else 0.0,
        "Total_Gross_PnL": GROSS_PNL.sum(),
        "Total_Net_PnL": NET_PNL.sum(),
        "Average_Net_PnL": NET_PNL.mean() if len(NET_PNL) else 0.0,
        "Average_Win": WINNING_TRADES.mean() if len(WINNING_TRADES) else 0.0,
        "Average_Loss": LOSING_TRADES.mean() if len(LOSING_TRADES) else 0.0,
        "Profit_Factor": PROFIT_FACTOR,
        "Average_Holding_Sessions": (
            TRADES_DF["Holding_Sessions"].mean()
            if len(TRADES_DF) else 0.0
        ),
        "Return_On_Initial_Capital": NET_PNL.sum() / INITIAL_CAPITAL,
    }

    return METRICS


# =============================================================================
# 2. PRELIMINARY EQUITY PERFORMANCE
# Source: Notebook Cell 118
# =============================================================================

def CALCULATE_EQUITY_PERFORMANCE(
    AUDIT_DF,
    INITIAL_CAPITAL=100000.0
):

    EQUITY_DF = (
        AUDIT_DF[["Date", "Marked_Equity"]]
        .copy()
        .sort_values("Date")
        .drop_duplicates("Date")
        .reset_index(drop=True)
    )

    EQUITY_DF["Date"] = pd.to_datetime(EQUITY_DF["Date"])
    EQUITY_DF["Daily_Return"] = EQUITY_DF["Marked_Equity"].pct_change()

    EQUITY_DF["Drawdown"] = (
        EQUITY_DF["Marked_Equity"]
        / EQUITY_DF["Marked_Equity"].cummax()
    ) - 1

    DAILY_RETURNS = EQUITY_DF["Daily_Return"].dropna()

    TOTAL_RETURN = (
        EQUITY_DF["Marked_Equity"].iloc[-1] / INITIAL_CAPITAL
    ) - 1

    ELAPSED_DAYS = (
        EQUITY_DF["Date"].iloc[-1] - EQUITY_DF["Date"].iloc[0]
    ).days

    CAGR = (
        (EQUITY_DF["Marked_Equity"].iloc[-1] / INITIAL_CAPITAL)
        ** (365.25 / ELAPSED_DAYS)
    ) - 1 if ELAPSED_DAYS > 0 else np.nan

    SHARPE = (
        DAILY_RETURNS.mean() / DAILY_RETURNS.std() * np.sqrt(252)
        if DAILY_RETURNS.std() > 0 else np.nan
    )

    ROLLING_21D = EQUITY_DF["Marked_Equity"].pct_change(21)
    ROLLING_63D = EQUITY_DF["Marked_Equity"].pct_change(63)

    METRICS = {
        "Trading_Sessions": len(EQUITY_DF),
        "Start_Date": EQUITY_DF["Date"].iloc[0],
        "End_Date": EQUITY_DF["Date"].iloc[-1],
        "Initial_Capital": INITIAL_CAPITAL,
        "Final_Marked_Equity": EQUITY_DF["Marked_Equity"].iloc[-1],
        "Total_Return": TOTAL_RETURN,
        "CAGR": CAGR,
        "Annualized_Sharpe": SHARPE,
        "Maximum_Drawdown": EQUITY_DF["Drawdown"].min(),
        "Best_21D_Rolling_Return": ROLLING_21D.max(),
        "Worst_21D_Rolling_Return": ROLLING_21D.min(),
        "Best_63D_Rolling_Return": ROLLING_63D.max(),
        "Worst_63D_Rolling_Return": ROLLING_63D.min(),
    }

    return METRICS, EQUITY_DF


# =============================================================================
# 3. PERFORMANCE METRICS ENGINE
# Source: Notebook Cell 164
# =============================================================================

def CALCULATE_PERFORMANCE_METRICS(
    EQUITY_CURVE_DF,
    INITIAL_CAPITAL,
    TRADING_DAYS=252,
):

    DF = EQUITY_CURVE_DF.copy()
    DF["Date"] = pd.to_datetime(DF["Date"])
    DF = DF.sort_values("Date").reset_index(drop=True)

    EQUITY = DF["Equity"].astype(float)
    DAILY_RETURNS = EQUITY.pct_change().dropna()

    TOTAL_SESSIONS = len(DF) - 1
    TOTAL_RETURN = EQUITY.iloc[-1] / INITIAL_CAPITAL - 1

    CAGR = (
        (EQUITY.iloc[-1] / INITIAL_CAPITAL)
        ** (TRADING_DAYS / TOTAL_SESSIONS) - 1
        if TOTAL_SESSIONS > 0 and EQUITY.iloc[-1] > 0
        else np.nan
    )

    ANNUALIZED_VOLATILITY = (
        DAILY_RETURNS.std(ddof=1) * np.sqrt(TRADING_DAYS)
        if len(DAILY_RETURNS) > 1
        else np.nan
    )

    SHARPE_RATIO = (
        DAILY_RETURNS.mean() / DAILY_RETURNS.std(ddof=1)
        * np.sqrt(TRADING_DAYS)
        if len(DAILY_RETURNS) > 1
        and DAILY_RETURNS.std(ddof=1) > 0
        else np.nan
    )

    RUNNING_PEAK = EQUITY.cummax()
    DRAWDOWN = EQUITY / RUNNING_PEAK - 1

    DF["Drawdown"] = DRAWDOWN
    DF["Rolling_Return_21D"] = EQUITY.pct_change(21)
    DF["Rolling_Return_63D"] = EQUITY.pct_change(63)

    METRICS = {
        "Initial_Capital": INITIAL_CAPITAL,
        "Final_Equity": EQUITY.iloc[-1],
        "Total_Return": TOTAL_RETURN,
        "CAGR": CAGR,
        "Annualized_Volatility": ANNUALIZED_VOLATILITY,
        "Sharpe_Ratio": SHARPE_RATIO,
        "Maximum_Drawdown": DRAWDOWN.min(),
        "Positive_Days_Pct": (DAILY_RETURNS > 0).mean(),
        "Negative_Days_Pct": (DAILY_RETURNS < 0).mean(),
        "Average_Daily_Return": DAILY_RETURNS.mean(),
        "Best_Day_Return": DAILY_RETURNS.max(),
        "Worst_Day_Return": DAILY_RETURNS.min(),
        "Trading_Sessions": len(DF),
        "Performance_Observations": TOTAL_SESSIONS,
        "Start_Date": DF["Date"].iloc[0],
        "End_Date": DF["Date"].iloc[-1],
    }

    return METRICS, DF