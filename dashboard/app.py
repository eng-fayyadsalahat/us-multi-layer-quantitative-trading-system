# =============================================================================
# QUANTITATIVE TRADING SYSTEM — RESULTS DASHBOARD
# =============================================================================

from pathlib import Path
import json

import numpy as np
import pandas as pd

from flask import Flask, render_template, abort


# =============================================================================
# CONFIGURATION
# =============================================================================

app = Flask(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[1]

OUTPUT_ROOT = (
    PROJECT_ROOT
    / "data"
    / "strategy_outputs"
)

SUPPORTED_EXTENSIONS = {
    ".parquet",
    ".json",
    ".csv",
    ".npy",
}

MAX_PREVIEW_ROWS = 100


# =============================================================================
# HELPERS
# =============================================================================

def GET_STRATEGIES():

    if not OUTPUT_ROOT.is_dir():
        return []

    return sorted(
        [
            folder.name
            for folder in OUTPUT_ROOT.iterdir()
            if folder.is_dir()
        ]
    )


def GET_STRATEGY_FILES(STRATEGY_NAME):

    STRATEGY_DIR = OUTPUT_ROOT / STRATEGY_NAME

    if not STRATEGY_DIR.is_dir():
        abort(404)

    FILES = []

    for FILE in STRATEGY_DIR.rglob("*"):

        if not FILE.is_file():
            continue

        if FILE.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue

        FILES.append({
            "name": FILE.relative_to(STRATEGY_DIR).as_posix(),
            "size": round(FILE.stat().st_size / (1024 ** 2), 3),
            "type": FILE.suffix.lower(),
        })

    return sorted(FILES, key=lambda ITEM: ITEM["name"])


def RESOLVE_RESULT_FILE(STRATEGY_NAME, FILE_NAME):

    STRATEGY_DIR = (OUTPUT_ROOT / STRATEGY_NAME).resolve()
    FILE_PATH = (STRATEGY_DIR / FILE_NAME).resolve()

    if not FILE_PATH.is_relative_to(STRATEGY_DIR):
        abort(403)

    if not FILE_PATH.is_file():
        abort(404)

    if FILE_PATH.suffix.lower() not in SUPPORTED_EXTENSIONS:
        abort(403)

    return FILE_PATH


def LOAD_RESULT_FILE(FILE_PATH):

    EXTENSION = FILE_PATH.suffix.lower()

    if EXTENSION == ".parquet":

        DF = pd.read_parquet(FILE_PATH)

        return {
            "type": "table",
            "columns": DF.columns.tolist(),
            "rows": DF.head(MAX_PREVIEW_ROWS).replace(
                {np.nan: None}
            ).values.tolist(),
            "total_rows": len(DF),
            "total_columns": len(DF.columns),
        }

    if EXTENSION == ".csv":

        DF = pd.read_csv(FILE_PATH)

        return {
            "type": "table",
            "columns": DF.columns.tolist(),
            "rows": DF.head(MAX_PREVIEW_ROWS).replace(
                {np.nan: None}
            ).values.tolist(),
            "total_rows": len(DF),
            "total_columns": len(DF.columns),
        }

    if EXTENSION == ".json":

        with open(FILE_PATH, "r", encoding="utf-8") as FILE:
            DATA = json.load(FILE)

        return {
            "type": "json",
            "data": DATA,
        }

    if EXTENSION == ".npy":

        ARRAY = np.load(
            FILE_PATH,
            mmap_mode="r",
            allow_pickle=False,
        )

        return {
            "type": "array",
            "shape": list(ARRAY.shape),
            "dtype": str(ARRAY.dtype),
            "preview": ARRAY.reshape(-1)[:100].tolist(),
        }

    abort(403)


# =============================================================================
# ROUTES
# =============================================================================

@app.route("/")
def INDEX():

    STRATEGIES = GET_STRATEGIES()

    return render_template(
        "index.html",
        strategies=STRATEGIES,
    )


@app.route("/strategy/<strategy_name>")
def STRATEGY(strategy_name):

    if strategy_name not in GET_STRATEGIES():
        abort(404)

    FILES = GET_STRATEGY_FILES(strategy_name)

    return render_template(
        "index.html",
        strategies=GET_STRATEGIES(),
        selected_strategy=strategy_name,
        files=FILES,
    )


@app.route("/view/<strategy_name>/<path:file_name>")
def VIEW_FILE(strategy_name, file_name):

    if strategy_name not in GET_STRATEGIES():
        abort(404)

    FILE_PATH = RESOLVE_RESULT_FILE(
        strategy_name,
        file_name,
    )

    RESULT = LOAD_RESULT_FILE(FILE_PATH)

    return render_template(
        "viewer.html",
        strategy=strategy_name,
        file_name=file_name,
        result=RESULT,
    )


# =============================================================================
# ERROR HANDLING
# =============================================================================

@app.errorhandler(404)
def NOT_FOUND(ERROR):

    return "Requested result was not found.", 404


@app.errorhandler(403)
def FORBIDDEN(ERROR):

    return "Access to this file is not allowed.", 403


# =============================================================================
# APPLICATION ENTRY POINT
# =============================================================================

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False,
    )