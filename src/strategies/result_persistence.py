# =============================================================================
# STRATEGY RESULTS — PERSISTENCE
# =============================================================================

from pathlib import Path
import json
import re

import numpy as np
import pandas as pd


def _SAFE_NAME(NAME):
    """Convert a name into a filesystem-safe name."""
    NAME = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(NAME))
    return NAME.strip("_").lower()


def _JSON_SERIALIZER(OBJECT):

    if isinstance(OBJECT, (np.integer,)):
        return int(OBJECT)

    if isinstance(OBJECT, (np.floating,)):
        return float(OBJECT)

    if isinstance(OBJECT, (np.bool_,)):
        return bool(OBJECT)

    if isinstance(OBJECT, (np.ndarray,)):
        return OBJECT.tolist()

    if isinstance(OBJECT, (pd.Timestamp,)):
        return OBJECT.isoformat()

    if isinstance(OBJECT, (Path,)):
        return str(OBJECT)

    if pd.isna(OBJECT):
        return None

    return str(OBJECT)

# =============================================================================
# STRATEGY OUTPUT DIRECTORY
# =============================================================================

def CREATE_STRATEGY_OUTPUT_DIR(STRATEGY_NAME):

    PROJECT_ROOT = Path(__file__).resolve().parents[2]

    OUTPUT_DIR = (
        PROJECT_ROOT
        / "data"
        / "strategy_outputs"
        / _SAFE_NAME(STRATEGY_NAME)
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    return OUTPUT_DIR

def _SAVE_RESULT_OBJECT(OBJECT, OUTPUT_DIR, NAME, SAVED_FILES):

    SAFE_NAME = _SAFE_NAME(NAME)

    # ---------------------------------------------------------
    # DataFrame
    # ---------------------------------------------------------

    if isinstance(OBJECT, pd.DataFrame):

        OUTPUT_FILE = OUTPUT_DIR / f"{SAFE_NAME}.parquet"

        OBJECT.to_parquet(
            OUTPUT_FILE,
            index=False,
        )

        SAVED_FILES.append({
            "Name": NAME,
            "Type": "DataFrame",
            "File": str(OUTPUT_FILE),
            "Rows": len(OBJECT),
            "Columns": len(OBJECT.columns),
        })

    # ---------------------------------------------------------
    # Series
    # ---------------------------------------------------------

    elif isinstance(OBJECT, pd.Series):

        OUTPUT_FILE = OUTPUT_DIR / f"{SAFE_NAME}.parquet"

        OBJECT.to_frame().to_parquet(
            OUTPUT_FILE,
            index=False,
        )

        SAVED_FILES.append({
            "Name": NAME,
            "Type": "Series",
            "File": str(OUTPUT_FILE),
            "Rows": len(OBJECT),
        })

    # ---------------------------------------------------------
    # Nested dictionary
    # ---------------------------------------------------------

    elif isinstance(OBJECT, dict):

        SUB_DIR = OUTPUT_DIR / SAFE_NAME
        SUB_DIR.mkdir(parents=True, exist_ok=True)

        for KEY, VALUE in OBJECT.items():

            _SAVE_RESULT_OBJECT(
                OBJECT=VALUE,
                OUTPUT_DIR=SUB_DIR,
                NAME=KEY,
                SAVED_FILES=SAVED_FILES,
            )

    # ---------------------------------------------------------
    # NumPy arrays
    # ---------------------------------------------------------

    elif isinstance(OBJECT, np.ndarray):

        OUTPUT_FILE = OUTPUT_DIR / f"{SAFE_NAME}.npy"

        np.save(OUTPUT_FILE, OBJECT)

        SAVED_FILES.append({
            "Name": NAME,
            "Type": "NumPy Array",
            "File": str(OUTPUT_FILE),
            "Shape": list(OBJECT.shape),
        })

    # ---------------------------------------------------------
    # Other serializable results
    # ---------------------------------------------------------

    else:

        OUTPUT_FILE = OUTPUT_DIR / f"{SAFE_NAME}.json"

        with open(OUTPUT_FILE, "w", encoding="utf-8") as FILE:

            json.dump(
                OBJECT,
                FILE,
                indent=4,
                ensure_ascii=False,
                default=_JSON_SERIALIZER,
            )

        SAVED_FILES.append({
            "Name": NAME,
            "Type": "JSON",
            "File": str(OUTPUT_FILE),
        })


# =============================================================================
# MAIN SAVE FUNCTION
# =============================================================================

def SAVE_STRATEGY_RESULTS(
    STRATEGY_NAME,
    RESULTS,
):

    STRATEGY_NAME = _SAFE_NAME(STRATEGY_NAME)

    OUTPUT_DIR = CREATE_STRATEGY_OUTPUT_DIR(
        STRATEGY_NAME
    )

    
    if not isinstance(RESULTS, dict):
        raise TypeError(
            "RESULTS must be a dictionary."
        )

    SAVED_FILES = []

    for NAME, VALUE in RESULTS.items():

        _SAVE_RESULT_OBJECT(
            OBJECT=VALUE,
            OUTPUT_DIR=OUTPUT_DIR,
            NAME=NAME,
            SAVED_FILES=SAVED_FILES,
        )

    # ---------------------------------------------------------
    # Save execution manifest
    # ---------------------------------------------------------

    MANIFEST = {
        "Strategy": STRATEGY_NAME,
        "Status": "SAVED",
        "Files_Count": len(SAVED_FILES),
        "Files": SAVED_FILES,
    }

    MANIFEST_FILE = OUTPUT_DIR / "manifest.json"

    with open(MANIFEST_FILE, "w", encoding="utf-8") as FILE:

        json.dump(
            MANIFEST,
            FILE,
            indent=4,
            ensure_ascii=False,
        )

    return MANIFEST


