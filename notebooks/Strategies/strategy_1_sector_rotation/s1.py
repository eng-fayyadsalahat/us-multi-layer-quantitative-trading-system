# =============================================================================
# STRATEGY 1 — CELL 5: DATA SOURCE
# =============================================================================

from pathlib import Path
import pandas as pd
import numpy as np
import hashlib
import json
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from xgboost import XGBRegressor


# Discover project root
PROJECT_ROOT = Path.cwd().resolve()

while not (PROJECT_ROOT / "data").is_dir():
    if PROJECT_ROOT.parent == PROJECT_ROOT:
        raise FileNotFoundError(
            "Project root could not be identified."
        )
    PROJECT_ROOT = PROJECT_ROOT.parent

# Training directory
TRAINING_DIR = (
    PROJECT_ROOT
    / "data/final_datasets/dataset_to_train"
    / "strategy_1_sector_rotation"
)

# Approved input files
FEATURES_PATH = (
    TRAINING_DIR / "sector_rotation_dataset.parquet"
)

TARGETS_PATH = (
    TRAINING_DIR / "strategy_1_target_dataset.parquet"
)


# =============================================================================
# STRATEGY 1 — CELL 2: STRATEGY CONFIGURATION
# =============================================================================

# 1. Investment Settings
INITIAL_INVESTMENT = 10_000.0
CURRENCY = "USD"

# 2. Stock Selection
TOP_N_STOCKS = 8

# 3. Prediction Settings
PREDICTION_HORIZON = 21  # 21 or 63 trading days

# 4. Portfolio Settings
ALLOCATION_METHOD = "equal_weight"
MAX_STOCK_WEIGHT = 1.0
ALLOW_FRACTIONAL_SHARES = True

# 5. Rebalancing Settings
REBALANCE_FREQUENCY = 21

# 6. Trading Costs
TRANSACTION_COST = 0.001
SLIPPAGE = 0.0005

# 7. Backtesting Period
START_DATE = None
END_DATE = None

# 8. Execution Settings
EXECUTION_DELAY = 1  # Next trading session after signal

# =============================================================================
# CONFIGURATION SUMMARY
# =============================================================================

CONFIGURATION = {
    "initial_investment": INITIAL_INVESTMENT,
    "currency": CURRENCY,
    "top_n_stocks": TOP_N_STOCKS,
    "prediction_horizon": PREDICTION_HORIZON,
    "allocation_method": ALLOCATION_METHOD,
    "max_stock_weight": MAX_STOCK_WEIGHT,
    "allow_fractional_shares": ALLOW_FRACTIONAL_SHARES,
    "rebalance_frequency": REBALANCE_FREQUENCY,
    "transaction_cost": TRANSACTION_COST,
    "slippage": SLIPPAGE,
    "start_date": START_DATE,
    "end_date": END_DATE,
    "execution_delay": EXECUTION_DELAY,
}


# =============================================================================
# STRATEGY 1 — CELL 6: LOAD DATASETS
# =============================================================================

features_df = pd.read_parquet(FEATURES_PATH)
targets_df = pd.read_parquet(TARGETS_PATH)



# ==========================================================================================
# STRATEGY 1 — CELL 7: DEFINE FEATURE GROUPS
# ==========================================================================================

ETF_TICKERS = [
    "DIA", "IWM", "QQQ", "SPY",
    "XLB", "XLC", "XLE", "XLF", "XLI",
    "XLK", "XLP", "XLRE", "XLU", "XLV", "XLY"
]

RAW_MARKET_SUFFIXES = {
    "Open", "High", "Low", "Close", "Adj_Close",
    "Volume", "Capital_Gains", "Dividends", "Stock_Splits"
}

TREASURY_METADATA_COLUMNS = {
    "ECON_TREASURY_Publication_Date",
    "ECON_TREASURY_Following_Business_Day",
    "ECON_TREASURY_Available_From_Date",
    "ECON_TREASURY_Calendar_Days_Since_Availability",
    "ECON_TREASURY_Trading_Sessions_Since_Availability",
}

BOOLEAN = [
    "Sector_Top3_Leader",
    "Sector_Consecutive_Top3",
]

DUMMIES = ["Sector", "Industry"]

candidate_columns = []

for column in features_df.columns:

    if (
        column.startswith("ECON_FRED_")
        and column.endswith("_Value")
        and not column.startswith("ECON_FRED_USREC_")
    ):
        candidate_columns.append(column)

    elif (
        column.startswith("ECON_TREASURY_")
        and column not in TREASURY_METADATA_COLUMNS
    ):
        candidate_columns.append(column)

    elif column.startswith("Market_"):
        candidate_columns.append(column)

    elif (
        column.startswith("Return_")
        or "_CS_Rank" in column
        or "_CS_ZScore" in column
    ):
        candidate_columns.append(column)

    elif column.startswith(tuple(f"{ticker}_" for ticker in ETF_TICKERS)):
        suffix = column.split("_", 1)[1]

        if suffix not in RAW_MARKET_SUFFIXES:
            candidate_columns.append(column)

    elif column.startswith("Sector_"):
        candidate_columns.append(column)


NUMERIC = [
    column for column in candidate_columns
    if column not in BOOLEAN
    and pd.api.types.is_numeric_dtype(features_df[column])
]

FEATURE_COLUMNS = NUMERIC + BOOLEAN + DUMMIES


# ==========================================================================================
# STRATEGY 1 — CELL 8: MERGE FEATURES AND TARGETS
# ==========================================================================================


ID_COLUMNS = ["Date", "Original_Symbol"]

TO_PREDICT = [
    "Target_Stock_Attractiveness_21D",
    "Target_Stock_Attractiveness_63D",
]

training_df = features_df.merge(
    targets_df[ID_COLUMNS + TO_PREDICT],
    on=ID_COLUMNS,
    how="inner",
    validate="one_to_one",
)

training_df["Date"] = pd.to_datetime(training_df["Date"])



# ==========================================================================================
# STRATEGY 1 — CELL 9: CHRONOLOGICAL DATA SPLITTING
# ==========================================================================================

def create_chronological_splits(
    df,
    date_column="Date",
    train_ratio=0.70,
    validation_ratio=0.15,
):
    dates = pd.DatetimeIndex(
        pd.to_datetime(df[date_column].unique())
    ).sort_values()

    train_end = int(len(dates) * train_ratio)
    validation_end = int(len(dates) * (train_ratio + validation_ratio))

    return {
        "train_dates": dates[:train_end],
        "validation_dates": dates[train_end:validation_end],
        "test_dates": dates[validation_end:],
    }


def apply_purged_splits(
    df,
    split_dates,
    target_horizon,
    date_column="Date",
):
    train_dates = split_dates["train_dates"][:-target_horizon]
    validation_dates = split_dates["validation_dates"][:-target_horizon]
    test_dates = split_dates["test_dates"]

    datasets = {
        "train": df[df[date_column].isin(train_dates)].copy(),
        "validation": df[df[date_column].isin(validation_dates)].copy(),
        "test": df[df[date_column].isin(test_dates)].copy(),
    }

    return datasets


base_splits = create_chronological_splits(training_df)

splits_21d = apply_purged_splits(training_df, base_splits, 21)
splits_63d = apply_purged_splits(training_df, base_splits, 63)




# ==========================================================================================
# STRATEGY 1 — CELL 10: PREPARE TARGET-SPECIFIC X AND y
# ==========================================================================================

def prepare_target_splits(
    datasets,
    target_column,
    numeric_columns,
    boolean_columns,
    categorical_columns,
    id_columns,
):
    prepared = {}

    feature_columns = (
        numeric_columns
        + boolean_columns
        + categorical_columns
    )

    for split_name, split_df in datasets.items():

        valid_df = split_df.loc[split_df[target_column].notna()].copy()

        for column in boolean_columns:
            valid_df[column] = (
                valid_df[column]
                .map({True: 1, False: 0})
                .astype("Int8")
            )

        prepared[split_name] = {
            "X": valid_df[feature_columns].copy(),
            "y": valid_df[target_column].copy(),
            "dates": valid_df[id_columns].copy(),
        }

    return prepared


data_21d = prepare_target_splits(
    splits_21d,
    "Target_Stock_Attractiveness_21D",
    NUMERIC,
    BOOLEAN,
    DUMMIES,
    ID_COLUMNS,
)

data_63d = prepare_target_splits(
    splits_63d,
    "Target_Stock_Attractiveness_63D",
    NUMERIC,
    BOOLEAN,
    DUMMIES,
    ID_COLUMNS,
)



# ==========================================================================================
# STRATEGY 1 — CELL 11: FIT PREPROCESSING PIPELINES
# ==========================================================================================



def build_preprocessor(numeric_columns, boolean_columns, categorical_columns):

    numeric_features = numeric_columns + boolean_columns

    numeric_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="mean")),
    ])

    categorical_pipeline = Pipeline([
        ("encoder", OneHotEncoder(
            handle_unknown="ignore",
            sparse_output=False,
            dtype=np.float32,
        )),
    ])

    return ColumnTransformer(
        transformers=[
            ("numeric", numeric_pipeline, numeric_features),
            ("categorical", categorical_pipeline, categorical_columns),
        ],
        remainder="drop",
        sparse_threshold=0.0,
        verbose_feature_names_out=False,
    )


def fit_transform_target_data(prepared_data, numeric_columns, boolean_columns, categorical_columns):

    preprocessor = build_preprocessor(
        numeric_columns,
        boolean_columns,
        categorical_columns
    )

    # Fit on training data only
    X_train = prepared_data["train"]["X"].copy()

    for column in numeric_columns + boolean_columns:
        X_train[column] = X_train[column].astype(np.float32)

    X_train_transformed = preprocessor.fit_transform(X_train)

    transformed = {
        "train": {
            "X": X_train_transformed,
            "y": prepared_data["train"]["y"].to_numpy(dtype=np.float32),
            "dates": prepared_data["train"]["dates"].copy(),
        }
    }

    # Transform validation and test using the fitted training preprocessor
    for split_name in ["validation", "test"]:

        X_split = prepared_data[split_name]["X"].copy()

        for column in numeric_columns + boolean_columns:
            X_split[column] = X_split[column].astype(np.float32)

        transformed[split_name] = {
            "X": preprocessor.transform(X_split),
            "y": prepared_data[split_name]["y"].to_numpy(dtype=np.float32),
            "dates": prepared_data[split_name]["dates"].copy(),
        }

    return {
        "preprocessor": preprocessor,
        "datasets": transformed,
        "feature_names": preprocessor.get_feature_names_out(),
    }


processed_21d = fit_transform_target_data(data_21d, NUMERIC, BOOLEAN, DUMMIES)
processed_63d = fit_transform_target_data(data_63d, NUMERIC, BOOLEAN, DUMMIES)

# ==========================================================================================
# STRATEGY 1 — CELL 12: DEFINE AND TRAIN XGBOOST MODELS
# ==========================================================================================



XGB_PARAMS = {
    "21D": {
        "n_estimators": 2,
        "learning_rate": 0.10,
        "max_depth": 7,
        "min_child_weight": 75,
        "subsample": 0.65,
        "colsample_bytree": 1.0,
        "reg_lambda": 20,
        "reg_alpha": 0.1,
        "gamma": 1.0,
    },
    "63D": {
        "n_estimators": 3,
        "learning_rate": 0.03,
        "max_depth": 2,
        "min_child_weight": 5,
        "subsample": 0.90,
        "colsample_bytree": 0.60,
        "reg_lambda": 5,
        "reg_alpha": 0.5,
        "gamma": 1.0,
    },
}


def train_xgboost_model(X_train, y_train, params, random_state=42):
    model = XGBRegressor(
        **params,
        objective="reg:squarederror",
        eval_metric="rmse",
        random_state=random_state,
        n_jobs=2,
        tree_method="hist",
    )

    model.fit(X_train, y_train)

    return model


def train_horizon_models(processed_data, model_params=XGB_PARAMS):
    models = {}

    for horizon, data in processed_data.items():
        models[horizon] = train_xgboost_model(
            X_train=data["datasets"]["train"]["X"],
            y_train=data["datasets"]["train"]["y"],
            params=model_params[horizon],
        )

    return models


models = train_horizon_models({
    "21D": processed_21d,
    "63D": processed_63d,
})


# ==========================================================================================
# STRATEGY 1 — CELL 14: GENERATE STOCK PREDICTIONS
# ==========================================================================================

PREDICTION_SET = "validation"


def generate_stock_predictions(
    model,
    X,
    dates,
    metadata,
    prediction_column,
):
    predictions = pd.DataFrame({
        "Date": dates["Date"].to_numpy(),
        "Original_Symbol": dates["Original_Symbol"].to_numpy(),
        prediction_column: model.predict(X),
    })

    return predictions.merge(
        metadata[["Date", "Original_Symbol", "Sector"]],
        on=["Date", "Original_Symbol"],
        how="left",
        validate="one_to_one",
    )


def generate_horizon_predictions(
    models,
    processed_data,
    original_data,
    prediction_set="validation",
):
    predictions = {}

    metadata = original_data[
        ["Date", "Original_Symbol", "Sector"]
    ].drop_duplicates()

    for horizon, model in models.items():

        selected_data = processed_data[horizon]["datasets"][prediction_set]

        predictions[horizon] = generate_stock_predictions(
            model=model,
            X=selected_data["X"],
            dates=selected_data["dates"],
            metadata=metadata,
            prediction_column=f"Predicted_Attractiveness_{horizon}",
        )

    return predictions


validation_predictions = generate_horizon_predictions(
    models=models,
    processed_data={
        "21D": processed_21d,
        "63D": processed_63d,
    },
    original_data=features_df,
    prediction_set=PREDICTION_SET,
)




# ==========================================================================================
# STRATEGY 1 — CELL 1: STRATEGY CONFIGURATION
# ==========================================================================================

STRATEGY_CONFIG = {
    "prediction_set": "validation",
    "top_n_stocks": 8,
    "allocation_method": "equal_weight",
    "rebalance_frequency": 21,
    "prediction_horizons": ["21D", "63D"],
}



# ==========================================================================================
# STRATEGY 1 — CELL 2: GENERATE STOCK PREDICTIONS
# ==========================================================================================

stock_predictions = generate_horizon_predictions(
    models=models,
    processed_data={
        "21D": processed_21d,
        "63D": processed_63d,
    },
    original_data=features_df,
    prediction_set=STRATEGY_CONFIG["prediction_set"],
)



# ==========================================================================================
# STRATEGY 1 — CELL 3: SELECT TOP STOCKS AND RANK SECTORS
# ==========================================================================================

def select_top_stocks_and_rank_sectors(predictions, horizon, top_n=8):

    prediction_column = f"Predicted_Attractiveness_{horizon}"

    # Select top N stocks independently for each date
    selected_stocks = (
        predictions
        .sort_values(
            ["Date", prediction_column, "Original_Symbol"],
            ascending=[True, False, True]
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

    # Aggregate selected stocks by sector for each date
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
            ascending=[True, False, False, True]
        )
    )

    sector_rankings["Sector_Rank"] = (
        sector_rankings.groupby("Date").cumcount() + 1
    )

    return selected_stocks, sector_rankings


strategy_selections = {}

for horizon in STRATEGY_CONFIG["prediction_horizons"]:

    selected_stocks, sector_rankings = select_top_stocks_and_rank_sectors(
        predictions=stock_predictions[horizon],
        horizon=horizon,
        top_n=STRATEGY_CONFIG["top_n_stocks"],
    )

    strategy_selections[horizon] = {
        "stocks": selected_stocks,
        "sectors": sector_rankings,
    }



def build_rebalancing_schedule(strategy_selections, rebalance_frequency):

    rebalancing_results = {}

    for horizon, selection in strategy_selections.items():

        stocks = selection["stocks"]
        sectors = selection["sectors"]

        trading_dates = sorted(stocks["Date"].unique())

        rebalance_dates = trading_dates[::rebalance_frequency]

        rebalancing_results[horizon] = {
            "dates": rebalance_dates,
            "stocks": stocks[stocks["Date"].isin(rebalance_dates)].copy(),
            "sectors": sectors[sectors["Date"].isin(rebalance_dates)].copy(),
        }

    return rebalancing_results


rebalancing_schedule = build_rebalancing_schedule(
    strategy_selections,
    STRATEGY_CONFIG["rebalance_frequency"],
)


# ==========================================================================================
# STRATEGY 1 — CELL 5: MAP SIGNAL DATES TO EXECUTION DATES
# ==========================================================================================

def add_execution_dates(rebalancing_schedule, original_data):

    trading_dates = sorted(
        pd.to_datetime(original_data["Date"].drop_duplicates())
    )

    next_session = {
        trading_dates[i]: trading_dates[i + 1]
        for i in range(len(trading_dates) - 1)
    }

    for horizon, result in rebalancing_schedule.items():

        result["stocks"]["Execution_Date"] = (
            result["stocks"]["Date"].map(next_session)
        )

        result["sectors"]["Execution_Date"] = (
            result["sectors"]["Date"].map(next_session)
        )

    return rebalancing_schedule


rebalancing_schedule = add_execution_dates(
    rebalancing_schedule,
    features_df,
)



# ==========================================================================================
# STRATEGY 1 — CELL 6: ASSIGN PORTFOLIO WEIGHTS
# ==========================================================================================

def assign_portfolio_weights(rebalancing_schedule, allocation_method="equal_weight"):

    if allocation_method != "equal_weight":
        raise ValueError(f"Unsupported allocation method: {allocation_method}")

    for horizon, result in rebalancing_schedule.items():

        stocks = result["stocks"].copy()

        stocks["Portfolio_Weight"] = (
            1.0 / stocks.groupby("Execution_Date")["Original_Symbol"].transform("count")
        )

        result["stocks"] = stocks

        # Calculate sector exposure from selected stock weights
        result["sector_exposure"] = (
            stocks.groupby(["Date", "Execution_Date", "Sector"])
            .agg(
                Sector_Stock_Count=("Original_Symbol", "count"),
                Sector_Portfolio_Weight=("Portfolio_Weight", "sum"),
            )
            .reset_index()
            .sort_values(
                ["Execution_Date", "Sector_Portfolio_Weight"],
                ascending=[True, False]
            )
        )

    return rebalancing_schedule


rebalancing_schedule = assign_portfolio_weights(
    rebalancing_schedule,
    STRATEGY_CONFIG["allocation_method"],
)

PRICE_COLUMNS = [
    "Date",
    "Original_Symbol",
    "Close",
    "Adj Close",
]

price_data = features_df[PRICE_COLUMNS].copy()

price_data["Date"] = pd.to_datetime(price_data["Date"])

# ==========================================================================================
# STRATEGY 1 — CELL 13: BUILD BACKTEST PRICE WINDOW
# ==========================================================================================

def build_backtest_price_window(
    rebalancing_schedule,
    price_data,
    validation_data,
):
    """
    Build daily adjusted closing prices across the complete validation
    period, starting from the first execution session.
    """

    daily_prices = {}

    for horizon, schedule in rebalancing_schedule.items():

        selected_symbols = schedule["stocks"]["Original_Symbol"].unique()

        execution_dates = pd.to_datetime(
            schedule["stocks"]["Execution_Date"]
        )

        validation_dates = pd.to_datetime(
            validation_data[horizon]["datasets"]["validation"]["dates"]["Date"]
        )

        start_date = execution_dates.min()
        end_date = validation_dates.max()

        period_prices = price_data[
            price_data["Original_Symbol"].isin(selected_symbols)
            & price_data["Date"].between(start_date, end_date)
        ]

        daily_prices[horizon] = (
            period_prices.pivot(
                index="Date",
                columns="Original_Symbol",
                values="Adj Close",
            )
            .sort_index()
        )

    return daily_prices


daily_portfolio_prices = build_backtest_price_window(
    rebalancing_schedule=rebalancing_schedule,
    price_data=price_data,
    validation_data={
        "21D": processed_21d,
        "63D": processed_63d,
    },
)





# Backtesting Engine


def execute_portfolio_rebalancing(
    cash,
    positions,
    target_stocks,
    execution_prices,
):
    """
    Rebalance the portfolio using next-session adjusted opening prices.
    Account for existing holdings, transaction costs, and slippage.
    """

    holdings = positions.copy()
    prices = execution_prices.set_index("Original_Symbol")["Adjusted_Open"]

    all_symbols = set(holdings) | set(target_stocks["Original_Symbol"])

    missing_symbols = all_symbols - set(prices.index)
    if missing_symbols:
        raise ValueError(f"Missing execution prices: {sorted(missing_symbols)}")

    portfolio_value = cash + sum(
        shares * prices[symbol]
        for symbol, shares in holdings.items()
    )

    cost_rate = TRANSACTION_COST + SLIPPAGE

    # Reserve sufficient cash for trading costs
    investable_value = portfolio_value * (1 - 2 * cost_rate)

    target_weights = dict(
        zip(
            target_stocks["Original_Symbol"],
            target_stocks["Portfolio_Weight"],
        )
    )

    trades = []

    for symbol in sorted(all_symbols):

        price = prices[symbol]
        current_shares = holdings.get(symbol, 0.0)
        current_value = current_shares * price

        target_value = investable_value * target_weights.get(symbol, 0.0)
        trade_value = target_value - current_value

        if abs(trade_value) < 1e-8:
            continue

        trade_shares = trade_value / price

        if not ALLOW_FRACTIONAL_SHARES:
            trade_shares = (
                np.floor(trade_shares)
                if trade_shares > 0
                else np.ceil(trade_shares)
            )
            trade_value = trade_shares * price

        execution_cost = abs(trade_value) * cost_rate

        if trade_value > 0:
            cash -= trade_value + execution_cost
            holdings[symbol] = current_shares + trade_shares
            side = "BUY"
        else:
            cash += abs(trade_value) - execution_cost
            holdings[symbol] = current_shares + trade_shares
            side = "SELL"

        if abs(holdings[symbol]) < 1e-8:
            holdings.pop(symbol)

        trades.append({
            "Original_Symbol": symbol,
            "Side": side,
            "Trade_Shares": abs(trade_shares),
            "Execution_Price": price,
            "Trade_Value": abs(trade_value),
            "Transaction_Cost": execution_cost,
        })

    return cash, holdings, pd.DataFrame(trades)


# ==========================================================================================
# STRATEGY 1 — CELL 15: CALCULATE PORTFOLIO VALUE
# ==========================================================================================

def calculate_portfolio_value(cash, positions, closing_prices):
    """
    Calculate portfolio market value using adjusted closing prices.
    """

    holdings_value = 0.0
    holdings_details = []

    for symbol, shares in positions.items():

        if symbol not in closing_prices.index:
            raise ValueError(f"Missing closing price for held stock: {symbol}")

        price = closing_prices.loc[symbol]

        if pd.isna(price):
            raise ValueError(f"Invalid closing price for held stock: {symbol}")

        market_value = shares * price
        holdings_value += market_value

        holdings_details.append({
            "Original_Symbol": symbol,
            "Shares": shares,
            "Adjusted_Close": price,
            "Market_Value": market_value,
        })

    total_value = cash + holdings_value

    return {
        "Cash": cash,
        "Holdings_Value": holdings_value,
        "Portfolio_Value": total_value,
        "Holdings": pd.DataFrame(holdings_details),
    }

# ==========================================================================================
# STRATEGY 1 — CELL 16: RUN PORTFOLIO BACKTEST
# ==========================================================================================

def run_portfolio_backtest(
    horizon,
    rebalancing_schedule,
    price_data,
    daily_prices,
):
    """
    Run a historical portfolio simulation for one prediction horizon.
    """

    schedule = rebalancing_schedule[horizon]["stocks"].copy()
    schedule["Execution_Date"] = pd.to_datetime(schedule["Execution_Date"])

    execution_dates = set(schedule["Execution_Date"])

    cash = INITIAL_INVESTMENT
    positions = {}

    equity_records = []
    trade_records = []

    for current_date in daily_prices.index:

        # Execute scheduled rebalancing at market open
        if current_date in execution_dates:

            target_stocks = schedule[
                schedule["Execution_Date"] == current_date
            ]

            required_symbols = (
                set(positions)
                | set(target_stocks["Original_Symbol"])
            )

            execution_prices = price_data[
                (price_data["Date"] == current_date)
                & price_data["Original_Symbol"].isin(required_symbols)
            ]

            cash, positions, trades = execute_portfolio_rebalancing(
                cash=cash,
                positions=positions,
                target_stocks=target_stocks,
                execution_prices=execution_prices,
            )

            if not trades.empty:
                trades["Execution_Date"] = current_date
                trades["Horizon"] = horizon
                trade_records.append(trades)

        # Calculate portfolio value at market close
        closing_prices = daily_prices.loc[current_date]

        valuation = calculate_portfolio_value(
            cash=cash,
            positions=positions,
            closing_prices=closing_prices,
        )

        equity_records.append({
            "Date": current_date,
            "Cash": valuation["Cash"],
            "Holdings_Value": valuation["Holdings_Value"],
            "Portfolio_Value": valuation["Portfolio_Value"],
            "Open_Positions": len(positions),
        })

    equity_curve = (
        pd.DataFrame(equity_records)
        .set_index("Date")
    )

    trades_df = (
        pd.concat(trade_records, ignore_index=True)
        if trade_records
        else pd.DataFrame()
    )

    return {
        "equity_curve": equity_curve,
        "trades": trades_df,
        "final_cash": cash,
        "final_positions": positions,
    }

def calculate_performance_metrics(equity_curve, initial_capital):
    """
    Calculate portfolio return and risk metrics.
    """

    portfolio_value = equity_curve["Portfolio_Value"].copy()

    # Include initial capital when calculating the first daily return
    previous_values = portfolio_value.shift(1)
    previous_values.iloc[0] = initial_capital

    daily_returns = portfolio_value / previous_values - 1

    # Cumulative performance
    cumulative_returns = portfolio_value / initial_capital - 1

    # Annualized performance
    trading_sessions = len(portfolio_value)
    total_return = portfolio_value.iloc[-1] / initial_capital - 1

    cagr = (
        (portfolio_value.iloc[-1] / initial_capital)
        ** (252 / trading_sessions)
    ) - 1

    annualized_volatility = daily_returns.std(ddof=1) * np.sqrt(252)

    sharpe_ratio = (
        daily_returns.mean() / daily_returns.std(ddof=1) * np.sqrt(252)
        if daily_returns.std(ddof=1) > 0
        else np.nan
    )

    # Drawdown
    wealth_index = pd.concat([
        pd.Series([initial_capital]),
        portfolio_value.reset_index(drop=True),
    ])

    running_peak = wealth_index.cummax()
    drawdown = wealth_index / running_peak - 1

    maximum_drawdown = drawdown.min()

    # Daily return statistics
    positive_days = (daily_returns > 0).mean()

    metrics = {
        "Initial Capital": initial_capital,
        "Final Portfolio Value": portfolio_value.iloc[-1],
        "Total Return": total_return,
        "CAGR": cagr,
        "Annualized Volatility": annualized_volatility,
        "Sharpe Ratio": sharpe_ratio,
        "Maximum Drawdown": maximum_drawdown,
        "Positive Days": positive_days,
        "Trading Sessions": trading_sessions,
        "Average Daily Return": daily_returns.mean(),
        "Best Daily Return": daily_returns.max(),
        "Worst Daily Return": daily_returns.min(),
    }

    return metrics, daily_returns, cumulative_returns, drawdown.iloc[1:].reset_index(drop=True)





# ==========================================================================================
# STRATEGY 1 — CELL 17: EXECUTE PORTFOLIO BACKTEST
# ==========================================================================================

HORIZON_KEY = f"{PREDICTION_HORIZON}D"

backtest_results = run_portfolio_backtest(
    horizon=HORIZON_KEY,
    rebalancing_schedule=rebalancing_schedule,
    price_data=price_data,
    daily_prices=daily_portfolio_prices[HORIZON_KEY],
)

equity_curve = backtest_results["equity_curve"]
trades_df = backtest_results["trades"]



performance_metrics, daily_returns, cumulative_returns, drawdown = (
    calculate_performance_metrics(
        equity_curve=equity_curve,
        initial_capital=INITIAL_INVESTMENT,
    )
)

performance_report = pd.DataFrame(
    performance_metrics.items(),
    columns=["Metric", "Value"],
)



PREDICTION_HORIZON = 63
HORIZON_KEY = f"{PREDICTION_HORIZON}D"

backtest_results_63D = run_portfolio_backtest(
    horizon=HORIZON_KEY,
    rebalancing_schedule=rebalancing_schedule,
    price_data=price_data,
    daily_prices=daily_portfolio_prices[HORIZON_KEY],
)

equity_curve_63D = backtest_results_63D["equity_curve"]
trades_df_63D = backtest_results_63D["trades"]


performance_metrics_63D, daily_returns_63D, cumulative_returns_63D, drawdown_63D = (
    calculate_performance_metrics(
        equity_curve=equity_curve_63D,
        initial_capital=INITIAL_INVESTMENT,
    )
)

performance_report = pd.DataFrame(
    performance_metrics_63D.items(),
    columns=["Metric", "Value"],
)


