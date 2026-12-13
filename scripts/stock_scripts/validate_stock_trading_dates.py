from pathlib import Path
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json

import numpy as np
import pandas as pd


# ============================================================
# 1. PROJECT ROOT DISCOVERY
# ============================================================

PROJECT_ROOT = Path.cwd().resolve()

while not (PROJECT_ROOT / "data").is_dir():
    if PROJECT_ROOT.parent == PROJECT_ROOT:
        raise FileNotFoundError("Project root could not be identified.")

    PROJECT_ROOT = PROJECT_ROOT.parent


# ============================================================
# 2. PATHS AND CONFIGURATION
# ============================================================

RAW_DIR = PROJECT_ROOT / "data/raw/stocks/historical_v3"

BATCH_DIR = RAW_DIR / "batches"
FALLBACK_DIR = RAW_DIR / "fallback"

UNIVERSE_FILE = (
    PROJECT_ROOT
    / "data/processed/stocks/us_stock_universe_master.csv"
)

CALENDAR_FILE = (
    PROJECT_ROOT
    / "data/processed/market/trading_calendar.csv"
)

DOWNLOAD_LOG = (
    RAW_DIR / "logs/stock_download_results.csv"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "data/processed/stocks/stock_data_v3/temporal_validation"
)

AUDIT_DIR = (
    PROJECT_ROOT
    / "data/processed/stocks/stock_data_v3/audits"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
AUDIT_DIR.mkdir(parents=True, exist_ok=True)

START_DATE = pd.Timestamp("2021-12-01")
END_DATE = pd.Timestamp("2026-12-01")  # Exclusive

REQUIRED_HISTORY_COLUMNS = [
    "Date",
    "Close",
    "Original_Symbol",
    "YFinance_Ticker",
]


# ============================================================
# 3. HELPER FUNCTIONS
# ============================================================

def sha256_file(path):

    digest = hashlib.sha256()

    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def save_csv(data, path):

    pd.DataFrame(data).to_csv(path, index=False)


def get_symbol_column(df):

    candidates = [
        "Original_Symbol",
        "Symbol",
        "Ticker",
    ]

    for column in candidates:
        if column in df.columns:
            return column

    raise ValueError(
        f"Could not identify symbol column. "
        f"Available columns: {df.columns.tolist()}"
    )


def date_string(value):

    if pd.isna(value):
        return None

    return pd.Timestamp(value).strftime("%Y-%m-%d")


# ============================================================
# 4. INPUT VALIDATION
# ============================================================

print("=" * 75)
print("STOCK V3 TEMPORAL VALIDATION")
print("=" * 75)

for path in [
    BATCH_DIR,
    FALLBACK_DIR,
    UNIVERSE_FILE,
    CALENDAR_FILE,
    DOWNLOAD_LOG,
]:

    if not path.exists():
        raise FileNotFoundError(f"Required input not found: {path}")


# ============================================================
# 5. LOAD UNIVERSE
# ============================================================

print("\n[1/8] Loading stock universe...")

universe_df = pd.read_csv(UNIVERSE_FILE)

universe_symbol_column = get_symbol_column(universe_df)

universe_symbols = (
    universe_df[universe_symbol_column]
    .dropna()
    .astype(str)
    .str.strip()
    .tolist()
)

if len(universe_symbols) != len(set(universe_symbols)):
    raise ValueError("Duplicate symbols found in the master universe.")

universe_set = set(universe_symbols)

print(f"Universe rows: {len(universe_symbols):,}")
print(f"Unique symbols: {len(universe_set):,}")


# ============================================================
# 6. LOAD APPROVED TRADING CALENDAR
# ============================================================

print("\n[2/8] Loading approved SPY trading calendar...")

calendar_df = pd.read_csv(CALENDAR_FILE)

if "Date" not in calendar_df.columns:
    raise ValueError("Calendar does not contain Date.")

calendar_df["Date"] = pd.to_datetime(
    calendar_df["Date"],
    errors="coerce"
)

if calendar_df["Date"].isna().any():
    raise ValueError("Invalid dates found in the approved calendar.")

if calendar_df["Date"].duplicated().any():
    raise ValueError("Duplicate dates found in the approved calendar.")

calendar_df = calendar_df.sort_values("Date").reset_index(drop=True)

calendar_dates = calendar_df["Date"].to_numpy(dtype="datetime64[ns]")
calendar_ns = calendar_dates.astype("int64")

calendar_set = set(calendar_ns)

calendar_min = calendar_dates.min()
calendar_max = calendar_dates.max()

if len(calendar_dates) != 1254:
    raise ValueError(
        f"Unexpected calendar length: {len(calendar_dates)}"
    )

print(f"Trading sessions: {len(calendar_dates):,}")
print(f"Calendar start: {calendar_min}")
print(f"Calendar end: {calendar_max}")


# ============================================================
# 7. LOAD DOWNLOAD LOG
# ============================================================

print("\n[3/8] Loading download results...")

download_df = pd.read_csv(DOWNLOAD_LOG)

if download_df["Original_Symbol"].duplicated().any():
    raise ValueError("Duplicate symbols found in download results.")

download_df["Original_Symbol"] = (
    download_df["Original_Symbol"].astype(str).str.strip()
)

download_log_map = (
    download_df.set_index("Original_Symbol")
    .to_dict(orient="index")
)

log_symbols = set(download_log_map)

if log_symbols != universe_set:

    print("WARNING: Download log and master universe differ.")

    print(
        "Missing from log:",
        len(universe_set - log_symbols)
    )

    print(
        "Unexpected in log:",
        len(log_symbols - universe_set)
    )


# ============================================================
# 8. PREPARE ACCUMULATORS
# ============================================================

print("\n[4/8] Preparing validation accumulators...")

# Store only compact arrays per symbol.
# Raw source files remain unchanged.

symbol_dates = defaultdict(list)
symbol_sources = defaultdict(list)
symbol_valid_close_dates = defaultdict(list)

symbol_metrics = defaultdict(lambda: {
    "Source_Rows": 0,
    "Valid_Close_Count": 0,
    "Invalid_Date_Rows": 0,
    "Invalid_Close_Rows": 0,
    "Out_Of_Calendar_Rows": 0,
    "Out_Of_Range_Rows": 0,
    "Chronology_Violations": 0,
    "Source_Files": set(),
    "YFinance_Tickers": set(),
})

invalid_date_records = []
out_of_calendar_records = []
out_of_range_records = []
chronology_records = []

last_date_by_symbol = {}

history_files = (
    sorted(BATCH_DIR.glob("*.csv.gz"))
    + sorted(FALLBACK_DIR.glob("*.csv.gz"))
)

batch_files = sorted(BATCH_DIR.glob("*.csv.gz"))
fallback_files = sorted(FALLBACK_DIR.glob("*.csv.gz"))

if not batch_files:
    raise FileNotFoundError("No batch CSV files found.")

print(f"Batch files: {len(batch_files)}")
print(f"Fallback files: {len(fallback_files)}")
print(f"Total history files: {len(history_files)}")


# ============================================================
# 9. READ AND VALIDATE HISTORY FILES
# ============================================================

print("\n[5/8] Reading historical data...")

total_rows = 0

for file_number, file_path in enumerate(history_files, start=1):

    print(
        f"\rProcessing file {file_number}/{len(history_files)}: "
        f"{file_path.name}",
        end="",
        flush=True
    )

    df = pd.read_csv(
        file_path,
        usecols=REQUIRED_HISTORY_COLUMNS
    )

    df["Original_Symbol"] = (
        df["Original_Symbol"].astype(str).str.strip()
    )

    df["YFinance_Ticker"] = (
        df["YFinance_Ticker"].astype(str).str.strip()
    )

    parsed_dates = pd.to_datetime(
        df["Date"],
        errors="coerce"
    )

    close_values = pd.to_numeric(
        df["Close"],
        errors="coerce"
    )

    valid_date_mask = parsed_dates.notna()

    valid_close_mask = (
        valid_date_mask
        & close_values.notna()
        & np.isfinite(close_values)
        & (close_values > 0)
    )

    date_ns = parsed_dates.to_numpy(
        dtype="datetime64[ns]"
    ).astype("int64")

    date_ns[~valid_date_mask.to_numpy()] = np.iinfo(
        np.int64
    ).min

    in_calendar_mask = np.zeros(len(df), dtype=bool)

    valid_positions = np.flatnonzero(
        valid_date_mask.to_numpy()
    )

    if len(valid_positions):

        in_calendar_mask[valid_positions] = np.isin(
            date_ns[valid_positions],
            calendar_ns
        )

    out_calendar_mask = (
        valid_date_mask.to_numpy()
        & ~in_calendar_mask
    )

    out_range_mask = (
        valid_date_mask.to_numpy()
        & (
            (parsed_dates.to_numpy() < START_DATE.to_datetime64())
            | (parsed_dates.to_numpy() >= END_DATE.to_datetime64())
        )
    )

    invalid_positions = np.flatnonzero(
        ~valid_date_mask.to_numpy()
    )

    for position in invalid_positions:

        row = df.iloc[position]

        invalid_date_records.append({
            "Original_Symbol": row["Original_Symbol"],
            "Raw_Date": row["Date"],
            "Source_File": file_path.name,
            "Source_Row": int(position) + 2,
        })

    for position in np.flatnonzero(out_calendar_mask):

        row = df.iloc[position]

        out_of_calendar_records.append({
            "Original_Symbol": row["Original_Symbol"],
            "Date": date_string(parsed_dates.iloc[position]),
            "Source_File": file_path.name,
        })

    for position in np.flatnonzero(out_range_mask):

        row = df.iloc[position]

        out_of_range_records.append({
            "Original_Symbol": row["Original_Symbol"],
            "Date": date_string(parsed_dates.iloc[position]),
            "Source_File": file_path.name,
        })

    # Process each symbol while preserving its original row order.
    for symbol, positions in df.groupby(
        "Original_Symbol",
        sort=False
    ).indices.items():

        positions = np.asarray(positions)

        dates_for_symbol = date_ns[positions]

        valid_dates_for_symbol = dates_for_symbol[
            dates_for_symbol != np.iinfo(np.int64).min
        ]

        metrics = symbol_metrics[symbol]

        metrics["Source_Rows"] += len(positions)
        metrics["Valid_Close_Count"] += int(
            valid_close_mask.iloc[positions].sum()
        )
        metrics["Invalid_Date_Rows"] += int(
            (~valid_date_mask.iloc[positions]).sum()
        )
        metrics["Invalid_Close_Rows"] += int(
            (
                valid_date_mask.iloc[positions]
                & ~valid_close_mask.iloc[positions]
            ).sum()
        )
        metrics["Out_Of_Calendar_Rows"] += int(
            out_calendar_mask[positions].sum()
        )
        metrics["Out_Of_Range_Rows"] += int(
            out_range_mask[positions].sum()
        )

        metrics["Source_Files"].add(file_path.name)

        metrics["YFinance_Tickers"].update(
            df.iloc[positions]["YFinance_Ticker"].dropna().tolist()
        )

        # Chronology check: preserve source sequence.
        previous_date = last_date_by_symbol.get(symbol)

        for current_date in valid_dates_for_symbol:

            if (
                previous_date is not None
                and current_date < previous_date
            ):

                metrics["Chronology_Violations"] += 1

                chronology_records.append({
                    "Original_Symbol": symbol,
                    "Previous_Date": date_string(
                        pd.Timestamp(previous_date)
                    ),
                    "Current_Date": date_string(
                        pd.Timestamp(current_date)
                    ),
                    "Source_File": file_path.name,
                })

            previous_date = current_date

        if previous_date is not None:
            last_date_by_symbol[symbol] = previous_date

        # Keep dates in their original order for duplicate detection.
        symbol_dates[symbol].append(dates_for_symbol)

        symbol_sources[symbol].append(
            np.full(
                len(positions),
                file_number - 1,
                dtype=np.int16
            )
        )

        # Store dates only when Close is a valid positive value.
        group_valid_close_mask = (
            valid_close_mask.iloc[positions].to_numpy(dtype=bool)
        )

        valid_close_dates_for_symbol = (
            date_ns[positions][group_valid_close_mask]
        )

        symbol_valid_close_dates[symbol].append(
            valid_close_dates_for_symbol
        )

    total_rows += len(df)

print("\n")
print(f"Total historical rows: {total_rows:,}")


# ============================================================
# 10. SYMBOL-LEVEL TEMPORAL VALIDATION
# ============================================================

print("\n[6/8] Calculating symbol-level temporal metrics...")

source_file_names = [p.name for p in history_files]

summary_records = []
duplicate_records = []
missing_session_records = []

total_duplicate_rows = 0
total_missing_sessions = 0

for symbol in universe_symbols:

    metrics = symbol_metrics[symbol]

    date_arrays = symbol_dates.get(symbol, [])

    if date_arrays:
        all_dates = np.concatenate(date_arrays)
        all_sources = np.concatenate(symbol_sources[symbol])
    else:
        all_dates = np.array([], dtype=np.int64)
        all_sources = np.array([], dtype=np.int16)

    valid_date_mask = (
        all_dates != np.iinfo(np.int64).min
    )

    parseable_dates = all_dates[valid_date_mask]
    parseable_sources = all_sources[valid_date_mask]

    # Duplicate detection across all files.
    duplicated_mask = pd.Series(
        parseable_dates
    ).duplicated(keep="first").to_numpy()

    duplicate_count = int(duplicated_mask.sum())

    total_duplicate_rows += duplicate_count

    for position in np.flatnonzero(duplicated_mask):

        duplicate_records.append({
            "Original_Symbol": symbol,
            "Date": date_string(
                pd.Timestamp(parseable_dates[position])
            ),
            "Source_File": source_file_names[
                parseable_sources[position]
            ],
        })

    # Valid positive Close observations.
    # Only dates within the approved calendar count.
    # Valid positive Close observations.
    # Only valid Close dates inside the approved calendar count.

    valid_close_date_arrays = symbol_valid_close_dates.get(
        symbol,
        []
    )

    if valid_close_date_arrays:

        all_valid_close_dates = np.concatenate(
            valid_close_date_arrays
        )

        valid_calendar_mask = np.isin(
            all_valid_close_dates,
            calendar_ns
        )

        valid_close_dates = np.unique(
            all_valid_close_dates[valid_calendar_mask]
        )

    else:

        valid_close_dates = np.array([], dtype=np.int64)


    if len(valid_close_dates):

        first_date_ns = int(valid_close_dates.min())
        last_date_ns = int(valid_close_dates.max())

        first_date = pd.Timestamp(first_date_ns)
        last_date = pd.Timestamp(last_date_ns)

        start_position = np.searchsorted(
            calendar_ns,
            first_date_ns
        )

        end_position = np.searchsorted(
            calendar_ns,
            last_date_ns
        )

        active_sessions = calendar_ns[
            start_position:end_position + 1
        ]

        observed_sessions = set(
            valid_close_dates.tolist()
        )

        missing_sessions = [
            session
            for session in active_sessions
            if int(session) not in observed_sessions
        ]

        active_session_count = len(active_sessions)
        observed_session_count = len(observed_sessions)
        missing_session_count = len(missing_sessions)

        completeness = (
            observed_session_count / active_session_count * 100
            if active_session_count
            else np.nan
        )

        for missing_date in missing_sessions:

            missing_session_records.append({
                "Original_Symbol": symbol,
                "Missing_Trading_Date": date_string(
                    pd.Timestamp(missing_date)
                ),
            })

        first_valid_date = date_string(first_date)
        last_valid_date = date_string(last_date)

    else:

        active_session_count = 0
        observed_session_count = 0
        missing_session_count = 0
        completeness = np.nan
        first_valid_date = None
        last_valid_date = None

    total_missing_sessions += missing_session_count

    log_info = download_log_map.get(symbol, {})

    download_status = log_info.get(
        "Download_Status",
        "MISSING_FROM_DOWNLOAD_LOG"
    )

    returned_rows = int(
        log_info.get("Returned_Rows", 0) or 0
    )

    row_count_matches_log = (
        returned_rows == metrics["Source_Rows"]
    )

    if metrics["Source_Rows"] == 0:

        temporal_status = (
            "NO_USABLE_DATA"
            if download_status == "NO_USABLE_DATA"
            else "NO_SOURCE_ROWS"
        )

    elif metrics["Valid_Close_Count"] == 0:

        temporal_status = "NO_VALID_CLOSE"

    elif (
        metrics["Invalid_Date_Rows"] > 0
        or duplicate_count > 0
        or metrics["Out_Of_Calendar_Rows"] > 0
        or metrics["Out_Of_Range_Rows"] > 0
        or metrics["Chronology_Violations"] > 0
    ):

        temporal_status = "REVIEW_TEMPORAL_EXCEPTIONS"

    else:

        temporal_status = "TEMPORAL_CHECKS_PASS"

    summary_records.append({

        "Original_Symbol": symbol,

        "Download_Status": download_status,
        "Primary_Ticker": log_info.get("Primary_Ticker"),
        "Successful_Ticker": log_info.get("Successful_Ticker"),

        "Source_Rows": metrics["Source_Rows"],
        "Download_Log_Rows": returned_rows,
        "Row_Count_Matches_Log": row_count_matches_log,

        "Valid_Close_Count": metrics["Valid_Close_Count"],

        "First_Valid_Date": first_valid_date,
        "Last_Valid_Date": last_valid_date,

        "Active_SPY_Sessions": active_session_count,
        "Observed_SPY_Sessions": observed_session_count,
        "Missing_SPY_Sessions": missing_session_count,

        "Completeness_Pct": (
            round(completeness, 4)
            if pd.notna(completeness)
            else np.nan
        ),

        "Invalid_Date_Rows": metrics["Invalid_Date_Rows"],
        "Invalid_Close_Rows": metrics["Invalid_Close_Rows"],

        "Out_Of_Calendar_Rows": metrics["Out_Of_Calendar_Rows"],
        "Out_Of_Range_Rows": metrics["Out_Of_Range_Rows"],

        "Duplicate_Date_Rows": duplicate_count,
        "Chronology_Violations": metrics["Chronology_Violations"],

        "Source_File_Count": len(metrics["Source_Files"]),

        "YFinance_Tickers": ";".join(
            sorted(metrics["YFinance_Tickers"])
        ),

        "Temporal_Status": temporal_status,
    })


summary_df = pd.DataFrame(summary_records)


# ============================================================
# 11. SAVE VALIDATION OUTPUTS
# ============================================================

print("\n[7/8] Saving validation outputs...")

summary_path = (
    OUTPUT_DIR / "stock_trading_date_validation.csv"
)

missing_path = (
    OUTPUT_DIR / "stock_missing_trading_sessions.csv"
)

duplicates_path = (
    OUTPUT_DIR / "stock_duplicate_trading_dates.csv"
)

invalid_dates_path = (
    OUTPUT_DIR / "stock_invalid_dates.csv"
)

out_calendar_path = (
    OUTPUT_DIR / "stock_out_of_calendar_dates.csv"
)

out_range_path = (
    OUTPUT_DIR / "stock_out_of_range_dates.csv"
)

chronology_path = (
    OUTPUT_DIR / "stock_chronology_violations.csv"
)

summary_df.to_csv(summary_path, index=False)

save_csv(
    missing_session_records,
    missing_path
)

save_csv(
    duplicate_records,
    duplicates_path
)

save_csv(
    invalid_date_records,
    invalid_dates_path
)

save_csv(
    out_of_calendar_records,
    out_calendar_path
)

save_csv(
    out_of_range_records,
    out_range_path
)

save_csv(
    chronology_records,
    chronology_path
)


# ============================================================
# 12. BUILD AUDIT
# ============================================================

print("\n[8/8] Building validation audit...")

status_distribution = (
    summary_df["Temporal_Status"]
    .value_counts()
    .to_dict()
)

audit = {

    "project": "US Stock Historical Data",
    "stage": "07.4.2 - Individual Stock Temporal Validation",

    "generated_at_utc": datetime.now(
        timezone.utc
    ).isoformat(),

    "validation_scope": [
        "Date parsing",
        "Trading calendar alignment",
        "Duplicate symbol-date detection",
        "Chronological ordering",
        "Project date boundaries",
        "Active-period trading-session coverage",
        "Download log reconciliation",
    ],

    "explicit_exclusions": [
        "Price quality assessment",
        "Liquidity filtering",
        "Corporate action validation",
        "Stock completeness approval",
        "Modeling or strategy eligibility",
    ],

    "inputs": {

        "universe_file": str(UNIVERSE_FILE),
        "calendar_file": str(CALENDAR_FILE),
        "download_log": str(DOWNLOAD_LOG),

        "batch_files": len(batch_files),
        "fallback_files": len(fallback_files),
        "total_history_files": len(history_files),

        "universe_rows": len(universe_df),
        "unique_universe_symbols": len(universe_set),

        "calendar_sessions": len(calendar_dates),
        "calendar_start": date_string(calendar_min),
        "calendar_end": date_string(calendar_max),

        "project_start": date_string(START_DATE),
        "project_end_exclusive": date_string(END_DATE),
    },

    "results": {

        "total_source_rows": total_rows,

        "symbols_in_summary": len(summary_df),

        "symbols_with_source_rows": int(
            (summary_df["Source_Rows"] > 0).sum()
        ),

        "symbols_with_valid_close": int(
            (summary_df["Valid_Close_Count"] > 0).sum()
        ),

        "symbols_without_valid_close": int(
            (summary_df["Valid_Close_Count"] == 0).sum()
        ),

        "total_valid_close_observations": int(
            summary_df["Valid_Close_Count"].sum()
        ),

        "invalid_date_rows": len(invalid_date_records),

        "out_of_calendar_rows": len(
            out_of_calendar_records
        ),

        "out_of_range_rows": len(
            out_of_range_records
        ),

        "duplicate_symbol_date_rows": total_duplicate_rows,

        "chronology_violations": len(
            chronology_records
        ),

        "missing_spy_sessions_within_active_periods": (
            total_missing_sessions
        ),

        "download_log_row_count_mismatches": int(
            (~summary_df["Row_Count_Matches_Log"]).sum()
        ),

        "status_distribution": status_distribution,
    },

    "output_files": {

        "symbol_summary": str(summary_path),
        "missing_sessions": str(missing_path),
        "duplicate_dates": str(duplicates_path),
        "invalid_dates": str(invalid_dates_path),
        "out_of_calendar_dates": str(out_calendar_path),
        "out_of_range_dates": str(out_range_path),
        "chronology_violations": str(chronology_path),
    },

    "source_files_modified": False,

    "independent_review_required": True,
}


audit_path = AUDIT_DIR / "stock_trading_date_validation_audit.json"

with open(audit_path, "w", encoding="utf-8") as file:
    json.dump(
        audit,
        file,
        indent=4,
        ensure_ascii=False,
        default=str
    )


# ============================================================
# 13. FINAL CONSOLE REPORT
# ============================================================

print("\n" + "=" * 75)
print("STOCK TEMPORAL VALIDATION SUMMARY")
print("=" * 75)

print(f"Universe symbols: {len(universe_set):,}")
print(f"Symbols in output: {len(summary_df):,}")

print(
    f"Symbols with valid Close: "
    f"{(summary_df['Valid_Close_Count'] > 0).sum():,}"
)

print(
    f"Symbols without valid Close: "
    f"{(summary_df['Valid_Close_Count'] == 0).sum():,}"
)

print(
    f"Valid Close observations: "
    f"{summary_df['Valid_Close_Count'].sum():,}"
)

print(
    f"Invalid dates: "
    f"{len(invalid_date_records):,}"
)

print(
    f"Out-of-calendar dates: "
    f"{len(out_of_calendar_records):,}"
)

print(
    f"Out-of-range dates: "
    f"{len(out_of_range_records):,}"
)

print(
    f"Duplicate symbol-date rows: "
    f"{total_duplicate_rows:,}"
)

print(
    f"Chronology violations: "
    f"{len(chronology_records):,}"
)

print(
    f"Missing SPY sessions within active periods: "
    f"{total_missing_sessions:,}"
)

print("\nTemporal status distribution:")

for status, count in status_distribution.items():
    print(f"  {status}: {count:,}")

print("\nOutput directory:")
print(OUTPUT_DIR)

print("\nAudit:")
print(audit_path)

print("\n" + "=" * 75)
print("TEMPORAL VALIDATION EXECUTION COMPLETED")
print("Independent notebook review is still required.")
print("=" * 75)