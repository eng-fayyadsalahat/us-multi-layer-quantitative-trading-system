"""Stock selection, sector rankings, and rebalancing schedule construction."""

import pandas as pd


def select_top_stocks_and_rank_sectors(predictions, horizon, top_n=8):
    if top_n <= 0:
        raise ValueError("top_n must be positive.")

    prediction_column = f"Predicted_Attractiveness_{horizon}"
    required = {"Date", "Original_Symbol", "Sector", prediction_column}
    missing = required - set(predictions.columns)
    if missing:
        raise ValueError(f"Prediction columns missing: {sorted(missing)}")

    selected_stocks = (
        predictions
        .sort_values(
            ["Date", prediction_column, "Original_Symbol"],
            ascending=[True, False, True],
        )
        .groupby("Date", group_keys=False)
        .head(top_n)
        .copy()
    )

    selected_stocks["Stock_Rank"] = (
        selected_stocks.groupby("Date")[prediction_column]
        .rank(method="first", ascending=False)
        .astype(int)
    )

    sector_rankings = (
        selected_stocks
        .groupby(["Date", "Sector"])
        .agg(
            Selected_Stock_Count=("Original_Symbol", "count"),
            Mean_Predicted_Attractiveness=(prediction_column, "mean"),
        )
        .reset_index()
        .sort_values(
            ["Date", "Selected_Stock_Count",
             "Mean_Predicted_Attractiveness", "Sector"],
            ascending=[True, False, False, True],
        )
    )

    sector_rankings["Sector_Rank"] = (
        sector_rankings.groupby("Date").cumcount() + 1
    )
    return selected_stocks, sector_rankings


def build_rebalancing_schedule(strategy_selections, rebalance_frequency):
    if rebalance_frequency <= 0:
        raise ValueError("rebalance_frequency must be positive.")

    results = {}
    for horizon, selection in strategy_selections.items():
        stocks = selection["stocks"].copy()
        sectors = selection["sectors"].copy()

        trading_dates = sorted(pd.to_datetime(stocks["Date"].unique()))
        rebalance_dates = trading_dates[::rebalance_frequency]

        results[horizon] = {
            "dates": rebalance_dates,
            "stocks": stocks[stocks["Date"].isin(rebalance_dates)].copy(),
            "sectors": sectors[sectors["Date"].isin(rebalance_dates)].copy(),
        }
    return results


def add_execution_dates(rebalancing_schedule, original_data):
    trading_dates = sorted(
        pd.to_datetime(original_data["Date"].drop_duplicates())
    )
    next_session = {
        trading_dates[i]: trading_dates[i + 1]
        for i in range(len(trading_dates) - 1)
    }

    for result in rebalancing_schedule.values():
        result["stocks"]["Execution_Date"] = (
            pd.to_datetime(result["stocks"]["Date"]).map(next_session)
        )
        result["sectors"]["Execution_Date"] = (
            pd.to_datetime(result["sectors"]["Date"]).map(next_session)
        )

    return rebalancing_schedule


def assign_equal_weights(rebalancing_schedule):
    for result in rebalancing_schedule.values():
        stocks = result["stocks"].copy()
        stocks["Portfolio_Weight"] = (
            1.0
            / stocks.groupby("Execution_Date")["Original_Symbol"].transform("count")
        )
        result["stocks"] = stocks

        result["sector_exposure"] = (
            stocks.groupby(["Date", "Execution_Date", "Sector"])
            .agg(
                Sector_Stock_Count=("Original_Symbol", "count"),
                Sector_Portfolio_Weight=("Portfolio_Weight", "sum"),
            )
            .reset_index()
            .sort_values(
                ["Execution_Date", "Sector_Portfolio_Weight"],
                ascending=[True, False],
            )
        )
    return rebalancing_schedule


def build_strategy_selections(predictions_by_horizon, top_n=8):
    selections = {}
    for horizon, predictions in predictions_by_horizon.items():
        stocks, sectors = select_top_stocks_and_rank_sectors(
            predictions, horizon=horizon, top_n=top_n
        )
        selections[horizon] = {"stocks": stocks, "sectors": sectors}
    return selections
