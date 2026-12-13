"""Backtest support and performance analytics for Strategy 1.

The tested portfolio simulation and allocation functions remain in
strategies_scripts/portfolio_engine.py. This module provides metrics and
data-window preparation without duplicating that engine.
"""

import numpy as np
import pandas as pd


def build_backtest_price_window(
    rebalancing_schedule, price_data, validation_data
):
    """Build adjusted-close price panels for the selected validation period."""
    daily_prices = {}

    prices = price_data.copy()
    prices["Date"] = pd.to_datetime(prices["Date"])

    for horizon, schedule in rebalancing_schedule.items():
        selected_symbols = schedule["stocks"]["Original_Symbol"].unique()

        execution_dates = pd.to_datetime(
            schedule["stocks"]["Execution_Date"]
        )
        validation_dates = pd.to_datetime(
            validation_data[horizon]["datasets"]["validation"]["dates"]["Date"]
        )

        if execution_dates.empty or validation_dates.empty:
            raise ValueError(f"Empty execution or validation dates for {horizon}.")

        start_date = execution_dates.min()
        end_date = validation_dates.max()

        period_prices = prices[
            prices["Original_Symbol"].isin(selected_symbols)
            & prices["Date"].between(start_date, end_date)
        ]

        daily_prices[horizon] = (
            period_prices.pivot(
                index="Date",
                columns="Original_Symbol",
                values="Adj Close",
            ).sort_index()
        )

    return daily_prices


def calculate_performance_metrics(equity_curve, initial_capital):
    """Calculate return, volatility, Sharpe, drawdown, and daily statistics."""
    if equity_curve.empty or "Portfolio_Value" not in equity_curve:
        raise ValueError("equity_curve must contain Portfolio_Value observations.")
    if initial_capital <= 0:
        raise ValueError("initial_capital must be positive.")

    portfolio_value = equity_curve["Portfolio_Value"].astype(float).copy()
    if portfolio_value.isna().any() or (portfolio_value <= 0).any():
        raise ValueError("Portfolio values must be non-null and positive.")

    previous_values = portfolio_value.shift(1)
    previous_values.iloc[0] = initial_capital
    daily_returns = portfolio_value / previous_values - 1
    cumulative_returns = portfolio_value / initial_capital - 1

    trading_sessions = len(portfolio_value)
    total_return = portfolio_value.iloc[-1] / initial_capital - 1
    cagr = (portfolio_value.iloc[-1] / initial_capital) ** (
        252 / trading_sessions
    ) - 1

    daily_std = daily_returns.std(ddof=1)
    annualized_volatility = daily_std * np.sqrt(252)
    sharpe_ratio = (
        daily_returns.mean() / daily_std * np.sqrt(252)
        if pd.notna(daily_std) and daily_std > 0
        else np.nan
    )

    wealth_index = pd.concat([
        pd.Series([initial_capital]),
        portfolio_value.reset_index(drop=True),
    ], ignore_index=True)
    running_peak = wealth_index.cummax()
    drawdown_full = wealth_index / running_peak - 1
    drawdown = drawdown_full.iloc[1:].reset_index(drop=True)

    metrics = {
        "Initial Capital": initial_capital,
        "Final Portfolio Value": portfolio_value.iloc[-1],
        "Total Return": total_return,
        "CAGR": cagr,
        "Annualized Volatility": annualized_volatility,
        "Sharpe Ratio": sharpe_ratio,
        "Maximum Drawdown": drawdown_full.min(),
        "Positive Days": (daily_returns > 0).mean(),
        "Trading Sessions": trading_sessions,
        "Average Daily Return": daily_returns.mean(),
        "Best Daily Return": daily_returns.max(),
        "Worst Daily Return": daily_returns.min(),
    }

    return metrics, daily_returns, cumulative_returns, drawdown
