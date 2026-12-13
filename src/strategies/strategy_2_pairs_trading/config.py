# =============================================================================
# STRATEGY 2 — PAIRS TRADING CONFIGURATION
# =============================================================================

from pathlib import Path


# =============================================================================
# PROJECT PATHS
# =============================================================================

def _find_project_root():
    CURRENT = Path(__file__).resolve()

    for candidate in CURRENT.parents:
        if (
            (candidate / "data" / "final_datasets").is_dir()
            and (candidate / "src").is_dir()
        ):
            return candidate

    raise FileNotFoundError(
        "Project root could not be identified."
    )

PROJECT_ROOT = _find_project_root()

TRAINING_DIR = (
    PROJECT_ROOT
    / "data/final_datasets/dataset_to_train/strategy_2_pairs_trading"
)

STOCK_SOURCE_FILE = (
    PROJECT_ROOT
    / "data/final_datasets/pairs_trading/pairs_trading_dataset.parquet"
)

STOCK_FEATURE_GROUPS_FILE = TRAINING_DIR / "strategy_2_feature_groups.json"

PAIR_DATASET_FILE = (
    TRAINING_DIR / "strategy_2_pair_training_dataset.parquet"
)

PAIR_FEATURE_GROUPS_FILE = TRAINING_DIR / "strategy_2_feature_groups.json"


# =============================================================================
# MODEL 1 — STOCK-LEVEL CONFIGURATION
# =============================================================================

STOCK_IDENTIFIER_COLUMNS = [
    "Date",
    "Original_Symbol",
]

STOCK_TARGET_SOURCE = "Adj Close"
STOCK_TARGET_COLUMN = "Future_Adj_Close_60D"
STOCK_FUTURE_DATE_COLUMN = "Future_Date_60D"

STOCK_TARGET_HORIZON = 60


# =============================================================================
# MODEL 2 — PAIR-LEVEL CONFIGURATION
# =============================================================================

PAIR_IDENTIFIER_COLUMNS = [
    "Date",
    "Pair_ID",
    "Symbol_A",
    "Symbol_B",
]

PAIR_TARGET_COLUMN = "Target_Pair_Return_63D"

PAIR_EXCLUDED_FEATURE_COLUMNS = [
    "Window_Start",
    "Window_End",
]

PAIR_CATEGORICAL_FEATURE_COLUMNS = [
    "Pair_Strategy",
]

PAIR_BINARY_FEATURE_COLUMN = "Cointegration_FDR_Significant"

PAIR_BINARY_MISSING_INDICATOR = (
    "Cointegration_FDR_Significant_Missing"
)


# =============================================================================
# PORTFOLIO CONFIGURATION
# =============================================================================

PORTFOLIO_CONFIG = {
    "MAX_OPEN_PAIRS": 10,
    "MIN_EXPECTED_RETURN": 0.00,
    "RANKING_METHOD": "PREDICTED_RETURN",

    "PREVENT_STOCK_OVERLAP": True,
    "MAX_STOCK_EXPOSURE": 1,

    "ALLOCATION_METHOD": "EQUAL_WEIGHT",
    "MAX_PORTFOLIO_ALLOCATION": 1.00,
    "MAX_PAIR_ALLOCATION": 0.10,

    "ALLOW_LONG_SPREAD": True,
    "ALLOW_SHORT_SPREAD": True,
}


# =============================================================================
# POSITION SIZING CONFIGURATION
# =============================================================================

POSITION_SIZING_CONFIG = {
    "INITIAL_CAPITAL": 100_000.00,
    "ALLOW_FRACTIONAL_SHARES": True,
    "SHARE_DECIMALS": 6,
}


# =============================================================================
# BASE SIMULATION CONFIGURATION
# =============================================================================

INITIAL_CAPITAL = 100_000.0

SIMULATION_CONFIG = {
    "INITIAL_CAPITAL": INITIAL_CAPITAL,
    "MAX_OPEN_POSITIONS": 10,
    "MAX_PAIR_ALLOCATION": 0.10,
    "MAX_PORTFOLIO_ALLOCATION": 1.00,
    "ALLOCATION_METHOD": "EQUAL_WEIGHT",
    "REINVEST_PROFITS": True,

    "PREDICTION_HORIZON": 63,
    "MAX_ENTRIES_PER_PAIR": 1,
    "MIN_PREDICTED_RETURN": 0.00,
    "ALLOW_LONG_SPREAD": True,
    "ALLOW_SHORT_SPREAD": True,

    "ENTRY_PRICE_COLUMN": "Adj Close",
    "EXIT_RULE": "FIXED_HORIZON",
    "EXIT_AFTER_SESSIONS": 63,

    "TRANSACTION_COST_RATE": 0.0,
    "SHORT_BORROW_COST_RATE": 0.0,

    "DATE_COLUMN": "Date",
    "PAIR_ID_COLUMN": "Pair_ID",
    "SIGNAL_COLUMN": "Trade_Signal",
    "PREDICTION_COLUMN": "Predicted_Pair_Return_63D",
    "REALIZED_RETURN_COLUMN": "Target_Pair_Return_63D",
    "WEIGHT_COLUMN": "Portfolio_Weight",
}


# =============================================================================
# RISK MANAGEMENT CONFIGURATION
# =============================================================================

STRATEGY_2_RISK_CONFIG = {
    "STOP_LOSS": -0.10,
    "TAKE_PROFIT": 0.20,

    "MAX_HOLDING_SESSIONS": 63,

    "ENABLE_STOP_LOSS": True,
    "ENABLE_TAKE_PROFIT": True,

    "EXIT_ON_STOP_LOSS": True,
    "EXIT_ON_TAKE_PROFIT": True,
}


# =============================================================================
# TOP-3 EMPIRICAL STRATEGY CONFIGURATION
# =============================================================================

STRATEGY_2_TOP3_CONFIG = SIMULATION_CONFIG.copy()

STRATEGY_2_TOP3_CONFIG.update({
    "MAX_OPEN_POSITIONS": 3,
    "MAX_PAIR_ALLOCATION": 1.0 / 3.0,
    "MAX_PORTFOLIO_ALLOCATION": 1.0,
    "ALLOCATION_METHOD": "EQUAL_WEIGHT",
    "MAX_ENTRIES_PER_PAIR": 1,
})

STRATEGY_2_TOP3_RISK_CONFIG = STRATEGY_2_RISK_CONFIG.copy()

# =============================================================================
# STRATEGY 2 — RUNTIME PATHS
# =============================================================================

PAIR_FEATURES_FILE = (
    TRAINING_DIR / "strategy_2_pair_features.parquet"
)

MODEL_DIR = (
    PROJECT_ROOT / "data/models/strategy_2"
)

MODEL_FILE = (
    MODEL_DIR / "strategy_2_models.joblib"
)

STRATEGY_2_OUTPUT_DIR = (
    PROJECT_ROOT / "data/strategy_outputs/strategy_2"
)
