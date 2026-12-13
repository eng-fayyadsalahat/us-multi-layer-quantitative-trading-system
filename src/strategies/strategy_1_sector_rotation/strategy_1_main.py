"""Orchestrate the approved Strategy 1: Sector Rotation workflow."""

import pandas as pd

from strategy_1_config import (
    INITIAL_INVESTMENT,
    TOP_N_STOCKS,
    PREDICTION_HORIZONS,
    REBALANCE_FREQUENCY,
    TRANSACTION_COST,
    SLIPPAGE,
    PREDICTION_SET,
    XGB_PARAMS,
)
from strategy_1_data import (
    load_datasets,
    identify_feature_groups,
    merge_features_targets,
    create_chronological_splits,
    apply_purged_splits,
)
from strategy_1_model import (
    prepare_target_splits,
    fit_transform_target_data,
    train_horizon_models,
    generate_horizon_predictions,
)
from strategy_1_selection import (
    build_strategy_selections,
    build_rebalancing_schedule,
    add_execution_dates,
)
from strategy_1_backtest import build_backtest_price_window
from strategy_1_benchmark import download_spy_benchmark
from strategy_1_evaluation import (
    ALLOCATION_METHODS,
    compare_strategy_with_spy,
)
from portfolio_engine import (
    build_allocation_schedule,
    run_allocation_backtest,
)

from ..result_persistence import SAVE_STRATEGY_RESULTS

def RUN_STRATEGY_1(price_data=None):
    """Run Strategy 1; optionally accept the existing raw stock-price dataframe."""

    # 1. Load and prepare the approved datasets.
    features_df, targets_df = load_datasets()
    feature_groups = identify_feature_groups(features_df)
    merged_df = merge_features_targets(features_df, targets_df)
    split_dates = create_chronological_splits(merged_df)

    # The approved portfolio engine consumes adjusted open and adjusted close.
    # Reuse the feature dataframe only when it already contains those raw prices.
    if price_data is None:
        price_data = features_df.copy()
    price_data = price_data.copy()

    price_data["Adjusted_Open"] = (
       price_data["Open"]
       * price_data["Adj Close"]
        / price_data["Close"]
    )
    required_price_columns = {
        "Date", "Original_Symbol", "Adjusted_Open", "Adj Close"
    }
    missing_price_columns = required_price_columns.difference(price_data.columns)
    if missing_price_columns:
        raise ValueError(
            "Feature dataset is missing price columns required by the "
            f"portfolio engine: {sorted(missing_price_columns)}"
        )

    # 2. Prepare leakage-safe splits and preprocessing for each horizon.
    processed_data = {}
    for horizon in PREDICTION_HORIZONS:
        target_column = f"Target_Stock_Attractiveness_{horizon}"
        horizon_splits = apply_purged_splits(
            merged_df, split_dates, target_horizon=int(horizon[:-1])
        )
        prepared = prepare_target_splits(
            horizon_splits,
            target_column,
            feature_groups["numeric"],
            feature_groups["boolean"],
            feature_groups["categorical"],
        )
        processed_data[horizon] = fit_transform_target_data(
            prepared,
            feature_groups["numeric"],
            feature_groups["boolean"],
            feature_groups["categorical"],
        )

    # 3. Train the configured models and generate validation predictions.
    models = train_horizon_models(processed_data, model_params=XGB_PARAMS)
    predictions_by_horizon = generate_horizon_predictions(
        models,
        processed_data,
        merged_df,
        prediction_set=PREDICTION_SET,
    )

    # 4. Select stocks and construct next-session rebalancing schedules.
    selections = build_strategy_selections(
        predictions_by_horizon, top_n=TOP_N_STOCKS
    )
    rebalancing_schedule = build_rebalancing_schedule(
        selections, rebalance_frequency=REBALANCE_FREQUENCY
    )
    rebalancing_schedule = add_execution_dates(
        rebalancing_schedule, features_df
    )

    # 5. Build adjusted-close valuation panels and the full price matrix.
    daily_prices = build_backtest_price_window(
        rebalancing_schedule,
        price_data,
        processed_data,
    )
    price_data = price_data.copy()
    price_data["Date"] = pd.to_datetime(price_data["Date"])
    price_matrix = price_data.pivot(
        index="Date", columns="Original_Symbol", values="Adj Close"
    ).sort_index()

    # 6. Run all approved allocation methods for both horizons.
    allocation_backtest_results = {
        method: {} for method in ALLOCATION_METHODS
    }
    allocation_schedules = {}

    for method in ALLOCATION_METHODS:
        allocation_schedules[method] = build_allocation_schedule(
            rebalancing_schedule,
            method=method,
            price_matrix=(price_matrix if method == "inverse_volatility" else None),
        )

        for horizon in PREDICTION_HORIZONS:
            allocation_backtest_results[method][horizon] = (
                run_allocation_backtest(
                    horizon=horizon,
                    allocation_schedule=allocation_schedules[method],
                    price_data=price_data,
                    daily_prices=daily_prices[horizon],
                    initial_capital=INITIAL_INVESTMENT,
                    transaction_cost=TRANSACTION_COST,
                    slippage=SLIPPAGE,
                )
            )

    # 7. Download SPY and compare it with the strategy backtests.
    benchmark_start = min(panel.index.min() for panel in daily_prices.values())
    benchmark_end = max(panel.index.max() for panel in daily_prices.values())
    spy_data = download_spy_benchmark(benchmark_start, benchmark_end)
    if spy_data.empty:
        raise RuntimeError(
            "SPY benchmark download failed; evaluation was not completed."
        )

    evaluation = compare_strategy_with_spy(
        spy_benchmark_data=spy_data,
        daily_portfolio_prices=daily_prices,
        allocation_backtest_results=allocation_backtest_results,
        initial_capital=INITIAL_INVESTMENT,
        horizons=PREDICTION_HORIZONS,
        allocation_methods=ALLOCATION_METHODS,
    )

    RESULTS = {
        "features": features_df,
        "targets": targets_df,
        "models": models,
        "predictions": predictions_by_horizon,
        "selections": selections,
        "rebalancing_schedule": rebalancing_schedule,
        "daily_prices": daily_prices,
        "allocation_schedules": allocation_schedules,
        "backtest_results": allocation_backtest_results,
        "spy_data": spy_data,
        "comparison": evaluation["comparison_df"],
        "cagr_summary": evaluation["cagr_comparison_df"],
        "evaluation": evaluation,
    }
    SAVE_STRATEGY_RESULTS(
        STRATEGY_NAME="strategy_1",
        RESULTS=RESULTS
    )
    return RESULTS


if __name__ == "__main__":
    RESULTS = RUN_STRATEGY_1()

    SAVE_STRATEGY_RESULTS(
        STRATEGY_NAME="strategy_1",
        RESULTS=RESULTS
    )
    print("Strategy 1 completed successfully.")
    print(RESULTS["cagr_summary"].to_string(index=False))
