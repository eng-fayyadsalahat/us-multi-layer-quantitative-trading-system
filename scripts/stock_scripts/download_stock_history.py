from __future__ import annotations

import json
import logging
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yfinance as yf


# =========================================================
# 1. PROJECT ROOT
# =========================================================

PROJECT_ROOT = Path.cwd().resolve()

while not (PROJECT_ROOT / "data").is_dir():
    if PROJECT_ROOT.parent == PROJECT_ROOT:
        raise FileNotFoundError(
            "Project root could not be identified."
        )

    PROJECT_ROOT = PROJECT_ROOT.parent


# =========================================================
# 2. CONFIGURATION
# =========================================================

INPUT_FILE = (
    PROJECT_ROOT
    / "data/processed/stocks/us_stock_universe_master.csv"
)

HISTORY_DIR = (
    PROJECT_ROOT
    / "data/raw/stocks/historical_v3"
)

BATCH_DIR = HISTORY_DIR / "batches"
FALLBACK_DIR = HISTORY_DIR / "fallback"
LOG_DIR = HISTORY_DIR / "logs"
AUDIT_DIR = HISTORY_DIR / "audits"

START_DATE = "2021-12-01"
END_DATE = "2026-12-01"

INTERVAL = "1d"

BATCH_SIZE = 75
MAX_RETRIES = 3
RETRY_DELAY = 3

PRICE_COLUMNS = [
    "Open",
    "High",
    "Low",
    "Close",
    "Adj Close",
    "Volume",
]

OUTPUT_COLUMNS = [
    "Date",
    *PRICE_COLUMNS,
    "Original_Symbol",
    "YFinance_Ticker",
]

for directory in [
    BATCH_DIR,
    FALLBACK_DIR,
    LOG_DIR,
    AUDIT_DIR,
]:
    directory.mkdir(parents=True, exist_ok=True)


# =========================================================
# 3. LOGGING
# =========================================================

LOG_FILE = LOG_DIR / "stock_download.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.FileHandler(
            LOG_FILE,
            encoding="utf-8",
        ),
        logging.StreamHandler(),
    ],
)

logger = logging.getLogger(__name__)


# =========================================================
# 4. GENERAL HELPERS
# =========================================================

def atomic_csv_save(
    dataframe: pd.DataFrame,
    output_file: Path,
    compression=None,
):
    """Save a CSV safely using a temporary file."""

    temp_file = output_file.with_name(
        output_file.name + ".tmp"
    )

    dataframe.to_csv(
        temp_file,
        index=False,
        compression=compression,
    )

    temp_file.replace(output_file)


def atomic_json_save(data: dict, output_file: Path):
    """Save JSON safely."""

    temp_file = output_file.with_name(
        output_file.name + ".tmp"
    )

    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            indent=4,
            ensure_ascii=False,
            allow_nan=False,
        )

    temp_file.replace(output_file)


def safe_filename(value: str) -> str:
    """Create a filesystem-safe filename."""

    return re.sub(
        r"[^A-Za-z0-9_.-]+",
        "_",
        str(value),
    )


def normalize_symbol(value) -> str | None:
    """Normalize stock symbols."""

    if pd.isna(value):
        return None

    value = str(value).strip()

    if not value:
        return None

    return value


def normalize_date_series(series):
    """Convert dates to timezone-naive normalized dates."""

    dates = pd.to_datetime(
        series,
        errors="coerce",
    )

    if dates.dt.tz is not None:
        dates = dates.dt.tz_localize(None)

    return dates.dt.normalize()


# =========================================================
# 5. UNIVERSE INPUT VALIDATION
# =========================================================

def load_stock_universe():
    """Load and validate the approved stock universe."""

    logger.info("Loading approved stock universe.")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Universe file not found: {INPUT_FILE}"
        )

    universe = pd.read_csv(
        INPUT_FILE,
        dtype=str,
    )

    required_columns = [
        "Original_Symbol",
    ]

    missing_columns = [
        col
        for col in required_columns
        if col not in universe.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    if "YFinance_Ticker" not in universe.columns:
        universe["YFinance_Ticker"] = (
            universe["Original_Symbol"]
        )

    universe["Original_Symbol"] = (
        universe["Original_Symbol"]
        .apply(normalize_symbol)
    )

    universe["YFinance_Ticker"] = (
        universe["YFinance_Ticker"]
        .apply(normalize_symbol)
    )

    universe = universe.dropna(
        subset=["Original_Symbol"]
    ).copy()

    universe["YFinance_Ticker"] = (
        universe["YFinance_Ticker"]
        .fillna(universe["Original_Symbol"])
    )

    if universe["Original_Symbol"].duplicated().any():

        duplicates = universe.loc[
            universe["Original_Symbol"].duplicated(
                keep=False
            ),
            "Original_Symbol",
        ].tolist()

        raise ValueError(
            f"Duplicate stock symbols found: {duplicates[:20]}"
        )

    if universe["YFinance_Ticker"].duplicated().any():

        duplicates = universe.loc[
            universe["YFinance_Ticker"].duplicated(
                keep=False
            ),
            "YFinance_Ticker",
        ].tolist()

        raise ValueError(
            f"Duplicate Yahoo tickers found: {duplicates[:20]}"
        )

    if len(universe) != 5445:
        logger.warning(
            "Expected 5,445 stocks, but found %s.",
            len(universe),
        )

    logger.info(
        "Universe loaded successfully: %s stocks.",
        len(universe),
    )

    return universe.reset_index(drop=True)


# =========================================================
# 6. YAHOO DATA EXTRACTION
# =========================================================

def extract_ticker_data(
    raw_data: pd.DataFrame,
    ticker: str,
) -> pd.DataFrame:
    """
    Extract one ticker from Yahoo Finance output.

    Supports:
        (Ticker, Price)
        (Price, Ticker)
        Flat single-ticker DataFrames.
    """

    if raw_data is None or raw_data.empty:
        return pd.DataFrame(columns=OUTPUT_COLUMNS)

    data = raw_data.copy()

    if isinstance(data.columns, pd.MultiIndex):

        extracted = None

        for level in range(data.columns.nlevels):

            values = (
                data.columns
                .get_level_values(level)
                .astype(str)
            )

            matching = [
                value
                for value in values.unique()
                if value.upper() == ticker.upper()
            ]

            if matching:

                extracted = data.xs(
                    matching[0],
                    axis=1,
                    level=level,
                )

                break

        if extracted is None:
            return pd.DataFrame(columns=OUTPUT_COLUMNS)

        data = extracted

    data.columns = [
        str(column).strip()
        for column in data.columns
    ]

    data = data.reset_index()

    if "Date" not in data.columns:

        date_candidates = [
            column
            for column in data.columns
            if str(column).lower() in [
                "datetime",
                "index",
            ]
        ]

        if date_candidates:

            data = data.rename(
                columns={
                    date_candidates[0]: "Date"
                }
            )

        else:

            data = data.rename(
                columns={
                    data.columns[0]: "Date"
                }
            )

    data["Date"] = normalize_date_series(
        data["Date"]
    )

    data = data.dropna(
        subset=["Date"]
    )

    for column in PRICE_COLUMNS:

        if column not in data.columns:
            data[column] = pd.NA

        data[column] = pd.to_numeric(
            data[column],
            errors="coerce",
        )

    data = data[
        ["Date"] + PRICE_COLUMNS
    ].copy()

    # Remove rows containing no price or volume information.
    # These are not useful historical observations.
    data = data.dropna(
        subset=PRICE_COLUMNS,
        how="all",
    )

    data = data.sort_values("Date")

    data = data.drop_duplicates(
        subset=["Date"],
        keep="last",
    )

    return data.reset_index(drop=True)


# =========================================================
# 7. DOWNLOAD HELPERS
# =========================================================

def download_yahoo_ticker(
    ticker: str,
) -> pd.DataFrame:
    """Download one ticker with retries."""

    for attempt in range(1, MAX_RETRIES + 1):

        try:

            logger.info(
                "Downloading %s | Attempt %s/%s",
                ticker,
                attempt,
                MAX_RETRIES,
            )

            raw_data = yf.download(
                tickers=ticker,
                start=START_DATE,
                end=END_DATE,
                interval=INTERVAL,
                auto_adjust=False,
                actions=False,
                progress=False,
                threads=False,
            )

            if raw_data is not None and not raw_data.empty:

                return extract_ticker_data(
                    raw_data,
                    ticker,
                )

            logger.warning(
                "Empty response for %s.",
                ticker,
            )

        except Exception as exc:

            logger.warning(
                "Download error for %s: %s",
                ticker,
                exc,
            )

        if attempt < MAX_RETRIES:
            time.sleep(RETRY_DELAY)

    return pd.DataFrame(columns=OUTPUT_COLUMNS)


def has_valid_close(data: pd.DataFrame) -> bool:
    """Check whether a ticker has at least one valid Close."""

    if data.empty or "Close" not in data.columns:
        return False

    close = pd.to_numeric(
        data["Close"],
        errors="coerce",
    )

    return bool(
        (
            close.notna() &
            (close > 0)
        ).any()
    )


def prepare_stock_output(
    data: pd.DataFrame,
    original_symbol: str,
    yahoo_ticker: str,
) -> pd.DataFrame:
    """Attach original and successful Yahoo ticker identifiers."""

    if data.empty:
        return pd.DataFrame(columns=OUTPUT_COLUMNS)

    result = data.copy()

    result["Original_Symbol"] = original_symbol
    result["YFinance_Ticker"] = yahoo_ticker

    return result[OUTPUT_COLUMNS].copy()


# =========================================================
# 8. BATCH DOWNLOAD
# =========================================================

def download_batch(
    batch_pairs: list[dict],
    batch_number: int,
):
    """
    Download primary tickers in a batch.

    Tickers without a valid Close are tested individually
    using the dot-to-hyphen alternative.
    """

    batch_name = f"batch_{batch_number:04d}"

    batch_file = BATCH_DIR / f"{batch_name}.csv.gz"

    fallback_status_file = (
        LOG_DIR / f"{batch_name}_fallback.csv"
    )

    status_file = (
        LOG_DIR / f"{batch_name}_status.csv"
    )

    logger.info(
        "=" * 65
    )

    logger.info(
        "Processing %s | %s tickers",
        batch_name,
        len(batch_pairs),
    )

    # -----------------------------------------------------
    # Primary batch download
    # -----------------------------------------------------

    primary_tickers = [
        item["YFinance_Ticker"]
        for item in batch_pairs
    ]

    raw_data = None

    for attempt in range(1, MAX_RETRIES + 1):

        try:

            raw_data = yf.download(
                tickers=primary_tickers,
                start=START_DATE,
                end=END_DATE,
                interval=INTERVAL,
                auto_adjust=False,
                actions=False,
                group_by="ticker",
                threads=False,
                progress=False,
            )

            if raw_data is not None and not raw_data.empty:
                break

            logger.warning(
                "%s returned an empty batch.",
                batch_name,
            )

        except Exception as exc:

            logger.warning(
                "%s download failed: %s",
                batch_name,
                exc,
            )

        if attempt < MAX_RETRIES:
            time.sleep(RETRY_DELAY)

    # -----------------------------------------------------
    # Individual ticker processing
    # -----------------------------------------------------

    primary_frames = []
    fallback_frames = []

    status_records = []
    fallback_records = []

    for item in batch_pairs:

        original = item["Original_Symbol"]
        primary_ticker = item["YFinance_Ticker"]

        ticker_data = extract_ticker_data(
            raw_data,
            primary_ticker,
        )

        primary_valid = has_valid_close(
            ticker_data
        )

        successful_ticker = None
        fallback_used = False
        final_data = pd.DataFrame()

        # -------------------------------------------------
        # Primary ticker succeeded
        # -------------------------------------------------

        if primary_valid:

            successful_ticker = primary_ticker

            final_data = prepare_stock_output(
                ticker_data,
                original,
                primary_ticker,
            )

            primary_frames.append(final_data)

            download_status = "SUCCESS_PRIMARY"

            failure_reason = None

        # -------------------------------------------------
        # Primary ticker did not return valid Close
        # -------------------------------------------------

        else:

            alternative = primary_ticker.replace(
                ".",
                "-",
            )

            if alternative != primary_ticker:

                logger.info(
                    "Testing fallback: %s -> %s",
                    primary_ticker,
                    alternative,
                )

                alternative_data = download_yahoo_ticker(
                    alternative
                )

                if has_valid_close(alternative_data):

                    successful_ticker = alternative

                    fallback_used = True

                    final_data = prepare_stock_output(
                        alternative_data,
                        original,
                        alternative,
                    )

                    fallback_frames.append(final_data)

                    download_status = "SUCCESS_FALLBACK"

                    failure_reason = None

                    fallback_records.append({
                        "Original_Symbol": original,
                        "Primary_Ticker": primary_ticker,
                        "Fallback_Ticker": alternative,
                        "Fallback_Status": "SUCCESS",
                        "Valid_Close_Count": int(
                            (
                                alternative_data["Close"].notna() &
                                (alternative_data["Close"] > 0)
                            ).sum()
                        ),
                    })

                else:

                    download_status = "NO_USABLE_DATA"

                    failure_reason = (
                        "Primary and fallback returned "
                        "no valid positive Close."
                    )

                    fallback_records.append({
                        "Original_Symbol": original,
                        "Primary_Ticker": primary_ticker,
                        "Fallback_Ticker": alternative,
                        "Fallback_Status": "FAILED",
                        "Valid_Close_Count": 0,
                    })

            else:

                download_status = "NO_USABLE_DATA"

                failure_reason = (
                    "Primary ticker returned no valid "
                    "positive Close and no alternative "
                    "dot-to-hyphen format exists."
                )

        # -------------------------------------------------
        # Record ticker result
        # -------------------------------------------------

        if not final_data.empty:

            valid_close = (
                final_data["Close"].notna() &
                (final_data["Close"] > 0)
            )

            valid_dates = final_data.loc[
                valid_close,
                "Date",
            ]

            valid_close_count = int(
                valid_close.sum()
            )

            first_valid_date = (
                valid_dates.min().strftime("%Y-%m-%d")
            )

            last_valid_date = (
                valid_dates.max().strftime("%Y-%m-%d")
            )

        else:

            valid_close_count = 0
            first_valid_date = None
            last_valid_date = None

        status_records.append({

            "Original_Symbol": original,

            "Primary_Ticker": primary_ticker,

            "Successful_Ticker": successful_ticker,

            "Download_Status": download_status,

            "Fallback_Used": fallback_used,

            "Returned_Rows": len(final_data),

            "Valid_Close_Count": valid_close_count,

            "First_Valid_Date": first_valid_date,

            "Last_Valid_Date": last_valid_date,

            "Failure_Reason": failure_reason,

        })

    # -----------------------------------------------------
    # Save primary batch
    # -----------------------------------------------------

    if primary_frames:

        primary_data = pd.concat(
            primary_frames,
            ignore_index=True,
        )

    else:

        primary_data = pd.DataFrame(
            columns=OUTPUT_COLUMNS
        )

    atomic_csv_save(
        primary_data,
        batch_file,
        compression="gzip",
    )

    # -----------------------------------------------------
    # Save fallback data separately
    # -----------------------------------------------------

    for fallback_data in fallback_frames:

        original = fallback_data[
            "Original_Symbol"
        ].iloc[0]

        fallback_file = (
            FALLBACK_DIR
            / f"{safe_filename(original)}.csv.gz"
        )

        atomic_csv_save(
            fallback_data,
            fallback_file,
            compression="gzip",
        )

    # -----------------------------------------------------
    # Save batch logs
    # -----------------------------------------------------

    status_df = pd.DataFrame(status_records)

    fallback_df = pd.DataFrame(
        fallback_records,
        columns=[
            "Original_Symbol",
            "Primary_Ticker",
            "Fallback_Ticker",
            "Fallback_Status",
            "Valid_Close_Count",
        ],
    )

    atomic_csv_save(
        status_df,
        status_file,
    )

    atomic_csv_save(
        fallback_df,
        fallback_status_file,
    )

    logger.info(
        "%s completed | Primary: %s | Fallback: %s | No data: %s",
        batch_name,
        (status_df["Download_Status"] == "SUCCESS_PRIMARY").sum(),
        (status_df["Download_Status"] == "SUCCESS_FALLBACK").sum(),
        (status_df["Download_Status"] == "NO_USABLE_DATA").sum(),
    )

    return status_df


# =========================================================
# 9. MAIN PIPELINE
# =========================================================

def main():

    start_time = time.time()

    execution_time = datetime.now(
        timezone.utc
    ).isoformat()

    logger.info("=" * 70)
    logger.info("US STOCK HISTORICAL DATA DOWNLOAD V3")
    logger.info("=" * 70)

    # -----------------------------------------------------
    # Load universe
    # -----------------------------------------------------

    universe = load_stock_universe()

    pairs = universe[
        [
            "Original_Symbol",
            "YFinance_Ticker",
        ]
    ].to_dict("records")

    total_batches = (
        len(pairs) + BATCH_SIZE - 1
    ) // BATCH_SIZE

    logger.info(
        "Total stocks: %s",
        len(pairs),
    )

    logger.info(
        "Total batches: %s",
        total_batches,
    )

    logger.info(
        "Period: %s to %s (exclusive)",
        START_DATE,
        END_DATE,
    )

    # -----------------------------------------------------
    # Process batches
    # -----------------------------------------------------

    all_status = []

    for batch_index, start in enumerate(
        range(0, len(pairs), BATCH_SIZE),
        start=1,
    ):

        batch_pairs = pairs[
            start:start + BATCH_SIZE
        ]

        batch_name = f"batch_{batch_index:04d}"

        batch_file = (
            BATCH_DIR / f"{batch_name}.csv.gz"
        )

        status_file = (
            LOG_DIR / f"{batch_name}_status.csv"
        )

        fallback_status_file = (
            LOG_DIR / f"{batch_name}_fallback.csv"
        )

        # -------------------------------------------------
        # Resume completed batch
        # -------------------------------------------------

        if (
            batch_file.exists()
            and status_file.exists()
            and fallback_status_file.exists()
        ):

            logger.info(
                "Loading completed batch %s/%s",
                batch_index,
                total_batches,
            )

            status_df = pd.read_csv(
                status_file,
                dtype=str,
            )

            all_status.append(status_df)

            continue

        logger.info(
            "Starting batch %s/%s",
            batch_index,
            total_batches,
        )

        status_df = download_batch(
            batch_pairs,
            batch_index,
        )

        all_status.append(status_df)

    # -----------------------------------------------------
    # Combine download logs
    # -----------------------------------------------------

    if all_status:

        final_status = pd.concat(
            all_status,
            ignore_index=True,
        )

    else:

        final_status = pd.DataFrame()

    status_output = (
        LOG_DIR / "stock_download_results.csv"
    )

    atomic_csv_save(
        final_status,
        status_output,
    )

    # -----------------------------------------------------
    # Final consistency checks
    # -----------------------------------------------------

    if len(final_status) != len(universe):

        raise RuntimeError(
            "Download status count does not match "
            "the stock universe."
        )

    if final_status["Original_Symbol"].duplicated().any():

        raise RuntimeError(
            "Duplicate Original_Symbol found "
            "in final download results."
        )

    expected_symbols = set(
        universe["Original_Symbol"]
    )

    actual_symbols = set(
        final_status["Original_Symbol"]
    )

    missing_symbols = (
        expected_symbols - actual_symbols
    )

    unexpected_symbols = (
        actual_symbols - expected_symbols
    )

    if missing_symbols or unexpected_symbols:

        raise RuntimeError(
            "Final symbol coverage mismatch."
        )

    # -----------------------------------------------------
    # Summary
    # -----------------------------------------------------

    status_counts = (
        final_status["Download_Status"]
        .value_counts()
        .to_dict()
    )

    total_valid_close = int(
        pd.to_numeric(
            final_status["Valid_Close_Count"],
            errors="coerce",
        ).fillna(0).sum()
    )

    successful_primary = int(
        (
            final_status["Download_Status"]
            == "SUCCESS_PRIMARY"
        ).sum()
    )

    successful_fallback = int(
        (
            final_status["Download_Status"]
            == "SUCCESS_FALLBACK"
        ).sum()
    )

    no_data = int(
        (
            final_status["Download_Status"]
            == "NO_USABLE_DATA"
        ).sum()
    )

    elapsed = time.time() - start_time

    summary = {

        "project": "US Stock Historical Data Download",

        "stage": "Historical Data Download V3",

        "generated_at_utc": execution_time,

        "input": {
            "file": str(INPUT_FILE),
            "total_stocks": len(universe),
        },

        "download_configuration": {
            "source": "Yahoo Finance",
            "start_date": START_DATE,
            "end_date_exclusive": END_DATE,
            "interval": INTERVAL,
            "batch_size": BATCH_SIZE,
            "max_retries": MAX_RETRIES,
            "auto_adjust": False,
            "actions": False,
        },

        "results": {
            "total_stocks": len(final_status),
            "successful_primary": successful_primary,
            "successful_fallback": successful_fallback,
            "no_usable_data": no_data,
            "total_valid_close_observations": total_valid_close,
            "status_distribution": {
                str(key): int(value)
                for key, value in status_counts.items()
            },
        },

        "integrity": {
            "duplicate_symbols": int(
                final_status["Original_Symbol"]
                .duplicated()
                .sum()
            ),
            "missing_symbols": len(missing_symbols),
            "unexpected_symbols": len(unexpected_symbols),
            "all_universe_symbols_accounted_for": (
                len(final_status) == len(universe)
                and not missing_symbols
                and not unexpected_symbols
            ),
        },

        "output": {
            "history_directory": str(HISTORY_DIR),
            "batch_directory": str(BATCH_DIR),
            "fallback_directory": str(FALLBACK_DIR),
            "download_log": str(status_output),
        },

        "execution": {
            "elapsed_seconds": round(elapsed, 2),
            "elapsed_minutes": round(elapsed / 60, 2),
        },

        "independent_review_required": True,

    }

    summary_file = (
        AUDIT_DIR / "stock_download_summary.json"
    )

    atomic_json_save(
        summary,
        summary_file,
    )

    # -----------------------------------------------------
    # Final report
    # -----------------------------------------------------

    logger.info("=" * 70)
    logger.info("DOWNLOAD PIPELINE COMPLETED")
    logger.info("=" * 70)

    logger.info(
        "Total stocks: %s",
        len(final_status),
    )

    logger.info(
        "Successful primary: %s",
        successful_primary,
    )

    logger.info(
        "Successful fallback: %s",
        successful_fallback,
    )

    logger.info(
        "No usable data: %s",
        no_data,
    )

    logger.info(
        "Valid Close observations: %s",
        total_valid_close,
    )

    logger.info(
        "Execution time: %.2f minutes",
        elapsed / 60,
    )

    logger.info(
        "Download results: %s",
        status_output,
    )

    logger.info(
        "Audit summary: %s",
        summary_file,
    )

    logger.info("=" * 70)


# =========================================================
# 10. ENTRY POINT
# =========================================================

if __name__ == "__main__":
    main()