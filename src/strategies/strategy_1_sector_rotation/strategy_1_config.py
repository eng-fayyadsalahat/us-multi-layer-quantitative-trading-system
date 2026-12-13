"""Central configuration for Strategy 1: Sector Rotation."""

from pathlib import Path

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]
TRAINING_DIR = (
    PROJECT_ROOT
    / "data"
    / "final_datasets"
    / "dataset_to_train"
    / "strategy_1_sector_rotation"
)

FEATURES_PATH = TRAINING_DIR / "sector_rotation_dataset.parquet"
TARGETS_PATH = TRAINING_DIR / "strategy_1_target_dataset.parquet"

# Investment and portfolio settings
INITIAL_INVESTMENT = 10_000.0
CURRENCY = "USD"
TOP_N_STOCKS = 8
PREDICTION_HORIZONS = ("21D", "63D")
REBALANCE_FREQUENCY = 21
ALLOCATION_METHOD = "equal_weight"
MAX_STOCK_WEIGHT = 1.0
ALLOW_FRACTIONAL_SHARES = True

# Trading costs
TRANSACTION_COST = 0.001
SLIPPAGE = 0.0005

# Execution and evaluation
EXECUTION_DELAY = 1
PREDICTION_SET = "validation"
START_DATE = None
END_DATE = None

# XGBoost parameters used in the supplied experiment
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

CONFIGURATION = {
    "initial_investment": INITIAL_INVESTMENT,
    "currency": CURRENCY,
    "top_n_stocks": TOP_N_STOCKS,
    "prediction_horizons": list(PREDICTION_HORIZONS),
    "allocation_method": ALLOCATION_METHOD,
    "max_stock_weight": MAX_STOCK_WEIGHT,
    "allow_fractional_shares": ALLOW_FRACTIONAL_SHARES,
    "rebalance_frequency": REBALANCE_FREQUENCY,
    "transaction_cost": TRANSACTION_COST,
    "slippage": SLIPPAGE,
    "prediction_set": PREDICTION_SET,
    "start_date": START_DATE,
    "end_date": END_DATE,
    "execution_delay": EXECUTION_DELAY,
}
