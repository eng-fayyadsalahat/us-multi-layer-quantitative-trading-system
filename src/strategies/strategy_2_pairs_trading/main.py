# =============================================================================
# STRATEGY 2 — MAIN EXECUTION PIPELINES
# =============================================================================

import numpy as np
import pandas as pd

from .config import (
    PORTFOLIO_CONFIG,
    SIMULATION_CONFIG,
    STRATEGY_2_RISK_CONFIG,
    INITIAL_CAPITAL,
    PAIR_CATEGORICAL_FEATURE_COLUMNS,
    PAIR_BINARY_FEATURE_COLUMN,
    PAIR_BINARY_MISSING_INDICATOR,
)
from .models.model_persistence import LOAD_STRATEGY_2_MODELS
from .models.pair_model import (
    get_pair_numeric_features,
    prepare_pair_features,
)
from .models.predictions import (
    generate_stock_predictions,
    generate_pair_strategy_input,
)
from .signals.signal_generator import (
    GENERATE_PAIR_SIGNALS,
    APPLY_PAIR_LIQUIDITY_FILTER,
)
from .signals.pair_ranking import RANK_PAIRS_DAILY
from .portfolio.portfolio_builder import BUILD_DAILY_PORTFOLIO
from .simulation.risk_management import (
    RUN_STRATEGY_2_RISK_MANAGEMENT_SIMULATION,
)
from .performance.metrics import (
    CALCULATE_TRADE_PERFORMANCE,
    CALCULATE_EQUITY_PERFORMANCE,
)
from .performance.benchmark import BUILD_STOCK_BENCHMARK

from pathlib import Path
import json

from .config import (
    STOCK_IDENTIFIER_COLUMNS,
    PAIR_FEATURES_FILE,
    MODEL_DIR,
    MODEL_FILE,
    STRATEGY_2_OUTPUT_DIR,
)

from .data.data_loader import load_stock_source
from .data.stock_dataset import get_stock_feature_columns

from .train import TRAIN_STRATEGY_2

from .models.model_persistence import (
    SAVE_STRATEGY_2_MODELS,
    LOAD_STRATEGY_2_MODELS,
)

from ..result_persistence import SAVE_STRATEGY_RESULTS


# =============================================================================
# MODEL BUNDLE RESOLUTION
# =============================================================================

def _RESOLVE_MODEL_BUNDLE(MODEL_BUNDLE=None, MODEL_FILE=None):
    if MODEL_BUNDLE is not None:
        return MODEL_BUNDLE

    if MODEL_FILE is not None:
        return LOAD_STRATEGY_2_MODELS(MODEL_FILE)

    raise ValueError(
        "Provide MODEL_BUNDLE or MODEL_FILE containing trained models."
    )


# =============================================================================
# DAILY SIGNAL GENERATION — INFERENCE ONLY
# =============================================================================

def RUN_STRATEGY_2_SIGNALS(
    STOCK_FEATURE_DF,
    PAIR_FEATURE_DF,
    MODEL_BUNDLE=None,
    MODEL_FILE=None,
    PORTFOLIO_CONFIG_OVERRIDE=None,
):
    """Generate stock/pair predictions, signals, and daily portfolio candidates.

    STOCK_FEATURE_DF must contain Date, Original_Symbol, and the approved
    stock model features.
    PAIR_FEATURE_DF must contain Date, Pair_ID, Symbol_A, Symbol_B, the
    approved pair model features, Spread_ZScore_60D, and both liquidity flags.
    No future target or realized return is used by this function.
    """

    BUNDLE = _RESOLVE_MODEL_BUNDLE(MODEL_BUNDLE, MODEL_FILE)

    REQUIRED_STOCK_IDENTIFIERS = ["Date", "Original_Symbol"]
    if not set(REQUIRED_STOCK_IDENTIFIERS).issubset(STOCK_FEATURE_DF.columns):
        raise ValueError("STOCK_FEATURE_DF is missing stock identifiers.")

    STOCK_FEATURE_COLUMNS = BUNDLE["stock_feature_columns"]
    MISSING_STOCK_FEATURES = [
        COLUMN for COLUMN in STOCK_FEATURE_COLUMNS
        if COLUMN not in STOCK_FEATURE_DF.columns
    ]
    if MISSING_STOCK_FEATURES:
        raise ValueError(
            f"Missing stock features: {MISSING_STOCK_FEATURES}"
        )

    STOCK_X_RAW = STOCK_FEATURE_DF[STOCK_FEATURE_COLUMNS].astype(np.float32)
    STOCK_X_IMPUTED = BUNDLE["stock_imputer"].transform(STOCK_X_RAW)
    STOCK_X_SCALED = BUNDLE["stock_scaler"].transform(STOCK_X_IMPUTED)
    STOCK_PREDICTIONS = BUNDLE["stock_model"].predict(STOCK_X_SCALED)

    STOCK_PREDICTIONS_DF = generate_stock_predictions(
        identifiers_df=STOCK_FEATURE_DF[REQUIRED_STOCK_IDENTIFIERS],
        predictions=STOCK_PREDICTIONS,
    )

    REQUIRED_PAIR_IDENTIFIERS = [
        "Date", "Pair_ID", "Symbol_A", "Symbol_B"
    ]
    if not set(REQUIRED_PAIR_IDENTIFIERS).issubset(PAIR_FEATURE_DF.columns):
        raise ValueError("PAIR_FEATURE_DF is missing pair identifiers.")

    # PAIR_NUMERIC_FEATURE_COLUMNS = get_pair_numeric_features(PAIR_FEATURE_DF)
    PAIR_NUMERIC_FEATURE_COLUMNS = [
    COLUMN
    for COLUMN in BUNDLE["pair_numeric_imputer"].feature_names_in_
    if COLUMN != PAIR_BINARY_FEATURE_COLUMN
    ]
    PAIR_RAW_FEATURES = prepare_pair_features(
        PAIR_FEATURE_DF,
        PAIR_NUMERIC_FEATURE_COLUMNS,
    )

    PAIR_NUMERIC_INPUT_COLUMNS = (
        PAIR_NUMERIC_FEATURE_COLUMNS + [PAIR_BINARY_FEATURE_COLUMN]
    )
    PAIR_NUMERIC_VALUES = BUNDLE["pair_numeric_imputer"].transform(
        PAIR_RAW_FEATURES[PAIR_NUMERIC_INPUT_COLUMNS].astype(np.float32)
    )
    PAIR_MISSING_INDICATOR = PAIR_RAW_FEATURES[
        [PAIR_BINARY_MISSING_INDICATOR]
    ].to_numpy(dtype=np.float32)
    PAIR_CATEGORICAL_VALUES = BUNDLE["pair_categorical_encoder"].transform(
        PAIR_RAW_FEATURES[PAIR_CATEGORICAL_FEATURE_COLUMNS]
    )

    PAIR_FEATURE_MATRIX = pd.DataFrame(
        np.column_stack([
            PAIR_NUMERIC_VALUES,
            PAIR_MISSING_INDICATOR,
            PAIR_CATEGORICAL_VALUES,
        ]),
        columns=BUNDLE["pair_feature_columns"],
        index=PAIR_RAW_FEATURES.index,
        dtype=np.float32,
    )

    PAIR_PREDICTIONS = BUNDLE["pair_model"].predict(PAIR_FEATURE_MATRIX)

    STRATEGY_INPUT_DF, PREDICTION_AUDIT = generate_pair_strategy_input(
        pair_df=PAIR_FEATURE_DF,
        stock_predictions_df=STOCK_PREDICTIONS_DF,
        pair_predictions=PAIR_PREDICTIONS,
    )

    SIGNALS_DF, SIGNAL_AUDIT = GENERATE_PAIR_SIGNALS(STRATEGY_INPUT_DF)
    LIQUIDITY_DF, LIQUIDITY_AUDIT = APPLY_PAIR_LIQUIDITY_FILTER(SIGNALS_DF)
    RANKED_DF, RANK_AUDIT = RANK_PAIRS_DAILY(LIQUIDITY_DF)

    ACTIVE_PORTFOLIO_CONFIG = (
        PORTFOLIO_CONFIG
        if PORTFOLIO_CONFIG_OVERRIDE is None
        else PORTFOLIO_CONFIG_OVERRIDE
    )

    PORTFOLIO_DF, PORTFOLIO_AUDIT_DF, PORTFOLIO_AUDIT = (
        BUILD_DAILY_PORTFOLIO(
            RANKED_PAIRS_DF=RANKED_DF,
            CONFIG=ACTIVE_PORTFOLIO_CONFIG,
        )
    )

    return {
        "Stock_Predictions": STOCK_PREDICTIONS_DF,
        "Pair_Predictions": STRATEGY_INPUT_DF,
        "Pair_Signals": SIGNALS_DF,
        "Liquidity_Eligible_Pairs": LIQUIDITY_DF,
        "Ranked_Pairs": RANKED_DF,
        "Daily_Portfolio": PORTFOLIO_DF,
        "Daily_Portfolio_Audit": PORTFOLIO_AUDIT_DF,
        "Audits": {
            "Prediction_Integration": PREDICTION_AUDIT,
            "Signal_Generation": SIGNAL_AUDIT,
            "Liquidity_Filter": LIQUIDITY_AUDIT,
            "Daily_Ranking": RANK_AUDIT,
            "Portfolio": PORTFOLIO_AUDIT,
        },
    }


# =============================================================================
# HISTORICAL BACKTEST — RISK-MANAGED SIMULATION
# =============================================================================

def RUN_STRATEGY_2_BACKTEST(
    CANDIDATES_DF,
    PATH_DF,
    TRADING_DATES,
    SIM_CONFIG_OVERRIDE=None,
    RISK_CONFIG_OVERRIDE=None,
    INCLUDE_BENCHMARK=False,
    BENCHMARK_PRICES_DF=None,
    BENCHMARK_SYMBOLS=None,
):
    """Run the historical risk-managed simulation on prepared candidates/path.

    CANDIDATES_DF must contain Entry_Date, Signal, Pair_ID, and
    Predicted_Pair_Return_63D. For convenience, Date and Trade_Signal are
    accepted and renamed when the simulation-specific names are absent.

    PATH_DF must contain Date, Entry_Date, Pair_ID, Pair_Return_Since_Entry,
    and Holding_Sessions, with one path per candidate pair/entry.

    Benchmark comparison is optional. When INCLUDE_BENCHMARK=True, provide
    BENCHMARK_PRICES_DF with Date, Original_Symbol, and Adj Close, plus the
    BENCHMARK_SYMBOLS to include in the equal-weight buy-and-hold benchmark.
    Benchmark dates must match the strategy equity-curve dates exactly.
    """

    CANDIDATES = CANDIDATES_DF.copy()

    if "Entry_Date" not in CANDIDATES.columns and "Date" in CANDIDATES.columns:
        CANDIDATES = CANDIDATES.rename(columns={"Date": "Entry_Date"})

    if "Signal" not in CANDIDATES.columns and "Trade_Signal" in CANDIDATES.columns:
        CANDIDATES = CANDIDATES.rename(columns={"Trade_Signal": "Signal"})

    REQUIRED_CANDIDATE_COLUMNS = [
        "Entry_Date",
        "Signal",
        "Pair_ID",
        "Predicted_Pair_Return_63D",
    ]
    MISSING = [
        COLUMN for COLUMN in REQUIRED_CANDIDATE_COLUMNS
        if COLUMN not in CANDIDATES.columns
    ]
    if MISSING:
        raise ValueError(f"Missing backtest candidate columns: {MISSING}")

    REQUIRED_PATH_COLUMNS = [
        "Date",
        "Entry_Date",
        "Pair_ID",
        "Pair_Return_Since_Entry",
        "Holding_Sessions",
    ]
    MISSING = [
        COLUMN for COLUMN in REQUIRED_PATH_COLUMNS
        if COLUMN not in PATH_DF.columns
    ]
    if MISSING:
        raise ValueError(f"Missing backtest path columns: {MISSING}")

    SIM_CONFIG = (
        SIMULATION_CONFIG.copy()
        if SIM_CONFIG_OVERRIDE is None
        else SIM_CONFIG_OVERRIDE.copy()
    )
    RISK_CONFIG = (
        STRATEGY_2_RISK_CONFIG.copy()
        if RISK_CONFIG_OVERRIDE is None
        else RISK_CONFIG_OVERRIDE.copy()
    )

    CLOSED_TRADES_DF, OPEN_POSITIONS_DF, DAILY_AUDIT_DF, SUMMARY = (
        RUN_STRATEGY_2_RISK_MANAGEMENT_SIMULATION(
            CANDIDATES_DF=CANDIDATES,
            PATH_DF=PATH_DF,
            TRADING_DATES=TRADING_DATES,
            SIM_CONFIG=SIM_CONFIG,
            RISK_CONFIG=RISK_CONFIG,
        )
    )

    if CLOSED_TRADES_DF.empty:
        CLOSED_TRADES_DF = pd.DataFrame(columns=[
            "Net_PnL", "Gross_PnL", "Holding_Sessions"
        ])

    TRADE_METRICS = CALCULATE_TRADE_PERFORMANCE(
        TRADES_DF=CLOSED_TRADES_DF,
        STRATEGY_NAME="Strategy 2 — Sector-Aware Pairs Trading",
        INITIAL_CAPITAL=SIM_CONFIG["INITIAL_CAPITAL"],
    )

    EQUITY_METRICS, EQUITY_DF = CALCULATE_EQUITY_PERFORMANCE(
        AUDIT_DF=DAILY_AUDIT_DF,
        INITIAL_CAPITAL=SIM_CONFIG["INITIAL_CAPITAL"],
    )

    BENCHMARK_RESULT = None
    BENCHMARK_COMPARISON = None

    if INCLUDE_BENCHMARK:
        if BENCHMARK_PRICES_DF is None or BENCHMARK_SYMBOLS is None:
            raise ValueError(
                "When INCLUDE_BENCHMARK=True, provide both "
                "BENCHMARK_PRICES_DF and BENCHMARK_SYMBOLS."
            )

        if EQUITY_DF.empty:
            raise ValueError(
                "Cannot build a benchmark comparison from an empty equity curve."
            )

        BENCHMARK_START = pd.to_datetime(EQUITY_DF["Date"].min())
        BENCHMARK_END = pd.to_datetime(EQUITY_DF["Date"].max())

        BENCHMARK_INPUT = BENCHMARK_PRICES_DF.copy()
        BENCHMARK_INPUT["Date"] = pd.to_datetime(BENCHMARK_INPUT["Date"])
        BENCHMARK_INPUT = BENCHMARK_INPUT.loc[
            BENCHMARK_INPUT["Date"].between(BENCHMARK_START, BENCHMARK_END)
        ].copy()

        BENCHMARK_RESULT = BUILD_STOCK_BENCHMARK(
            PRICES_DF=BENCHMARK_INPUT,
            SYMBOLS=BENCHMARK_SYMBOLS,
            INITIAL_CAPITAL=SIM_CONFIG["INITIAL_CAPITAL"],
        )

        STRATEGY_DATES = pd.DatetimeIndex(
            pd.to_datetime(EQUITY_DF["Date"])
        )
        BENCHMARK_DATES = pd.DatetimeIndex(
            pd.to_datetime(BENCHMARK_RESULT["Equity_Curve"]["Date"])
        )

        if not STRATEGY_DATES.equals(BENCHMARK_DATES):
            raise ValueError(
                "Benchmark and strategy equity curves do not have identical "
                "trading dates. Supply complete benchmark prices for the "
                "strategy evaluation period."
            )

        STRATEGY_COMPARISON = EQUITY_DF[
            ["Date", "Marked_Equity"]
        ].rename(columns={"Marked_Equity": "Strategy_Equity"})

        BENCHMARK_COMPARISON = STRATEGY_COMPARISON.merge(
            BENCHMARK_RESULT["Equity_Curve"][
                ["Date", "Benchmark_Equity"]
            ],
            on="Date",
            how="inner",
            validate="one_to_one",
        )

        BENCHMARK_COMPARISON["Strategy_Return"] = (
            BENCHMARK_COMPARISON["Strategy_Equity"]
            / SIM_CONFIG["INITIAL_CAPITAL"] - 1
        )
        BENCHMARK_COMPARISON["Benchmark_Return"] = (
            BENCHMARK_COMPARISON["Benchmark_Equity"]
            / SIM_CONFIG["INITIAL_CAPITAL"] - 1
        )

    return {
        "Closed_Trades": CLOSED_TRADES_DF,
        "Open_Positions": OPEN_POSITIONS_DF,
        "Daily_Audit": DAILY_AUDIT_DF,
        "Summary": SUMMARY,
        "Trade_Metrics": TRADE_METRICS,
        "Equity_Metrics": EQUITY_METRICS,
        "Equity_Curve": EQUITY_DF,
        "Benchmark": BENCHMARK_RESULT,
        "Benchmark_Comparison": BENCHMARK_COMPARISON,
    }
# =============================================================================
# STRATEGY 2 — OUTPUT PERSISTENCE
# =============================================================================

def SAVE_STRATEGY_2_OUTPUTS(RESULTS, OUTPUT_DIR):

    OUTPUT_DIR = Path(OUTPUT_DIR)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    SAVED_FILES = {}

    for NAME, VALUE in RESULTS.items():

        if isinstance(VALUE, pd.DataFrame):

            OUTPUT_FILE = OUTPUT_DIR / f"{NAME.lower()}.parquet"

            VALUE.to_parquet(
                OUTPUT_FILE,
                index=False,
            )

            SAVED_FILES[NAME] = str(OUTPUT_FILE)

    AUDIT_DATA = RESULTS.get("Audits", {})

    AUDIT_FILE = OUTPUT_DIR / "strategy_2_audits.json"

    with open(AUDIT_FILE, "w", encoding="utf-8") as FILE:
        json.dump(
            AUDIT_DATA,
            FILE,
            indent=4,
            default=str,
        )

    SAVED_FILES["Audits"] = str(AUDIT_FILE)

    return {
        "Status": "SAVED",
        "Output_Directory": str(OUTPUT_DIR),
        "Files": SAVED_FILES,
    }


# =============================================================================
# STRATEGY 2 — AUTOMATIC EXECUTION
# =============================================================================

def RUN_STRATEGY_2():

    print("\n" + "=" * 65)
    print("STRATEGY 2 — PAIRS TRADING")
    print("=" * 65)

    # ---------------------------------------------------------
    # 1. Load or train models
    # ---------------------------------------------------------

    if MODEL_FILE.is_file():

        print("\nLoading saved Strategy 2 models...")

        MODEL_BUNDLE = LOAD_STRATEGY_2_MODELS(
            MODEL_FILE
        )

        MODEL_STATUS = "LOADED"

    else:

        print("\nNo saved model bundle found.")
        print("Training Strategy 2 models...")

        TRAINING_RESULTS = TRAIN_STRATEGY_2()

        STOCK_RESULT = TRAINING_RESULTS["stock"]
        PAIR_RESULT = TRAINING_RESULTS["pair"]

        SAVE_RESULT = SAVE_STRATEGY_2_MODELS(
            STOCK_MODEL=STOCK_RESULT["model"],
            STOCK_IMPUTER=STOCK_RESULT["imputer"],
            STOCK_SCALER=STOCK_RESULT["scaler"],
            STOCK_FEATURE_COLUMNS=STOCK_RESULT["feature_columns"],

            PAIR_MODEL=PAIR_RESULT["model"],
            PAIR_NUMERIC_IMPUTER=PAIR_RESULT["numeric_imputer"],
            PAIR_CATEGORICAL_ENCODER=PAIR_RESULT["categorical_encoder"],
            PAIR_FEATURE_COLUMNS=PAIR_RESULT["feature_columns"],

            OUTPUT_DIR=MODEL_DIR,
        )

        print(f"Models saved: {SAVE_RESULT['File']}")

        MODEL_BUNDLE = LOAD_STRATEGY_2_MODELS(
            MODEL_FILE
        )

        MODEL_STATUS = "TRAINED_AND_SAVED"

    # ---------------------------------------------------------
    # 2. Validate model bundle
    # ---------------------------------------------------------

    REQUIRED_MODEL_KEYS = [
        "stock_model",
        "stock_imputer",
        "stock_scaler",
        "stock_feature_columns",
        "pair_model",
        "pair_numeric_imputer",
        "pair_categorical_encoder",
        "pair_feature_columns",
    ]

    MISSING_KEYS = [
        KEY
        for KEY in REQUIRED_MODEL_KEYS
        if KEY not in MODEL_BUNDLE
    ]

    if MISSING_KEYS:
        raise ValueError(
            f"Invalid Strategy 2 model bundle. "
            f"Missing keys: {MISSING_KEYS}"
        )

    # ---------------------------------------------------------
    # 3. Load stock inference data
    # ---------------------------------------------------------

    print("\nLoading stock inference data...")

    STOCK_FEATURE_COLUMNS = MODEL_BUNDLE[
        "stock_feature_columns"
    ]

    STOCK_REQUIRED_COLUMNS = (
        STOCK_IDENTIFIER_COLUMNS
        + STOCK_FEATURE_COLUMNS
    )

    STOCK_FEATURE_DF = load_stock_source(
        columns=STOCK_REQUIRED_COLUMNS
    )

    STOCK_FEATURE_DF["Date"] = pd.to_datetime(
        STOCK_FEATURE_DF["Date"]
    )

    # ---------------------------------------------------------
    # 4. Load pair inference data
    # ---------------------------------------------------------

    print("\nLoading pair inference data...")

    if not PAIR_FEATURES_FILE.is_file():
        raise FileNotFoundError(
            f"Pair inference dataset not found: "
            f"{PAIR_FEATURES_FILE}"
        )

    PAIR_FEATURE_DF = pd.read_parquet(
        PAIR_FEATURES_FILE
    )

    PAIR_FEATURE_DF["Date"] = pd.to_datetime(
        PAIR_FEATURE_DF["Date"]
    )

    # ---------------------------------------------------------
    # 5. Generate predictions and signals
    # ---------------------------------------------------------

    print("\nGenerating Strategy 2 predictions and signals...")

    RESULTS = RUN_STRATEGY_2_SIGNALS(
        STOCK_FEATURE_DF=STOCK_FEATURE_DF,
        PAIR_FEATURE_DF=PAIR_FEATURE_DF,
        MODEL_BUNDLE=MODEL_BUNDLE,
    )

    # ---------------------------------------------------------
    # 6. Save strategy outputs
    # ---------------------------------------------------------

    print("\nSaving Strategy 2 outputs...")

    OUTPUT_SAVE_RESULT = SAVE_STRATEGY_2_OUTPUTS(
        RESULTS=RESULTS,
        OUTPUT_DIR=STRATEGY_2_OUTPUT_DIR,
    )

    # ---------------------------------------------------------
    # 7. Execution summary
    # ---------------------------------------------------------

    RESULTS["Execution"] = {
        "Model_Status": MODEL_STATUS,
        "Model_File": str(MODEL_FILE),
        "Output_Save_Status": OUTPUT_SAVE_RESULT["Status"],
        "Output_Directory": str(STRATEGY_2_OUTPUT_DIR),
        "Stock_Input_Rows": len(STOCK_FEATURE_DF),
        "Pair_Input_Rows": len(PAIR_FEATURE_DF),
    }

    print("\n" + "=" * 65)
    print("STRATEGY 2 COMPLETED")
    print("=" * 65)

    print(f"Model status: {MODEL_STATUS}")
    print(f"Stock input rows: {len(STOCK_FEATURE_DF):,}")
    print(f"Pair input rows: {len(PAIR_FEATURE_DF):,}")
    print(f"Output directory: {STRATEGY_2_OUTPUT_DIR}")

    SAVE_STRATEGY_RESULTS(
    STRATEGY_NAME="strategy_2",
    RESULTS=RESULTS
    )
    return RESULTS