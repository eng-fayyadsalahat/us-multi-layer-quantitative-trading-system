from __future__ import annotations

import json
import hashlib
import warnings
from pathlib import Path
from datetime import datetime, timezone

import numpy as np
import pandas as pd


# ============================================================
# 01. PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path.cwd().resolve()

while not (PROJECT_ROOT / "data").is_dir():
    if PROJECT_ROOT.parent == PROJECT_ROOT:
        raise FileNotFoundError("Project root could not be identified.")

    PROJECT_ROOT = PROJECT_ROOT.parent


RAW_ROOT = PROJECT_ROOT / "data/raw/stocks/historical_v3"
BATCH_DIR = RAW_ROOT / "batches"
FALLBACK_DIR = RAW_ROOT / "fallback"

UNIVERSE_PATH = (
    PROJECT_ROOT
    / "data/processed/stocks/us_stock_universe_master.csv"
)

CALENDAR_PATH = (
    PROJECT_ROOT
    / "data/processed/market/trading_calendar.csv"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "data/processed/stocks/stock_data_v3/price_quality"
)

AUDIT_DIR = OUTPUT_DIR / "audits"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
AUDIT_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# 02. VALIDATION CONFIGURATION
# ============================================================

PRICE_COLUMNS = [
    "Open",
    "High",
    "Low",
    "Close",
    "Adj Close",
]

NUMERIC_COLUMNS = PRICE_COLUMNS + ["Volume"]

EXPECTED_COLUMNS = [
    "Date",
    "Open",
    "High",
    "Low",
    "Close",
    "Adj Close",
    "Volume",
    "Original_Symbol",
    "YFinance_Ticker",
]

START_DATE = pd.Timestamp("2021-12-01")
END_DATE = pd.Timestamp("2026-12-01")

ROLLING_WINDOW = 60
MIN_HISTORY = 30
ROBUST_Z_THRESHOLD = 6.0

# The threshold is applied to robust z-scores calculated
# from historical observations only.


# ============================================================
# 03. OUTPUT FILES
# ============================================================

OUTPUT_FILES = {
    "summary": "stock_price_quality_summary.csv",
    "invalid": "stock_invalid_price_records.csv",
    "ohlc": "stock_ohlc_violations.csv",
    "adjusted": "stock_adjusted_price_anomalies.csv",
    "returns": "stock_return_anomalies.csv",
    "volume": "stock_volume_anomalies.csv",
    "consistency": "stock_symbol_consistency_issues.csv",
}


# ============================================================
# 04. HELPER FUNCTIONS
# ============================================================

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def robust_z_score(
    current_value: float,
    historical_values: np.ndarray,
) -> float | None:

    values = historical_values[
        np.isfinite(historical_values)
    ]

    if len(values) < MIN_HISTORY:
        return None

    median = np.median(values)
    mad = np.median(np.abs(values - median))

    if mad == 0 or not np.isfinite(mad):
        return None

    return float(
        0.6745 * (current_value - median) / mad
    )


def add_issue(
    collection: list,
    symbol: str,
    date,
    issue_type: str,
    column: str,
    value,
    description: str,
    source_file: str = "",
):
    collection.append({
        "Original_Symbol": symbol,
        "Date": date,
        "Issue_Type": issue_type,
        "Column": column,
        "Value": value,
        "Description": description,
        "Source_File": source_file,
    })


def save_dataframe(data: pd.DataFrame, filename: str):
    path = OUTPUT_DIR / filename

    if data.empty:
        data = pd.DataFrame()

    data.to_csv(path, index=False)

    return path


# ============================================================
# 05. LOAD REFERENCE DATA
# ============================================================

print("=" * 75)
print("STOCK PRICE QUALITY VALIDATION")
print("=" * 75)

print("\nLoading reference datasets...")

universe = pd.read_csv(UNIVERSE_PATH)

if "Original_Symbol" not in universe.columns:
    raise ValueError(
        "Original_Symbol column is missing from stock universe."
    )

universe_symbols = set(
    universe["Original_Symbol"]
    .dropna()
    .astype(str)
    .str.strip()
)

calendar = pd.read_csv(CALENDAR_PATH)

if "Date" not in calendar.columns:
    raise ValueError(
        "Date column is missing from trading calendar."
    )

calendar["Date"] = pd.to_datetime(
    calendar["Date"],
    errors="coerce",
)

calendar = (
    calendar["Date"]
    .dropna()
    .drop_duplicates()
    .sort_values()
    .reset_index(drop=True)
)

calendar = calendar[
    (calendar >= START_DATE)
    & (calendar < END_DATE)
].reset_index(drop=True)

calendar_positions = {
    date: position
    for position, date in enumerate(calendar)
}

calendar_set = set(calendar)

print(f"Universe symbols: {len(universe_symbols):,}")
print(f"Trading sessions: {len(calendar):,}")
print(f"Calendar range: {calendar.min().date()} to {calendar.max().date()}")


# ============================================================
# 06. DISCOVER RAW FILES
# ============================================================

batch_files = sorted(BATCH_DIR.glob("*.csv.gz"))
fallback_files = sorted(FALLBACK_DIR.glob("*.csv.gz"))

source_files = (
    [(path, "BATCH") for path in batch_files]
    + [(path, "FALLBACK") for path in fallback_files]
)

if not source_files:
    raise FileNotFoundError(
        "No historical V3 CSV.GZ files were found."
    )

print("\nRaw files:")
print(f"Batch files: {len(batch_files)}")
print(f"Fallback files: {len(fallback_files)}")
print(f"Total files: {len(source_files)}")


# ============================================================
# 07. READ RAW DATA BY SYMBOL
# ============================================================

print("\nReading raw stock history...")

symbol_frames: dict[str, list[pd.DataFrame]] = {}

file_metadata = []
schema_errors = []

total_source_rows = 0

for file_index, (file_path, source_type) in enumerate(
    source_files,
    start=1,
):

    try:
        frame = pd.read_csv(
            file_path,
            compression="gzip",
            low_memory=False,
        )

    except Exception as exc:
        schema_errors.append({
            "Source_File": file_path.name,
            "Error": str(exc),
        })
        continue

    missing_columns = [
        column
        for column in EXPECTED_COLUMNS
        if column not in frame.columns
    ]

    if missing_columns:
        schema_errors.append({
            "Source_File": file_path.name,
            "Error": f"Missing columns: {missing_columns}",
        })
        continue

    total_source_rows += len(frame)

    frame = frame[EXPECTED_COLUMNS].copy()

    frame["Source_File"] = file_path.name
    frame["Source_Type"] = source_type

    frame["Original_Symbol"] = (
        frame["Original_Symbol"]
        .astype("string")
        .str.strip()
    )

    frame["YFinance_Ticker"] = (
        frame["YFinance_Ticker"]
        .astype("string")
        .str.strip()
    )

    frame["Date"] = pd.to_datetime(
        frame["Date"],
        errors="coerce",
    )

    for column in NUMERIC_COLUMNS:
        frame[column] = pd.to_numeric(
            frame[column],
            errors="coerce",
        )

    frame = frame.dropna(subset=["Original_Symbol"])

    for symbol, group in frame.groupby(
        "Original_Symbol",
        sort=False,
    ):

        symbol_frames.setdefault(symbol, []).append(
            group.copy()
        )

    file_metadata.append({
        "Source_File": file_path.name,
        "Source_Type": source_type,
        "Rows": len(frame),
        "Symbols": frame["Original_Symbol"].nunique(),
    })

    if file_index % 10 == 0 or file_index == len(source_files):
        print(
            f"Processed files: {file_index}/{len(source_files)}"
        )


if schema_errors:
    raise RuntimeError(
        f"{len(schema_errors)} raw files have schema/read errors. "
        "Validation stopped to avoid incomplete results."
    )


print(f"\nTotal source rows: {total_source_rows:,}")
print(f"Symbols found in raw files: {len(symbol_frames):,}")


# ============================================================
# 08. VALIDATION RESULT COLLECTIONS
# ============================================================

invalid_records = []
ohlc_violations = []
adjusted_anomalies = []
return_anomalies = []
volume_anomalies = []
consistency_issues = []

summary_records = []

total_duplicate_rows = 0
total_out_of_calendar_rows = 0
total_out_of_range_rows = 0
total_invalid_dates = 0


# ============================================================
# 09. PROCESS EACH SYMBOL
# ============================================================

print("\nStarting symbol-level quality validation...")

for symbol_index, (symbol, frames) in enumerate(
    symbol_frames.items(),
    start=1,
):

    stock = pd.concat(
        frames,
        ignore_index=True,
    )

    stock = stock.sort_values(
        "Date",
        kind="stable",
    ).reset_index(drop=True)

    symbol_sources = sorted(
        stock["Source_Type"].dropna().unique().tolist()
    )

    source_files_for_symbol = sorted(
        stock["Source_File"].dropna().unique().tolist()
    )

    ticker_values = sorted(
        stock["YFinance_Ticker"]
        .dropna()
        .unique()
        .tolist()
    )

    invalid_count = 0
    warning_count = 0
    anomaly_count = 0

    # --------------------------------------------------------
    # 09.1 Symbol consistency
    # --------------------------------------------------------

    if symbol not in universe_symbols:

        add_issue(
            consistency_issues,
            symbol,
            None,
            "UNEXPECTED_SYMBOL",
            "Original_Symbol",
            symbol,
            "Symbol is not present in the approved stock universe.",
        )

        invalid_count += 1

    if len(ticker_values) > 1:

        add_issue(
            consistency_issues,
            symbol,
            None,
            "MULTIPLE_YFINANCE_TICKERS",
            "YFinance_Ticker",
            str(ticker_values),
            "More than one YFinance ticker is associated with this symbol.",
        )

        warning_count += 1

    if len(symbol_sources) > 1:

        add_issue(
            consistency_issues,
            symbol,
            None,
            "PRIMARY_FALLBACK_OVERLAP",
            "Source_Type",
            str(symbol_sources),
            "Symbol appears in both primary batch and fallback sources.",
        )

        warning_count += 1

    if len(source_files_for_symbol) > 1:

        add_issue(
            consistency_issues,
            symbol,
            None,
            "MULTIPLE_SOURCE_FILES",
            "Source_File",
            str(source_files_for_symbol),
            "Symbol appears in more than one raw source file.",
        )

        warning_count += 1

    # --------------------------------------------------------
    # 09.2 Date validation
    # --------------------------------------------------------

    invalid_date_mask = stock["Date"].isna()

    invalid_date_count = int(invalid_date_mask.sum())

    total_invalid_dates += invalid_date_count

    if invalid_date_count:

        for _, row in stock.loc[invalid_date_mask].iterrows():

            add_issue(
                invalid_records,
                symbol,
                None,
                "INVALID_DATE",
                "Date",
                None,
                "Date could not be parsed.",
                row["Source_File"],
            )

            invalid_count += 1

    valid_date_stock = stock.loc[
        ~invalid_date_mask
    ].copy()

    out_of_range_mask = (
        (valid_date_stock["Date"] < START_DATE)
        | (valid_date_stock["Date"] >= END_DATE)
    )

    out_of_range_count = int(out_of_range_mask.sum())

    total_out_of_range_rows += out_of_range_count

    if out_of_range_count:

        for _, row in valid_date_stock.loc[
            out_of_range_mask
        ].iterrows():

            add_issue(
                invalid_records,
                symbol,
                row["Date"],
                "OUT_OF_RANGE_DATE",
                "Date",
                row["Date"],
                "Date is outside the configured historical period.",
                row["Source_File"],
            )

            invalid_count += 1

    out_of_calendar_mask = (
        ~valid_date_stock["Date"].isin(calendar_set)
        & ~out_of_range_mask
    )

    out_of_calendar_count = int(out_of_calendar_mask.sum())

    total_out_of_calendar_rows += out_of_calendar_count

    if out_of_calendar_count:

        for _, row in valid_date_stock.loc[
            out_of_calendar_mask
        ].iterrows():

            add_issue(
                invalid_records,
                symbol,
                row["Date"],
                "OUT_OF_CALENDAR_DATE",
                "Date",
                row["Date"],
                "Date is not present in the approved SPY trading calendar.",
                row["Source_File"],
            )

            invalid_count += 1

    # --------------------------------------------------------
    # 09.3 Duplicate symbol-date records
    # --------------------------------------------------------

    duplicate_mask = valid_date_stock.duplicated(
        subset=["Original_Symbol", "Date"],
        keep=False,
    )

    duplicate_count = int(duplicate_mask.sum())

    total_duplicate_rows += duplicate_count

    if duplicate_count:

        for _, row in valid_date_stock.loc[
            duplicate_mask
        ].iterrows():

            add_issue(
                consistency_issues,
                symbol,
                row["Date"],
                "DUPLICATE_SYMBOL_DATE",
                "Date",
                row["Date"],
                "Duplicate Original_Symbol and Date combination.",
                row["Source_File"],
            )

            invalid_count += 1

    # Do not use duplicate dates in time-series diagnostics.
    # Ambiguous observations are excluded from calculations,
    # but remain preserved in the raw source and issue outputs.

    analysis_stock = valid_date_stock.loc[
        ~duplicate_mask
        & ~out_of_range_mask
        & ~out_of_calendar_mask
    ].copy()

    analysis_stock = analysis_stock.sort_values(
        "Date"
    ).reset_index(drop=True)

    # --------------------------------------------------------
    # 09.4 Numeric values and price validation
    # --------------------------------------------------------

    numeric_valid = {}

    for column in NUMERIC_COLUMNS:

        raw_values = analysis_stock[column]

        numeric_valid[column] = (
            raw_values.notna()
            & np.isfinite(raw_values)
        )

        # Missing OHLC values are invalid.
        if column in ["Open", "High", "Low", "Close"]:

            missing_mask = raw_values.isna()

            for _, row in analysis_stock.loc[
                missing_mask
            ].iterrows():

                add_issue(
                    invalid_records,
                    symbol,
                    row["Date"],
                    "MISSING_REQUIRED_PRICE",
                    column,
                    None,
                    f"{column} is missing.",
                    row["Source_File"],
                )

                invalid_count += 1

        # Missing Adj Close is a warning.
        elif column == "Adj Close":

            missing_mask = raw_values.isna()

            for _, row in analysis_stock.loc[
                missing_mask
            ].iterrows():

                add_issue(
                    invalid_records,
                    symbol,
                    row["Date"],
                    "MISSING_ADJUSTED_CLOSE",
                    column,
                    None,
                    "Adjusted Close is missing; adjusted-return analysis is unavailable.",
                    row["Source_File"],
                )

                warning_count += 1

        # Missing Volume is a warning.
        elif column == "Volume":

            missing_mask = raw_values.isna()

            for _, row in analysis_stock.loc[
                missing_mask
            ].iterrows():

                add_issue(
                    invalid_records,
                    symbol,
                    row["Date"],
                    "MISSING_VOLUME",
                    column,
                    None,
                    "Volume is missing.",
                    row["Source_File"],
                )

                warning_count += 1

        # Non-numeric or infinite values.
        nonnumeric_mask = (
            raw_values.notna()
            & ~np.isfinite(raw_values)
        )

        for _, row in analysis_stock.loc[
            nonnumeric_mask
        ].iterrows():

            add_issue(
                invalid_records,
                symbol,
                row["Date"],
                "NON_FINITE_VALUE",
                column,
                row[column],
                f"{column} contains a non-finite numeric value.",
                row["Source_File"],
            )

            invalid_count += 1

        # Positive prices are required.
        if column in PRICE_COLUMNS:

            nonpositive_mask = (
                raw_values.notna()
                & np.isfinite(raw_values)
                & (raw_values <= 0)
            )

            for _, row in analysis_stock.loc[
                nonpositive_mask
            ].iterrows():

                add_issue(
                    invalid_records,
                    symbol,
                    row["Date"],
                    "NON_POSITIVE_PRICE",
                    column,
                    row[column],
                    f"{column} must be greater than zero.",
                    row["Source_File"],
                )

                invalid_count += 1

        # Negative volume is invalid.
        if column == "Volume":

            negative_mask = (
                raw_values.notna()
                & np.isfinite(raw_values)
                & (raw_values < 0)
            )

            for _, row in analysis_stock.loc[
                negative_mask
            ].iterrows():

                add_issue(
                    invalid_records,
                    symbol,
                    row["Date"],
                    "NEGATIVE_VOLUME",
                    column,
                    row[column],
                    "Volume cannot be negative.",
                    row["Source_File"],
                )

                invalid_count += 1

            zero_mask = (
                raw_values.notna()
                & np.isfinite(raw_values)
                & (raw_values == 0)
            )

            for _, row in analysis_stock.loc[
                zero_mask
            ].iterrows():

                add_issue(
                    invalid_records,
                    symbol,
                    row["Date"],
                    "ZERO_VOLUME",
                    column,
                    row[column],
                    "Zero volume may indicate an inactive or unusual trading session.",
                    row["Source_File"],
                )

                warning_count += 1

    # --------------------------------------------------------
    # 09.5 OHLC consistency
    # --------------------------------------------------------

    ohlc_columns = ["Open", "High", "Low", "Close"]

    ohlc_valid_mask = pd.Series(
        True,
        index=analysis_stock.index,
    )

    for column in ohlc_columns:
        ohlc_valid_mask &= (
            analysis_stock[column].notna()
            & np.isfinite(analysis_stock[column])
            & (analysis_stock[column] > 0)
        )

    valid_ohlc = analysis_stock.loc[
        ohlc_valid_mask
    ]

    conditions = {
        "HIGH_BELOW_OPEN": (
            valid_ohlc["High"] < valid_ohlc["Open"]
        ),
        "HIGH_BELOW_CLOSE": (
            valid_ohlc["High"] < valid_ohlc["Close"]
        ),
        "LOW_ABOVE_OPEN": (
            valid_ohlc["Low"] > valid_ohlc["Open"]
        ),
        "LOW_ABOVE_CLOSE": (
            valid_ohlc["Low"] > valid_ohlc["Close"]
        ),
        "HIGH_BELOW_LOW": (
            valid_ohlc["High"] < valid_ohlc["Low"]
        ),
    }

    for violation_type, mask in conditions.items():

        for _, row in valid_ohlc.loc[mask].iterrows():

            add_issue(
                ohlc_violations,
                symbol,
                row["Date"],
                violation_type,
                "OHLC",
                None,
                "OHLC relationship is inconsistent.",
                row["Source_File"],
            )

            invalid_count += 1

    # --------------------------------------------------------
    # 09.6 Build valid price series
    # --------------------------------------------------------

    analysis_stock["Valid_Close"] = (
        analysis_stock["Close"].where(
            analysis_stock["Close"].notna()
            & np.isfinite(analysis_stock["Close"])
            & (analysis_stock["Close"] > 0)
        )
    )

    analysis_stock["Valid_Adj_Close"] = (
        analysis_stock["Adj Close"].where(
            analysis_stock["Adj Close"].notna()
            & np.isfinite(analysis_stock["Adj Close"])
            & (analysis_stock["Adj Close"] > 0)
        )
    )

    analysis_stock["Valid_Volume"] = (
        analysis_stock["Volume"].where(
            analysis_stock["Volume"].notna()
            & np.isfinite(analysis_stock["Volume"])
            & (analysis_stock["Volume"] >= 0)
        )
    )

    # --------------------------------------------------------
    # 09.7 Session adjacency and returns
    # --------------------------------------------------------

    analysis_stock["Calendar_Position"] = (
        analysis_stock["Date"].map(calendar_positions)
    )

    analysis_stock["Close_Return"] = np.nan
    analysis_stock["Adj_Close_Return"] = np.nan

    for position in range(1, len(analysis_stock)):

        current = analysis_stock.iloc[position]
        previous = analysis_stock.iloc[position - 1]

        if (
            pd.isna(current["Calendar_Position"])
            or pd.isna(previous["Calendar_Position"])
        ):
            continue

        # Only calculate a daily return when the observations
        # belong to consecutive approved trading sessions.
        if (
            current["Calendar_Position"]
            - previous["Calendar_Position"]
        ) != 1:
            continue

        if (
            pd.notna(current["Valid_Close"])
            and pd.notna(previous["Valid_Close"])
        ):

            analysis_stock.loc[
                position,
                "Close_Return",
            ] = (
                current["Valid_Close"]
                / previous["Valid_Close"]
                - 1
            )

        if (
            pd.notna(current["Valid_Adj_Close"])
            and pd.notna(previous["Valid_Adj_Close"])
        ):

            analysis_stock.loc[
                position,
                "Adj_Close_Return",
            ] = (
                current["Valid_Adj_Close"]
                / previous["Valid_Adj_Close"]
                - 1
            )

    # --------------------------------------------------------
    # 09.8 Return anomaly detection
    # --------------------------------------------------------

    for return_column in [
        "Close_Return",
        "Adj_Close_Return",
    ]:

        values = analysis_stock[return_column].to_numpy(
            dtype=float
        )

        for i, current_return in enumerate(values):

            if not np.isfinite(current_return):
                continue

            historical = values[
                max(0, i - ROLLING_WINDOW):i
            ]

            historical = historical[
                np.isfinite(historical)
            ]

            if len(historical) < MIN_HISTORY:
                continue

            z_score = robust_z_score(
                current_return,
                historical,
            )

            if (
                z_score is not None
                and abs(z_score) > ROBUST_Z_THRESHOLD
            ):

                row = analysis_stock.iloc[i]

                add_issue(
                    return_anomalies,
                    symbol,
                    row["Date"],
                    "UNUSUAL_DAILY_RETURN",
                    return_column,
                    current_return,
                    (
                        f"Historical robust z-score = {z_score:.2f}; "
                        "this is an anomaly flag, not an invalid record."
                    ),
                    row["Source_File"],
                )

                anomaly_count += 1

    # --------------------------------------------------------
    # 09.9 Adjusted price ratio diagnostics
    # --------------------------------------------------------

    analysis_stock["Adjustment_Ratio"] = (
        analysis_stock["Valid_Adj_Close"]
        / analysis_stock["Valid_Close"]
    )

    ratio_values = analysis_stock[
        "Adjustment_Ratio"
    ].to_numpy(dtype=float)

    log_ratio = np.full(
        len(ratio_values),
        np.nan,
        dtype=float,
    )

    valid_ratio_mask = (
        np.isfinite(ratio_values)
        & (ratio_values > 0)
    )

    log_ratio[valid_ratio_mask] = np.log(
        ratio_values[valid_ratio_mask]
    )

    ratio_changes = np.full(
        len(log_ratio),
        np.nan,
        dtype=float,
    )

    for i in range(1, len(log_ratio)):

        if (
            np.isfinite(log_ratio[i])
            and np.isfinite(log_ratio[i - 1])
        ):

            current_position = analysis_stock.iloc[i][
                "Calendar_Position"
            ]

            previous_position = analysis_stock.iloc[i - 1][
                "Calendar_Position"
            ]

            if (
                pd.notna(current_position)
                and pd.notna(previous_position)
                and current_position - previous_position == 1
            ):

                ratio_changes[i] = (
                    log_ratio[i] - log_ratio[i - 1]
                )

    for i, current_change in enumerate(ratio_changes):

        if not np.isfinite(current_change):
            continue

        historical = ratio_changes[
            max(0, i - ROLLING_WINDOW):i
        ]

        historical = historical[
            np.isfinite(historical)
        ]

        if len(historical) < MIN_HISTORY:
            continue

        z_score = robust_z_score(
            current_change,
            historical,
        )

        if (
            z_score is not None
            and abs(z_score) > ROBUST_Z_THRESHOLD
        ):

            row = analysis_stock.iloc[i]

            add_issue(
                adjusted_anomalies,
                symbol,
                row["Date"],
                "UNUSUAL_ADJUSTMENT_RATIO_CHANGE",
                "Adjustment_Ratio",
                ratio_values[i],
                (
                    f"Change in log adjustment ratio has robust "
                    f"z-score = {z_score:.2f}. "
                    "Corporate actions may explain this event."
                ),
                row["Source_File"],
            )

            anomaly_count += 1

    # --------------------------------------------------------
    # 09.10 Volume anomaly detection
    # --------------------------------------------------------

    volume_values = analysis_stock[
        "Valid_Volume"
    ].to_numpy(dtype=float)

    log_volume = np.full(
        len(volume_values),
        np.nan,
        dtype=float,
    )

    valid_volume_mask = (
        np.isfinite(volume_values)
        & (volume_values >= 0)
    )

    log_volume[valid_volume_mask] = np.log1p(
        volume_values[valid_volume_mask]
    )

    for i, current_volume in enumerate(log_volume):

        if not np.isfinite(current_volume):
            continue

        historical = log_volume[
            max(0, i - ROLLING_WINDOW):i
        ]

        historical = historical[
            np.isfinite(historical)
        ]

        if len(historical) < MIN_HISTORY:
            continue

        z_score = robust_z_score(
            current_volume,
            historical,
        )

        if (
            z_score is not None
            and abs(z_score) > ROBUST_Z_THRESHOLD
        ):

            row = analysis_stock.iloc[i]

            add_issue(
                volume_anomalies,
                symbol,
                row["Date"],
                "UNUSUAL_VOLUME",
                "Volume",
                row["Volume"],
                (
                    f"Historical log-volume robust z-score = "
                    f"{z_score:.2f}. Unusual volume is not "
                    "automatically considered a data error."
                ),
                row["Source_File"],
            )

            anomaly_count += 1

    # --------------------------------------------------------
    # 09.11 Stock-level summary
    # --------------------------------------------------------

    valid_close_count = int(
        analysis_stock["Valid_Close"].notna().sum()
    )

    valid_adj_close_count = int(
        analysis_stock["Valid_Adj_Close"].notna().sum()
    )

    valid_volume_count = int(
        analysis_stock["Valid_Volume"].notna().sum()
    )

    if invalid_count > 0:
        status = "REVIEW_REQUIRED"

    elif warning_count > 0 or anomaly_count > 0:
        status = "PASS_WITH_WARNINGS"

    else:
        status = "PASS"

    summary_records.append({
        "Original_Symbol": symbol,
        "Source_Types": "|".join(symbol_sources),
        "Source_Files_Count": len(source_files_for_symbol),
        "Source_Rows": len(stock),
        "Analysis_Rows": len(analysis_stock),
        "Valid_Close_Observations": valid_close_count,
        "Valid_Adj_Close_Observations": valid_adj_close_count,
        "Valid_Volume_Observations": valid_volume_count,
        "Invalid_Date_Rows": invalid_date_count,
        "Out_Of_Range_Rows": out_of_range_count,
        "Out_Of_Calendar_Rows": out_of_calendar_count,
        "Duplicate_Rows": duplicate_count,
        "Invalid_Issues": invalid_count,
        "Warning_Issues": warning_count,
        "Anomaly_Flags": anomaly_count,
        "Quality_Status": status,
        "YFinance_Tickers": "|".join(ticker_values),
    })

    if symbol_index % 250 == 0:
        print(
            f"Validated symbols: {symbol_index:,}/"
            f"{len(symbol_frames):,}"
        )


# ============================================================
# 10. BUILD OUTPUT DATAFRAMES
# ============================================================

print("\nBuilding validation outputs...")

summary_df = pd.DataFrame(summary_records)

invalid_df = pd.DataFrame(invalid_records)
ohlc_df = pd.DataFrame(ohlc_violations)
adjusted_df = pd.DataFrame(adjusted_anomalies)
returns_df = pd.DataFrame(return_anomalies)
volume_df = pd.DataFrame(volume_anomalies)
consistency_df = pd.DataFrame(consistency_issues)


# ============================================================
# 11. SAVE OUTPUTS
# ============================================================

print("\nSaving validation outputs...")

output_dataframes = {
    "summary": summary_df,
    "invalid": invalid_df,
    "ohlc": ohlc_df,
    "adjusted": adjusted_df,
    "returns": returns_df,
    "volume": volume_df,
    "consistency": consistency_df,
}

output_paths = {}

for key, dataframe in output_dataframes.items():

    path = save_dataframe(
        dataframe,
        OUTPUT_FILES[key],
    )

    output_paths[key] = str(
        path.relative_to(PROJECT_ROOT)
    )

    print(
        f"{OUTPUT_FILES[key]}: "
        f"{len(dataframe):,} rows"
    )


# ============================================================
# 12. BUILD AUDIT SUMMARY
# ============================================================

status_counts = (
    summary_df["Quality_Status"]
    .value_counts()
    .to_dict()
)

audit = {
    "stage": "07.4.3",
    "stage_name": "Individual Stock Price Quality Validation",
    "execution_timestamp_utc": datetime.now(
        timezone.utc
    ).isoformat(),

    "configuration": {
        "start_date": str(START_DATE.date()),
        "end_date_exclusive": str(END_DATE.date()),
        "rolling_window": ROLLING_WINDOW,
        "minimum_history": MIN_HISTORY,
        "robust_z_threshold": ROBUST_Z_THRESHOLD,
        "anomaly_detection_uses_past_observations_only": True,
        "anomalies_are_not_automatically_invalid": True,
        "raw_files_are_not_modified": True,
        "missing_sessions_break_daily_return_calculation": True,
    },

    "reference_data": {
        "universe_path": str(
            UNIVERSE_PATH.relative_to(PROJECT_ROOT)
        ),
        "universe_symbols": len(universe_symbols),
        "calendar_path": str(
            CALENDAR_PATH.relative_to(PROJECT_ROOT)
        ),
        "trading_sessions": len(calendar),
        "calendar_start": str(calendar.min().date()),
        "calendar_end": str(calendar.max().date()),
    },

    "source_files": {
        "batch_files": len(batch_files),
        "fallback_files": len(fallback_files),
        "total_files": len(source_files),
        "total_source_rows": total_source_rows,
        "symbols_found": len(symbol_frames),
    },

    "validation_results": {
        "symbols_validated": len(summary_df),
        "invalid_date_rows": total_invalid_dates,
        "out_of_range_rows": total_out_of_range_rows,
        "out_of_calendar_rows": total_out_of_calendar_rows,
        "duplicate_symbol_date_rows": total_duplicate_rows,
        "status_distribution": {
            str(key): int(value)
            for key, value in status_counts.items()
        },
        "invalid_price_records": len(invalid_df),
        "ohlc_violations": len(ohlc_df),
        "adjusted_price_anomalies": len(adjusted_df),
        "return_anomalies": len(returns_df),
        "volume_anomalies": len(volume_df),
        "symbol_consistency_issues": len(consistency_df),
    },

    "output_files": output_paths,

    "validation_notes": [
        "Close is used for raw OHLC validation and raw returns.",
        "Adj Close is used for adjusted returns and adjustment diagnostics.",
        "Differences between Close and Adj Close are not automatically errors.",
        "Large price movements are anomaly flags, not automatic invalid records.",
        "Unusual volume is an anomaly flag, not automatic invalid data.",
        "Daily returns are calculated only across consecutive SPY calendar sessions.",
        "Rolling anomaly thresholds use historical observations only.",
        "No raw source records are deleted or modified.",
        "This stage does not perform liquidity filtering or stock selection.",
    ],

    "execution_status": "COMPLETED",
}

audit_path = AUDIT_DIR / "stock_price_quality_audit.json"

with audit_path.open("w", encoding="utf-8") as file:
    json.dump(
        audit,
        file,
        indent=4,
        ensure_ascii=False,
    )


# ============================================================
# 13. FINAL EXECUTION REPORT
# ============================================================

print("\n" + "=" * 75)
print("STOCK PRICE QUALITY VALIDATION COMPLETED")
print("=" * 75)

print(f"Universe symbols: {len(universe_symbols):,}")
print(f"Symbols validated: {len(summary_df):,}")
print(f"Source rows: {total_source_rows:,}")

print("\nQuality status distribution:")

for status, count in status_counts.items():
    print(f"{status}: {count:,}")

print("\nDetected issues:")
print(f"Invalid price records: {len(invalid_df):,}")
print(f"OHLC violations: {len(ohlc_df):,}")
print(f"Adjusted price anomalies: {len(adjusted_df):,}")
print(f"Return anomalies: {len(returns_df):,}")
print(f"Volume anomalies: {len(volume_df):,}")
print(f"Symbol consistency issues: {len(consistency_df):,}")

print("\nAudit file:")
print(audit_path)

print("\nOutput directory:")
print(OUTPUT_DIR)

print("\nNo raw files were modified.")
print("=" * 75)