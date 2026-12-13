"""Reusable portfolio engine for Strategy 1."""

import numpy as np
import pandas as pd

# Default simulation settings
INITIAL_INVESTMENT = 10_000.0
TRANSACTION_COST = 0.001
SLIPPAGE = 0.0005

def build_inverse_volatility_weights(
    selections,
    price_matrix,
    lookback=63,
    max_stock_weight=0.20,
):
    """
    Build portfolio weights using historical inverse volatility.

    Parameters
    ----------
    selections : DataFrame
        Selected stocks with Date, Execution_Date, Original_Symbol.

    price_matrix : DataFrame
        Adjusted closing prices.
        Index = trading dates, Columns = stock symbols.

    lookback : int
        Number of historical trading sessions used to estimate volatility.

    max_stock_weight : float
        Maximum permitted weight per stock.

    Returns
    -------
    DataFrame
        Copy of selections with volatility and portfolio weight columns.
    """

    required_columns = [
        "Date",
        "Execution_Date",
        "Original_Symbol",
    ]

    result = selections.copy()

    missing_columns = [
        col for col in required_columns
        if col not in result.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing selection columns: {missing_columns}"
        )

    if not isinstance(price_matrix, pd.DataFrame):
        raise TypeError("price_matrix must be a pandas DataFrame.")

    if lookback < 2:
        raise ValueError("lookback must be at least 2.")

    if not 0 < max_stock_weight <= 1:
        raise ValueError("Invalid max_stock_weight.")

    prices = price_matrix.copy()
    prices.index = pd.to_datetime(prices.index)
    prices = prices.sort_index()

    result["Execution_Date"] = pd.to_datetime(
        result["Execution_Date"]
    )

    result["Historical_Volatility"] = np.nan
    result["Portfolio_Weight"] = 0.0

    def apply_weight_cap(raw_weights):

        raw_weights = np.asarray(raw_weights, dtype=float)
        weights = np.zeros(len(raw_weights), dtype=float)
        remaining = np.ones(len(raw_weights), dtype=bool)

        while remaining.any():

            remaining_weight = 1.0 - weights.sum()
            remaining_raw = raw_weights[remaining]

            proposed = (
                remaining_raw / remaining_raw.sum()
            ) * remaining_weight

            over_limit = proposed > max_stock_weight + 1e-12

            if not over_limit.any():
                weights[remaining] = proposed
                break

            remaining_indices = np.flatnonzero(remaining)
            capped_indices = remaining_indices[over_limit]

            weights[capped_indices] = max_stock_weight
            remaining[capped_indices] = False

        return weights

    for execution_date, group in result.groupby("Execution_Date"):

        symbols = group["Original_Symbol"].tolist()

        # Strictly exclude execution date and all future observations.
        historical_prices = prices.loc[
            prices.index < execution_date,
            [s for s in symbols if s in prices.columns],
        ].tail(lookback + 1)

        historical_returns = historical_prices.pct_change(
            fill_method=None
        )

        volatility = historical_returns.std(
            ddof=1
        )

        volatility = volatility.reindex(symbols)

        valid_volatility = volatility[
            np.isfinite(volatility) & (volatility > 0)
        ]

        # Use median historical volatility for unavailable estimates.
        fallback_volatility = (
            valid_volatility.median()
            if not valid_volatility.empty
            else 1.0
        )

        volatility = volatility.where(
            np.isfinite(volatility) & (volatility > 0),
            fallback_volatility,
        )

        inverse_volatility = 1.0 / volatility.to_numpy(
            dtype=float
        )

        raw_weights = (
            inverse_volatility / inverse_volatility.sum()
        )

        final_weights = apply_weight_cap(raw_weights)

        result.loc[group.index, "Historical_Volatility"] = (
            volatility.to_numpy()
        )

        result.loc[group.index, "Portfolio_Weight"] = final_weights

    return result




def apply_rank_based_weights(
    schedule,
    max_stock_weight=0.20,
):
    """
    Assign portfolio weights based on predicted attractiveness ranks.
    Equal predictions receive equal weights.
    """

    result = schedule.copy()

    prediction_column = next(
        (
            col for col in result.columns
            if col.startswith("Predicted_Attractiveness_")
        ),
        None,
    )

    if prediction_column is None:
        raise ValueError("Prediction column not found.")

    if not 0 < max_stock_weight <= 1:
        raise ValueError("Invalid maximum stock weight.")

    result["Portfolio_Weight"] = 0.0

    for execution_date, group in result.groupby("Execution_Date"):

        scores = group[prediction_column]

        ranks = scores.rank(
            ascending=False,
            method="average",
        )

        raw_weights = len(group) + 1 - ranks
        weights = raw_weights / raw_weights.sum()

        # Iterative maximum-weight constraint.
        weights = weights.to_numpy(dtype=float)
        capped_weights = np.zeros(len(weights), dtype=float)
        remaining = np.ones(len(weights), dtype=bool)

        while remaining.any():

            remaining_weight = 1.0 - capped_weights.sum()
            remaining_raw = weights[remaining]

            proposed = (
                remaining_raw / remaining_raw.sum()
            ) * remaining_weight

            over_limit = proposed > max_stock_weight

            if not over_limit.any():
                capped_weights[remaining] = proposed
                break

            remaining_indices = np.flatnonzero(remaining)
            capped_indices = remaining_indices[over_limit]

            capped_weights[capped_indices] = max_stock_weight
            remaining[capped_indices] = False

        result.loc[group.index, "Portfolio_Weight"] = capped_weights

    return result




def vectorized_portfolio_simulation(
    horizon,
    rebalancing_schedule,
    price_data,
    daily_prices,
    initial_capital=INITIAL_INVESTMENT,
    transaction_cost=TRANSACTION_COST,
    slippage=SLIPPAGE,
    trading_days_per_year=252,
):
    """
    Vectorized portfolio simulation for Strategy 1.

    Execution:
        - Signals are generated before the execution session.
        - Trades are executed at Adjusted_Open.
        - Holdings remain fixed between rebalancing dates.
        - Portfolio valuation uses Adjusted Close.
        - Transaction costs and slippage are charged on traded notional.

    Returns:
        Dictionary containing:
            equity_curve
            trades
            metrics
            audit
    """

    # -------------------------------------------------------------------------
    # 1. Validate inputs
    # -------------------------------------------------------------------------
    required_schedule_columns = {
        "Execution_Date",
        "Original_Symbol",
    }

    required_price_columns = {
        "Date",
        "Original_Symbol",
        "Adjusted_Open",
    }

    if not required_schedule_columns.issubset(rebalancing_schedule[horizon]["stocks"].columns):
        raise ValueError("Required rebalancing schedule columns are missing.")

    if not required_price_columns.issubset(price_data.columns):
        raise ValueError("Required price_data columns are missing.")

    if not isinstance(daily_prices, pd.DataFrame):
        raise TypeError("daily_prices must be a pandas DataFrame.")

    schedule = rebalancing_schedule[horizon]["stocks"].copy()
    prices = price_data.copy()
    close_prices = daily_prices.copy()

    schedule["Execution_Date"] = pd.to_datetime(
        schedule["Execution_Date"]
    ).dt.normalize()

    prices["Date"] = pd.to_datetime(prices["Date"]).dt.normalize()

    close_prices.index = pd.to_datetime(
        close_prices.index
    ).normalize()

    close_prices = close_prices.sort_index()

    if close_prices.index.has_duplicates:
        raise ValueError("Duplicate dates found in daily_prices.")

    if prices.duplicated(["Date", "Original_Symbol"]).any():
        raise ValueError("Duplicate Date-Symbol rows found in price_data.")

    if schedule.duplicated(
        ["Execution_Date", "Original_Symbol"]
    ).any():
        raise ValueError("Duplicate stocks found within an execution date.")

    if schedule.empty or close_prices.empty:
        raise ValueError("Schedule or daily price data is empty.")

    # -------------------------------------------------------------------------
    # 2. Prepare symbols and price matrices
    # -------------------------------------------------------------------------
    symbols = sorted(
        set(schedule["Original_Symbol"].astype(str))
    )

    schedule["Original_Symbol"] = schedule["Original_Symbol"].astype(str)
    prices["Original_Symbol"] = prices["Original_Symbol"].astype(str)
    close_prices.columns = close_prices.columns.astype(str)

    open_matrix = (
        prices.pivot(
            index="Date",
            columns="Original_Symbol",
            values="Adjusted_Open",
        )
        .reindex(index=close_prices.index, columns=symbols)
    )

    close_matrix = close_prices.reindex(columns=symbols)

    dates = close_matrix.index
    n_symbols = len(symbols)

    open_array = open_matrix.to_numpy(dtype=np.float64)
    close_array = close_matrix.to_numpy(dtype=np.float64)

    symbol_to_position = {
        symbol: position
        for position, symbol in enumerate(symbols)
    }

    # -------------------------------------------------------------------------
    # 3. Prepare rebalancing events
    # -------------------------------------------------------------------------
    if "Portfolio_Weight" in schedule.columns:
        weight_column = "Portfolio_Weight"
    else:
        weight_column = None

    execution_events = {}

    for execution_date, group in schedule.groupby("Execution_Date"):

        if execution_date not in dates:
            raise ValueError(
                f"Execution date {execution_date.date()} "
                "is missing from daily price data."
            )

        event_weights = np.zeros(n_symbols, dtype=np.float64)

        if weight_column is None:
            weights = np.full(
                len(group),
                1.0 / len(group),
                dtype=np.float64,
            )
        else:
            weights = group[weight_column].to_numpy(dtype=np.float64)

        if not np.isfinite(weights).all():
            raise ValueError("Invalid portfolio weights detected.")

        if (weights < 0).any():
            raise ValueError("Negative portfolio weights are not supported.")

        if weights.sum() <= 0 or weights.sum() > 1.000001:
            raise ValueError(
                f"Invalid total portfolio weight on {execution_date.date()}."
            )

        for symbol, weight in zip(group["Original_Symbol"], weights):
            event_weights[symbol_to_position[symbol]] = weight

        execution_events[execution_date] = event_weights

    # -------------------------------------------------------------------------
    # 4. Initialize portfolio state
    # -------------------------------------------------------------------------
    shares = np.zeros(n_symbols, dtype=np.float64)
    cash = float(initial_capital)

    cost_rate = float(transaction_cost + slippage)

    equity_records = []
    trade_records = []

    total_transaction_costs = 0.0
    total_traded_notional = 0.0
    executed_rebalances = 0
    max_positions = 0

    previous_equity = float(initial_capital)

    # -------------------------------------------------------------------------
    # 5. Sequential portfolio simulation
    #    Vectorized across all stocks within each trading session.
    # -------------------------------------------------------------------------
    for date_position, current_date in enumerate(dates):

        current_open = open_array[date_position]
        current_close = close_array[date_position]

        held_mask = shares > 1e-12

        # Validate opening prices for existing holdings.
        if held_mask.any():
            if not np.isfinite(current_open[held_mask]).all():
                raise ValueError(
                    f"Missing Adjusted_Open for existing holdings "
                    f"on {current_date.date()}."
                )

            if (current_open[held_mask] <= 0).any():
                raise ValueError(
                    f"Invalid opening price on {current_date.date()}."
                )

        # Portfolio value at the current session open,
        # before any scheduled rebalancing.
        current_dollars = np.zeros(n_symbols, dtype=np.float64)

        current_dollars[held_mask] = (
            shares[held_mask] * current_open[held_mask]
        )

        equity_at_open = cash + current_dollars.sum()

        # ---------------------------------------------------------------------
        # 5A. Execute scheduled rebalancing at Adjusted_Open
        # ---------------------------------------------------------------------
        if current_date in execution_events:

            target_weights = execution_events[current_date]

            target_mask = target_weights > 0

            if not np.isfinite(current_open[target_mask]).all():
                raise ValueError(
                    f"Missing Adjusted_Open for target holdings "
                    f"on {current_date.date()}."
                )

            if (current_open[target_mask] <= 0).any():
                raise ValueError(
                    f"Invalid target execution price on {current_date.date()}."
                )

            if equity_at_open <= 0:
                raise ValueError(
                    f"Non-positive portfolio value on {current_date.date()}."
                )

            # Iteratively account for transaction costs when determining
            # the amount available for new positions.
            allocation_scale = 1.0

            for _ in range(50):

                target_dollars = (
                    equity_at_open
                    * allocation_scale
                    * target_weights
                )

                traded_notional = np.abs(
                    target_dollars - current_dollars
                ).sum()

                estimated_cost = traded_notional * cost_rate

                updated_scale = max(
                    (equity_at_open - estimated_cost) / equity_at_open,
                    0.0,
                )

                if abs(updated_scale - allocation_scale) < 1e-12:
                    allocation_scale = updated_scale
                    break

                allocation_scale = updated_scale

            # Final target allocation and costs.
            target_dollars = (
                equity_at_open
                * allocation_scale
                * target_weights
            )

            traded_notional = np.abs(
                target_dollars - current_dollars
            ).sum()

            execution_cost = traded_notional * cost_rate

            new_shares = np.zeros(n_symbols, dtype=np.float64)

            new_shares[target_mask] = (
                target_dollars[target_mask]
                / current_open[target_mask]
            )

            # Record executed buys and sells.
            share_changes = new_shares - shares

            changed_positions = np.flatnonzero(
                np.abs(share_changes) > 1e-12
            )

            for position in changed_positions:

                quantity = share_changes[position]
                trade_notional = abs(quantity) * current_open[position]

                trade_records.append({
                    "Date": current_date,
                    "Horizon": horizon,
                    "Original_Symbol": symbols[position],
                    "Side": "BUY" if quantity > 0 else "SELL",
                    "Quantity": abs(quantity),
                    "Execution_Price": current_open[position],
                    "Traded_Notional": trade_notional,
                    "Transaction_Cost": trade_notional * cost_rate,
                })

            # Update cash and holdings after execution.
            shares = new_shares

            cash = (
                equity_at_open
                - target_dollars.sum()
                - execution_cost
            )

            total_transaction_costs += execution_cost
            total_traded_notional += traded_notional
            executed_rebalances += 1

        # ---------------------------------------------------------------------
        # 5B. End-of-session portfolio valuation at Adjusted_Close
        # ---------------------------------------------------------------------
        held_mask = shares > 1e-12

        if held_mask.any():

            if not np.isfinite(current_close[held_mask]).all():
                raise ValueError(
                    f"Missing Adjusted_Close for existing holdings "
                    f"on {current_date.date()}."
                )

            if (current_close[held_mask] <= 0).any():
                raise ValueError(
                    f"Invalid closing price on {current_date.date()}."
                )

        holdings_value = np.sum(
            shares[held_mask] * current_close[held_mask]
        )

        portfolio_value = cash + holdings_value

        if not np.isfinite(portfolio_value) or portfolio_value <= 0:
            raise ValueError(
                f"Invalid portfolio value on {current_date.date()}."
            )

        daily_return = (
            portfolio_value / previous_equity
        ) - 1.0

        current_positions = int(held_mask.sum())

        max_positions = max(
            max_positions,
            current_positions,
        )

        equity_records.append({
            "Date": current_date,
            "Horizon": horizon,
            "Cash": cash,
            "Holdings_Value": holdings_value,
            "Portfolio_Value": portfolio_value,
            "Daily_Return": daily_return,
            "Open_Equity": equity_at_open,
            "Active_Positions": current_positions,
        })

        previous_equity = portfolio_value

    # -------------------------------------------------------------------------
    # 6. Build output DataFrames
    # -------------------------------------------------------------------------
    equity_curve = pd.DataFrame(equity_records)

    trades_df = pd.DataFrame(
        trade_records,
        columns=[
            "Date",
            "Horizon",
            "Original_Symbol",
            "Side",
            "Quantity",
            "Execution_Price",
            "Traded_Notional",
            "Transaction_Cost",
        ],
    )

    # -------------------------------------------------------------------------
    # 7. Calculate portfolio performance metrics
    # -------------------------------------------------------------------------
    equity_values = equity_curve["Portfolio_Value"]

    daily_returns = equity_curve["Daily_Return"]

    total_return = (
        equity_values.iloc[-1] / initial_capital
    ) - 1.0

    n_sessions = len(equity_curve)

    cagr = (
        (equity_values.iloc[-1] / initial_capital)
        ** (trading_days_per_year / n_sessions)
    ) - 1.0

    annualized_volatility = (
        daily_returns.std(ddof=1)
        * np.sqrt(trading_days_per_year)
    )

    sharpe_ratio = (
        daily_returns.mean()
        / daily_returns.std(ddof=1)
        * np.sqrt(trading_days_per_year)
        if daily_returns.std(ddof=1) > 0
        else np.nan
    )

    equity_with_initial = pd.concat([
        pd.Series([initial_capital]),
        equity_values.reset_index(drop=True),
    ], ignore_index=True)

    running_peak = equity_with_initial.cummax()

    drawdowns = (
        equity_with_initial / running_peak
    ) - 1.0

    max_drawdown = drawdowns.min()

    metrics = {
        "Horizon": horizon,
        "Initial Capital": float(initial_capital),
        "Final Portfolio Value": float(equity_values.iloc[-1]),
        "Total Profit": float(equity_values.iloc[-1] - initial_capital),
        "Total Return (%)": float(total_return * 100),
        "CAGR (%)": float(cagr * 100),
        "Annualized Volatility (%)": float(annualized_volatility * 100),
        "Sharpe Ratio": float(sharpe_ratio),
        "Maximum Drawdown (%)": float(max_drawdown * 100),
        "Positive Days (%)": float((daily_returns > 0).mean() * 100),
        "Trading Sessions": int(n_sessions),
        "Executed Rebalances": int(executed_rebalances),
        "Executed Trades": int(len(trades_df)),
        "Maximum Concurrent Positions": int(max_positions),
        "Total Traded Notional": float(total_traded_notional),
        "Total Transaction Costs": float(total_transaction_costs),
    }

    # -------------------------------------------------------------------------
    # 8. Audit information
    # -------------------------------------------------------------------------
    audit = {
        "Horizon": horizon,
        "Simulation_Status": "PASS",
        "Initial_Capital": float(initial_capital),
        "Price_Valuation": "Adjusted_Close",
        "Execution_Price": "Adjusted_Open",
        "Holdings_Method": "Fixed_Shares_Between_Rebalances",
        "Capital_Reinvestment": True,
        "Transaction_Cost_Included": True,
        "Slippage_Included": True,
        "Daily_Rebalancing": False,
        "Rebalancing_Events": int(executed_rebalances),
        "Trading_Sessions": int(n_sessions),
    }

    return {
        "equity_curve": equity_curve,
        "trades": trades_df,
        "metrics": metrics,
        "audit": audit,
    }




def run_stop_loss_simulation(
    horizon,
    rebalancing_schedule,
    price_data,
    daily_prices,
    stop_loss_pct,
    initial_capital=INITIAL_INVESTMENT,
    transaction_cost=TRANSACTION_COST,
    slippage=SLIPPAGE,
    trading_days_per_year=252,
):
    """
    Stop-loss portfolio simulation for Strategy 1.

    Stop-loss methodology:
        - Monitor adjusted closing prices.
        - Trigger when close <= average entry price * (1 - stop_loss_pct).
        - Execute the exit at the next available session's Adjusted_Open.
        - Keep stop-loss proceeds in cash until the next rebalance.
        - A scheduled rebalance supersedes pending stop-loss exits.

    Holdings:
        - Fixed share quantities between rebalancing events.
        - Equal or schedule-provided target weights.
        - Daily portfolio valuation at Adjusted_Close.
    """

    # -------------------------------------------------------------------------
    # 1. Validate inputs
    # -------------------------------------------------------------------------
    if not 0 < stop_loss_pct < 1:
        raise ValueError("stop_loss_pct must be between 0 and 1.")

    schedule = rebalancing_schedule[horizon]["stocks"].copy()
    prices = price_data.copy()
    close_prices = daily_prices.copy()

    required_schedule_columns = {
        "Execution_Date",
        "Original_Symbol",
    }

    required_price_columns = {
        "Date",
        "Original_Symbol",
        "Adjusted_Open",
    }

    if not required_schedule_columns.issubset(schedule.columns):
        raise ValueError("Required schedule columns are missing.")

    if not required_price_columns.issubset(prices.columns):
        raise ValueError("Required price columns are missing.")

    schedule["Execution_Date"] = pd.to_datetime(
        schedule["Execution_Date"]
    ).dt.normalize()

    prices["Date"] = pd.to_datetime(prices["Date"]).dt.normalize()

    schedule["Original_Symbol"] = schedule["Original_Symbol"].astype(str)
    prices["Original_Symbol"] = prices["Original_Symbol"].astype(str)

    close_prices.index = pd.to_datetime(close_prices.index).normalize()
    close_prices.columns = close_prices.columns.astype(str)
    close_prices = close_prices.sort_index()

    if schedule.empty or close_prices.empty:
        raise ValueError("Schedule or price data is empty.")

    if prices.duplicated(["Date", "Original_Symbol"]).any():
        raise ValueError("Duplicate Date-Symbol rows found in price_data.")

    if close_prices.index.has_duplicates:
        raise ValueError("Duplicate dates found in daily_prices.")

    if schedule.duplicated(
        ["Execution_Date", "Original_Symbol"]
    ).any():
        raise ValueError("Duplicate stocks found within an execution date.")

    # -------------------------------------------------------------------------
    # 2. Build price matrices
    # -------------------------------------------------------------------------
    symbols = sorted(set(schedule["Original_Symbol"]))
    dates = close_prices.index

    open_matrix = (
        prices.pivot(
            index="Date",
            columns="Original_Symbol",
            values="Adjusted_Open",
        )
        .reindex(index=dates, columns=symbols)
    )

    close_matrix = close_prices.reindex(columns=symbols)

    open_array = open_matrix.to_numpy(dtype=np.float64)
    close_array = close_matrix.to_numpy(dtype=np.float64)

    symbol_to_position = {
        symbol: i for i, symbol in enumerate(symbols)
    }

    # -------------------------------------------------------------------------
    # 3. Prepare target allocations
    # -------------------------------------------------------------------------
    weight_column = (
        "Portfolio_Weight"
        if "Portfolio_Weight" in schedule.columns
        else None
    )

    execution_events = {}

    for execution_date, group in schedule.groupby("Execution_Date"):

        if execution_date not in dates:
            raise ValueError(
                f"Execution date {execution_date.date()} "
                "is missing from price data."
            )

        if weight_column is None:
            event_weights = np.full(
                len(group),
                1.0 / len(group),
                dtype=np.float64,
            )
        else:
            event_weights = group[weight_column].to_numpy(
                dtype=np.float64
            )

        if (
            not np.isfinite(event_weights).all()
            or (event_weights < 0).any()
            or event_weights.sum() <= 0
            or event_weights.sum() > 1.000001
        ):
            raise ValueError(
                f"Invalid target weights on {execution_date.date()}."
            )

        target = np.zeros(len(symbols), dtype=np.float64)

        for symbol, weight in zip(
            group["Original_Symbol"],
            event_weights,
        ):
            target[symbol_to_position[symbol]] = weight

        execution_events[execution_date] = target

    # -------------------------------------------------------------------------
    # 4. Initialize portfolio state
    # -------------------------------------------------------------------------
    n_symbols = len(symbols)

    shares = np.zeros(n_symbols, dtype=np.float64)
    entry_prices = np.full(n_symbols, np.nan, dtype=np.float64)

    pending_stop_symbols = set()

    cash = float(initial_capital)
    cost_rate = float(transaction_cost + slippage)

    equity_records = []
    trade_records = []

    total_transaction_costs = 0.0
    total_traded_notional = 0.0

    executed_rebalances = 0
    executed_stop_exits = 0
    triggered_stop_signals = 0
    max_positions = 0

    previous_equity = float(initial_capital)

    # -------------------------------------------------------------------------
    # 5. Process trading sessions
    # -------------------------------------------------------------------------
    for date_position, current_date in enumerate(dates):

        current_open = open_array[date_position]
        current_close = close_array[date_position]

        held_mask = shares > 1e-12

        if held_mask.any():
            if not np.isfinite(current_open[held_mask]).all():
                raise ValueError(
                    f"Missing opening price for holdings on {current_date.date()}."
                )

            if (current_open[held_mask] <= 0).any():
                raise ValueError(
                    f"Invalid opening price on {current_date.date()}."
                )

        current_dollars = np.zeros(n_symbols, dtype=np.float64)
        current_dollars[held_mask] = (
            shares[held_mask] * current_open[held_mask]
        )

        equity_at_open = cash + current_dollars.sum()

        # ---------------------------------------------------------------------
        # 5A. Scheduled rebalance takes priority over pending stop exits
        # ---------------------------------------------------------------------
        stopped_symbols_today = set()

        for symbol in list(pending_stop_symbols):

            position = symbol_to_position[symbol]

            if shares[position] <= 1e-12:
                pending_stop_symbols.discard(symbol)
                continue

            if not np.isfinite(current_open[position]) or current_open[position] <= 0:
                raise ValueError(
                    f"Invalid stop-loss execution price for {symbol} "
                    f"on {current_date.date()}."
                )

            quantity = shares[position]
            notional = quantity * current_open[position]
            execution_cost = notional * cost_rate

            cash += notional - execution_cost

            trade_records.append({
                "Date": current_date,
                "Horizon": horizon,
                "Original_Symbol": symbol,
                "Side": "SELL",
                "Trade_Type": "STOP_LOSS",
                "Quantity": quantity,
                "Execution_Price": current_open[position],
                "Traded_Notional": notional,
                "Transaction_Cost": execution_cost,
            })

            total_transaction_costs += execution_cost
            total_traded_notional += notional

            shares[position] = 0.0
            entry_prices[position] = np.nan

            executed_stop_exits += 1
            pending_stop_symbols.discard(symbol)
            stopped_symbols_today.add(symbol)

        # Recalculate portfolio value after stop-loss executions.
        held_mask = shares > 1e-12
        current_dollars = np.zeros(n_symbols, dtype=np.float64)

        current_dollars[held_mask] = (
            shares[held_mask] * current_open[held_mask]
        )

        equity_at_open = cash + current_dollars.sum()

        # ---------------------------------------------------------------------
        # 5B. Execute scheduled rebalance after stop-loss exits
        # ---------------------------------------------------------------------
        if current_date in execution_events:

            target_weights = execution_events[current_date].copy()

            # Prevent immediate re-entry into stocks stopped today.
            for symbol in stopped_symbols_today:
                target_weights[symbol_to_position[symbol]] = 0.0

            original_weight_sum = execution_events[current_date].sum()
            remaining_weight_sum = target_weights.sum()

            if remaining_weight_sum > 0:
                target_weights *= (
                    original_weight_sum / remaining_weight_sum
                )

            target_mask = target_weights > 0

            if not np.isfinite(current_open[target_mask]).all():
                raise ValueError(
                    f"Missing target opening prices on {current_date.date()}."
                )

            if (current_open[target_mask] <= 0).any():
                raise ValueError(
                    f"Invalid target opening prices on {current_date.date()}."
                )

            allocation_scale = 1.0

            for _ in range(50):

                target_dollars = (
                    equity_at_open
                    * allocation_scale
                    * target_weights
                )

                traded_notional = np.abs(
                    target_dollars - current_dollars
                ).sum()

                estimated_cost = traded_notional * cost_rate

                updated_scale = max(
                    (equity_at_open - estimated_cost) / equity_at_open,
                    0.0,
                )

                if abs(updated_scale - allocation_scale) < 1e-12:
                    allocation_scale = updated_scale
                    break

                allocation_scale = updated_scale

            target_dollars = (
                equity_at_open
                * allocation_scale
                * target_weights
            )

            traded_notional = np.abs(
                target_dollars - current_dollars
            ).sum()

            execution_cost = traded_notional * cost_rate

            new_shares = np.zeros(n_symbols, dtype=np.float64)

            new_shares[target_mask] = (
                target_dollars[target_mask]
                / current_open[target_mask]
            )

            share_changes = new_shares - shares

            changed_positions = np.flatnonzero(
                np.abs(share_changes) > 1e-12
            )

            for position in changed_positions:

                quantity_change = share_changes[position]
                notional = abs(quantity_change) * current_open[position]

                trade_records.append({
                    "Date": current_date,
                    "Horizon": horizon,
                    "Original_Symbol": symbols[position],
                    "Side": "BUY" if quantity_change > 0 else "SELL",
                    "Trade_Type": "REBALANCE",
                    "Quantity": abs(quantity_change),
                    "Execution_Price": current_open[position],
                    "Traded_Notional": notional,
                    "Transaction_Cost": notional * cost_rate,
                })

            # Update average entry prices for additions.
            for position in range(n_symbols):

                old_quantity = shares[position]
                new_quantity = new_shares[position]

                if new_quantity <= 1e-12:
                    entry_prices[position] = np.nan

                elif new_quantity > old_quantity + 1e-12:

                    added_quantity = new_quantity - old_quantity

                    if old_quantity <= 1e-12:
                        entry_prices[position] = current_open[position]

                    else:
                        old_cost = old_quantity * entry_prices[position]
                        added_cost = added_quantity * current_open[position]

                        entry_prices[position] = (
                            old_cost + added_cost
                        ) / new_quantity

            shares = new_shares

            cash = (
                equity_at_open
                - target_dollars.sum()
                - execution_cost
            )

            total_transaction_costs += execution_cost
            total_traded_notional += traded_notional

            executed_rebalances += 1

        # ---------------------------------------------------------------------
        # 5C. End-of-day valuation
        # ---------------------------------------------------------------------
        held_mask = shares > 1e-12

        if held_mask.any():

            if not np.isfinite(current_close[held_mask]).all():
                raise ValueError(
                    f"Missing closing price for holdings on {current_date.date()}."
                )

            if (current_close[held_mask] <= 0).any():
                raise ValueError(
                    f"Invalid closing price on {current_date.date()}."
                )

        holdings_value = np.sum(
            shares[held_mask] * current_close[held_mask]
        )

        portfolio_value = cash + holdings_value

        if not np.isfinite(portfolio_value) or portfolio_value <= 0:
            raise ValueError(
                f"Invalid portfolio value on {current_date.date()}."
            )

        daily_return = (
            portfolio_value / previous_equity
        ) - 1.0

        active_positions = int(held_mask.sum())

        max_positions = max(
            max_positions,
            active_positions,
        )

        equity_records.append({
            "Date": current_date,
            "Horizon": horizon,
            "Cash": cash,
            "Holdings_Value": holdings_value,
            "Portfolio_Value": portfolio_value,
            "Daily_Return": daily_return,
            "Active_Positions": active_positions,
            "Pending_Stop_Signals": len(pending_stop_symbols),
        })

        # ---------------------------------------------------------------------
        # 5D. Detect stop-loss signals at the close
        # ---------------------------------------------------------------------
        if current_date not in execution_events:

            held_positions = np.flatnonzero(shares > 1e-12)

            for position in held_positions:

                stop_price = (
                    entry_prices[position]
                    * (1.0 - stop_loss_pct)
                )

                if current_close[position] <= stop_price:

                    symbol = symbols[position]

                    if symbol not in pending_stop_symbols:
                        pending_stop_symbols.add(symbol)
                        triggered_stop_signals += 1

        previous_equity = portfolio_value

    # -------------------------------------------------------------------------
    # 6. Build output DataFrames
    # -------------------------------------------------------------------------
    equity_curve = pd.DataFrame(equity_records)

    trades_df = pd.DataFrame(
        trade_records,
        columns=[
            "Date",
            "Horizon",
            "Original_Symbol",
            "Side",
            "Trade_Type",
            "Quantity",
            "Execution_Price",
            "Traded_Notional",
            "Transaction_Cost",
        ],
    )

    # -------------------------------------------------------------------------
    # 7. Performance metrics
    # -------------------------------------------------------------------------
    equity_values = equity_curve["Portfolio_Value"]
    daily_returns = equity_curve["Daily_Return"]

    total_return = (
        equity_values.iloc[-1] / initial_capital
    ) - 1.0

    n_sessions = len(equity_curve)

    cagr = (
        (equity_values.iloc[-1] / initial_capital)
        ** (trading_days_per_year / n_sessions)
    ) - 1.0

    daily_std = daily_returns.std(ddof=1)

    annualized_volatility = (
        daily_std * np.sqrt(trading_days_per_year)
    )

    sharpe_ratio = (
        daily_returns.mean() / daily_std
        * np.sqrt(trading_days_per_year)
        if daily_std > 0
        else np.nan
    )

    equity_with_initial = pd.concat([
        pd.Series([initial_capital]),
        equity_values.reset_index(drop=True),
    ], ignore_index=True)

    max_drawdown = (
        equity_with_initial / equity_with_initial.cummax() - 1
    ).min()

    metrics = {
        "Horizon": horizon,
        "Stop Loss (%)": stop_loss_pct * 100,
        "Initial Capital": float(initial_capital),
        "Final Portfolio Value": float(equity_values.iloc[-1]),
        "Total Profit": float(equity_values.iloc[-1] - initial_capital),
        "Total Return (%)": float(total_return * 100),
        "CAGR (%)": float(cagr * 100),
        "Annualized Volatility (%)": float(annualized_volatility * 100),
        "Sharpe Ratio": float(sharpe_ratio),
        "Maximum Drawdown (%)": float(max_drawdown * 100),
        "Positive Days (%)": float((daily_returns > 0).mean() * 100),
        "Trading Sessions": int(n_sessions),
        "Executed Rebalances": int(executed_rebalances),
        "Executed Trades": int(len(trades_df)),
        "Triggered Stop Signals": int(triggered_stop_signals),
        "Executed Stop Exits": int(executed_stop_exits),
        "Maximum Concurrent Positions": int(max_positions),
        "Total Traded Notional": float(total_traded_notional),
        "Total Transaction Costs": float(total_transaction_costs),
    }

    audit = {
        "Horizon": horizon,
        "Stop_Loss_Pct": float(stop_loss_pct),
        "Simulation_Status": "PASS",
        "Stop_Trigger": "Adjusted_Close",
        "Stop_Execution": "Next_Session_Adjusted_Open",
        "Holdings_Method": "Fixed_Shares_Between_Rebalances",
        "Capital_Reinvestment": True,
        "Transaction_Cost_Included": True,
        "Slippage_Included": True,
        "Pending_Stop_At_Rebalance": "Stop_Exit_Executed_First",
        "Daily_Rebalancing": False,
    }

    return {
        "equity_curve": equity_curve,
        "trades": trades_df,
        "metrics": metrics,
        "audit": audit,
    }




def build_allocation_schedule(
    rebalancing_schedule,
    method="equal_weight",
    price_matrix=None,
    lookback=63,
    max_stock_weight=0.20,
):
    """
    Build portfolio allocation schedules using a selectable weighting method.

    Supported methods:
        - equal_weight
        - rank_based
        - inverse_volatility
    """

    supported_methods = {
        "equal_weight",
        "rank_based",
        "inverse_volatility",
    }

    if method not in supported_methods:
        raise ValueError(f"Unsupported allocation method: {method}")

    if method == "inverse_volatility" and price_matrix is None:
        raise ValueError(
            "price_matrix is required for inverse_volatility."
        )

    allocation_schedule = {}

    for horizon, horizon_data in rebalancing_schedule.items():

        stocks = horizon_data["stocks"].copy()

        if method == "equal_weight":

            stock_counts = stocks.groupby("Execution_Date")[
                "Original_Symbol"
            ].transform("count")

            stocks["Portfolio_Weight"] = 1.0 / stock_counts

        elif method == "rank_based":

            stocks = apply_rank_based_weights(
                schedule=stocks,
                max_stock_weight=max_stock_weight,
            )

        elif method == "inverse_volatility":

            stocks = build_inverse_volatility_weights(
                selections=stocks,
                price_matrix=price_matrix,
                lookback=lookback,
                max_stock_weight=max_stock_weight,
            )

        # Validate allocations.
        weight_summary = stocks.groupby("Execution_Date").agg(
            Stock_Count=("Original_Symbol", "count"),
            Weight_Sum=("Portfolio_Weight", "sum"),
            Max_Weight=("Portfolio_Weight", "max"),
            Min_Weight=("Portfolio_Weight", "min"),
        )

        valid = (
            np.allclose(weight_summary["Weight_Sum"], 1.0)
            and (weight_summary["Max_Weight"] <= max_stock_weight + 1e-10).all()
            and (stocks["Portfolio_Weight"] >= 0).all()
        )

        if not valid:
            raise ValueError(
                f"Allocation validation failed for {horizon} using {method}."
            )

        allocation_schedule[horizon] = {
            **horizon_data,
            "stocks": stocks,
        }

    return allocation_schedule




def run_allocation_backtest(
    horizon,
    allocation_schedule,
    price_data,
    daily_prices,
    stop_loss_pct=None,
    initial_capital=10_000.0,
    transaction_cost=0.001,
    slippage=0.0005,
    trading_days_per_year=252,
):
    """
    Run a portfolio backtest using the selected allocation schedule.

    Stop-loss simulation is used when stop_loss_pct is provided.
    Otherwise, the standard vectorized simulation is used.
    """

    if horizon not in allocation_schedule:
        raise ValueError(f"Missing allocation schedule for {horizon}.")

    common_arguments = {
        "horizon": horizon,
        "rebalancing_schedule": allocation_schedule,
        "price_data": price_data,
        "daily_prices": daily_prices,
        "initial_capital": initial_capital,
        "transaction_cost": transaction_cost,
        "slippage": slippage,
        "trading_days_per_year": trading_days_per_year,
    }

    if stop_loss_pct is None:

        result = vectorized_portfolio_simulation(
            **common_arguments
        )

    else:

        result = run_stop_loss_simulation(
            **common_arguments,
            stop_loss_pct=stop_loss_pct,
        )

    return result



