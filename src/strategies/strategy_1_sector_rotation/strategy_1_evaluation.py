"""Strategy 1 portfolio-versus-SPY benchmark evaluation."""

import numpy as np
import pandas as pd


ALLOCATION_METHODS = (
    "equal_weight",
    "rank_based",
    "inverse_volatility",
)
TRADING_DAYS = 252


def calculate_benchmark_metrics(equity_curve):
    """Calculate performance metrics from a benchmark equity Series."""
    equity = pd.Series(equity_curve).dropna().astype(float)

    if len(equity) < 2:
        raise ValueError("At least two equity observations are required.")
    if (equity <= 0).any():
        raise ValueError("Equity values must be positive.")

    daily_returns = equity.pct_change().dropna()
    periods = len(equity) - 1
    total_return = equity.iloc[-1] / equity.iloc[0] - 1
    cagr = (equity.iloc[-1] / equity.iloc[0]) ** (TRADING_DAYS / periods) - 1
    daily_std = daily_returns.std(ddof=1)

    volatility = daily_std * np.sqrt(TRADING_DAYS)
    sharpe = (
        daily_returns.mean() / daily_std * np.sqrt(TRADING_DAYS)
        if pd.notna(daily_std) and daily_std > 0
        else np.nan
    )
    drawdown = equity / equity.cummax() - 1

    return {
        "Final Portfolio Value": equity.iloc[-1],
        "Total Return": total_return,
        "CAGR": cagr,
        "Annualized Volatility": volatility,
        "Sharpe Ratio": sharpe,
        "Maximum Drawdown": drawdown.min(),
    }


def extract_portfolio_metrics(result):
    """Normalize portfolio-engine metric names and extract comparison metrics."""
    metrics = result.get("metrics", result) if isinstance(result, dict) else result

    if isinstance(metrics, pd.Series):
        metrics = metrics.to_dict()
    if not isinstance(metrics, dict):
        raise TypeError(
            f"Unexpected metrics structure: {type(metrics).__name__}"
        )

    normalized = {
        str(key).lower().replace("_", " ").strip(): value
        for key, value in metrics.items()
    }
    aliases = {
        "Final Portfolio Value": ["final portfolio value"],
        "Total Return": ["total return (%)", "total return"],
        "CAGR": ["cagr (%)", "cagr"],
        "Annualized Volatility": [
            "annualized volatility (%)",
            "annualized volatility",
            "annualized vol",
        ],
        "Sharpe Ratio": ["sharpe ratio", "sharpe"],
        "Maximum Drawdown": [
            "maximum drawdown (%)",
            "maximum drawdown",
            "max drawdown",
            "maxdd",
        ],
    }

    extracted = {}
    for output_name, possible_names in aliases.items():
        matched_name = next(
            (name for name in possible_names if name in normalized), None
        )
        if matched_name is None:
            raise KeyError(
                f"Missing metric: {output_name}. "
                f"Available keys: {list(metrics.keys())}"
            )

        value = float(normalized[matched_name])
        if matched_name.endswith("(%)"):
            value /= 100
        extracted[output_name] = value

    return extracted


def compare_strategy_with_spy(
    spy_benchmark_data,
    daily_portfolio_prices,
    allocation_backtest_results,
    initial_capital,
    horizons=("21D", "63D"),
    allocation_methods=ALLOCATION_METHODS,
):
    """Build detailed and CAGR summary comparisons for each horizon."""
    required = {"Date", "Adj Close"}
    missing = required.difference(spy_benchmark_data.columns)
    if missing:
        raise ValueError(f"SPY dataframe is missing columns: {sorted(missing)}")

    spy_prices = (
        spy_benchmark_data.assign(Date=pd.to_datetime(spy_benchmark_data["Date"]))
        .set_index("Date")["Adj Close"]
        .sort_index()
    )
    if spy_prices.index.has_duplicates:
        raise ValueError("SPY benchmark contains duplicate dates.")

    comparison_records = []
    benchmark_metrics = {}
    strategy_metrics = {}

    for horizon in horizons:
        if horizon not in daily_portfolio_prices:
            raise KeyError(f"Missing daily portfolio prices for {horizon}.")

        validation_dates = pd.DatetimeIndex(
            daily_portfolio_prices[horizon].index
        )
        if len(validation_dates) < 2:
            raise ValueError(f"Insufficient validation dates for {horizon}.")

        aligned_spy = spy_prices.reindex(validation_dates)
        if aligned_spy.isna().any():
            missing_dates = aligned_spy[aligned_spy.isna()].index
            raise ValueError(
                f"SPY data missing for {horizon}: {list(missing_dates[:5])}"
            )

        spy_equity = initial_capital * aligned_spy / aligned_spy.iloc[0]
        spy_metrics = calculate_benchmark_metrics(spy_equity)
        benchmark_metrics[horizon] = spy_metrics
        comparison_records.append({
            "Horizon": horizon,
            "Method": "SPY Buy & Hold",
            **spy_metrics,
        })

        strategy_metrics[horizon] = {}
        for method in allocation_methods:
            try:
                result = allocation_backtest_results[method][horizon]
            except KeyError as error:
                raise KeyError(
                    f"Missing backtest result for {method}/{horizon}."
                ) from error

            metrics = extract_portfolio_metrics(result)
            strategy_metrics[horizon][method] = metrics
            comparison_records.append({
                "Horizon": horizon,
                "Method": method,
                **metrics,
            })

    comparison_df = pd.DataFrame(comparison_records)

    summary_records = []
    for horizon in horizons:
        spy_cagr = benchmark_metrics[horizon]["CAGR"]
        strategy_cagrs = {
            method: strategy_metrics[horizon][method]["CAGR"]
            for method in allocation_methods
        }
        average_cagr = float(np.mean(list(strategy_cagrs.values())))
        best_method = max(strategy_cagrs, key=strategy_cagrs.get)
        best_cagr = strategy_cagrs[best_method]

        summary_records.append({
            "Horizon": horizon,
            "SPY CAGR": spy_cagr,
            "Average Strategy CAGR": average_cagr,
            "Best Method": best_method,
            "Best Strategy CAGR": best_cagr,
            "Average Outperformance": average_cagr - spy_cagr,
            "Best Outperformance": best_cagr - spy_cagr,
            "Average Beats SPY": average_cagr > spy_cagr,
            "Best Beats SPY": best_cagr > spy_cagr,
        })

    cagr_comparison_df = pd.DataFrame(summary_records)
    return {
        "comparison_df": comparison_df,
        "cagr_comparison_df": cagr_comparison_df,
        "benchmark_metrics": benchmark_metrics,
        "strategy_metrics": strategy_metrics,
    }
