# =============================================================================
# STRATEGY 2 — MODEL PERSISTENCE
# =============================================================================

from pathlib import Path
import joblib


def SAVE_STRATEGY_2_MODELS(
    STOCK_MODEL,
    STOCK_IMPUTER,
    STOCK_SCALER,
    STOCK_FEATURE_COLUMNS,
    PAIR_MODEL,
    PAIR_NUMERIC_IMPUTER,
    PAIR_CATEGORICAL_ENCODER,
    PAIR_FEATURE_COLUMNS,
    OUTPUT_DIR,
):
    """Save fitted Strategy 2 models and their preprocessing objects."""

    OUTPUT_DIR = Path(OUTPUT_DIR)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    MODEL_BUNDLE = {
        "stock_model": STOCK_MODEL,
        "stock_imputer": STOCK_IMPUTER,
        "stock_scaler": STOCK_SCALER,
        "stock_feature_columns": list(STOCK_FEATURE_COLUMNS),
        "pair_model": PAIR_MODEL,
        "pair_numeric_imputer": PAIR_NUMERIC_IMPUTER,
        "pair_categorical_encoder": PAIR_CATEGORICAL_ENCODER,
        "pair_feature_columns": list(PAIR_FEATURE_COLUMNS),
    }

    OUTPUT_FILE = OUTPUT_DIR / "strategy_2_models.joblib"
    joblib.dump(MODEL_BUNDLE, OUTPUT_FILE)

    return {
        "Status": "SAVED",
        "File": str(OUTPUT_FILE),
        "Size_MB": round(OUTPUT_FILE.stat().st_size / (1024 ** 2), 2),
    }


def LOAD_STRATEGY_2_MODELS(MODEL_FILE):
    """Load a previously saved Strategy 2 model bundle."""

    MODEL_FILE = Path(MODEL_FILE)

    if not MODEL_FILE.is_file():
        raise FileNotFoundError(f"Model file not found: {MODEL_FILE}")

    return joblib.load(MODEL_FILE)
