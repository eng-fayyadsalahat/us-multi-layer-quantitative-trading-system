import json
import os
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd


# ============================================================
# IMPORT CONFIGURATION
# ============================================================

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent.parent

sys.path.insert(0, str(SCRIPT_DIR))

import config


# ============================================================
# CONSTANTS
# ============================================================

REQUIRED_COLUMNS = [
    "series_id",
    "observation_date",
    "vintage_date",
    "value",
]

ADDED_COLUMNS = [
    "Available_From_Date",
    "Available_Session_Index",
    "Calendar_Days_To_Availability",
    "Is_Vintage_Date_Trading_Session",
    "Alignment_Status",
]

TEMP_ALIGNED_FILE = Path(
    str(config.ALIGNED_DATA_FILE) + ".tmp"
)

TEMP_MAPPING_FILE = Path(
    str(config.CALENDAR_MAPPING_FILE) + ".tmp"
)

TEMP_SUMMARY_FILE = Path(
    str(config.SUMMARY_FILE) + ".tmp"
)

TEMP_AUDIT_FILE = Path(
    str(config.AUDIT_FILE) + ".tmp"
)


# ============================================================
# HELPERS
# ============================================================

def json_safe(value):

    if isinstance(value, dict):
        return {
            str(k): json_safe(v)
            for k, v in value.items()
        }

    if isinstance(value, list):
        return [json_safe(v) for v in value]

    if isinstance(value, (np.integer,)):
        return int(value)

    if isinstance(value, (np.floating,)):
        return float(value)

    if isinstance(value, (np.bool_,)):
        return bool(value)

    if pd.isna(value):
        return None

    return value


def get_target_series():

    if config.RUN_ALL_SERIES:
        return config.TARGET_SERIES.copy()

    return config.SELECTED_SERIES.copy()


def load_trading_calendar():

    calendar = pd.read_csv(
        config.TRADING_CALENDAR_FILE
    )

    date_column = config.TRADING_CALENDAR_COLUMN

    if date_column not in calendar.columns:
        raise ValueError(
            f"Missing calendar column: {date_column}"
        )

    calendar[date_column] = pd.to_datetime(
        calendar[date_column],
        errors="coerce"
    )

    if calendar[date_column].isna().any():
        raise ValueError(
            "Trading calendar contains invalid dates."
        )

    if calendar[date_column].duplicated().any():
        raise ValueError(
            "Trading calendar contains duplicate dates."
        )

    calendar = calendar.sort_values(
        date_column
    ).reset_index(drop=True)

    dates = calendar[date_column].to_numpy(
        dtype="datetime64[ns]"
    )

    if len(dates) == 0:
        raise ValueError("Trading calendar is empty.")

    if not np.all(dates[1:] > dates[:-1]):
        raise ValueError(
            "Trading calendar is not strictly increasing."
        )

    if "Trading_Session_Index" in calendar.columns:

        session_indices = pd.to_numeric(
            calendar["Trading_Session_Index"],
            errors="raise"
        ).to_numpy()

    else:

        session_indices = np.arange(
            len(calendar),
            dtype=np.int64
        )

    return calendar, dates, session_indices


# ============================================================
# MAIN PIPELINE
# ============================================================

def run_pipeline():

    print("=" * 75)
    print("FRED VINTAGE TEMPORAL ALIGNMENT")
    print("=" * 75)

    config.validate_config()

    target_series = get_target_series()

    if not target_series:
        raise ValueError("No target series selected.")

    # --------------------------------------------------------
    # OUTPUT DIRECTORIES
    # --------------------------------------------------------

    config.FRED_ALIGNMENT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    config.SUMMARY_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    config.AUDIT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # --------------------------------------------------------
    # TRADING CALENDAR
    # --------------------------------------------------------

    calendar, trading_dates, session_indices = (
        load_trading_calendar()
    )

    print("\nTrading calendar loaded.")
    print("Sessions:", len(trading_dates))
    print("First session:", trading_dates[0])
    print("Last session:", trading_dates[-1])

    # --------------------------------------------------------
    # INITIALIZE TEMPORARY OUTPUT
    # --------------------------------------------------------

    for file in [
        TEMP_ALIGNED_FILE,
        TEMP_MAPPING_FILE,
        TEMP_SUMMARY_FILE,
        TEMP_AUDIT_FILE,
    ]:

        if file.exists():
            file.unlink()

    global_audit = {
        "status": "RUNNING",
        "total_series": len(target_series),
        "successful_series": 0,
        "failed_series": 0,
        "total_input_rows": 0,
        "total_output_rows": 0,
        "total_aligned_rows": 0,
        "total_pending_rows": 0,
        "total_missing_values": 0,
        "total_duplicate_keys": 0,
        "total_unsorted_rows": 0,
        "series": {},
        "errors": [],
    }

    summary_records = []
    mapping_records = []

    # --------------------------------------------------------
    # PROCESS EACH SERIES
    # --------------------------------------------------------
    aligned_output_initialized = False

    for series_number, series_id in enumerate(
        target_series,
        start=1
    ):

        print("\n" + "-" * 75)
        print(
            f"[{series_number}/{len(target_series)}] "
            f"Processing {series_id}"
        )
        print("-" * 75)

        input_file = (
            config.INDIVIDUAL_VINTAGE_DIR
            / f"{series_id}.csv"
        )

        if not input_file.exists():

            message = (
                f"Input file not found for {series_id}: "
                f"{input_file}"
            )

            global_audit["failed_series"] += 1
            global_audit["errors"].append(message)

            print("FAILED:", message)
            continue

        try:

            # ------------------------------------------------
            # SERIES COUNTERS
            # ------------------------------------------------

            total_rows = 0
            missing_values = 0
            aligned_rows = 0
            pending_rows = 0
            duplicate_keys = 0
            unsorted_rows = 0

            delay_sum = 0
            delay_min = None
            delay_max = None

            delay_distribution = Counter()

            mapping_stats = {}

            previous_last_key = None

            # ------------------------------------------------
            # READ INPUT IN CHUNKS
            # ------------------------------------------------

            reader = pd.read_csv(
                input_file,
                chunksize=config.CHUNK_SIZE,
                encoding=config.CSV_ENCODING,
            )

            for chunk_number, chunk in enumerate(
                reader,
                start=1
            ):

                # --------------------------------------------
                # COLUMN VALIDATION
                # --------------------------------------------

                missing_columns = (
                    set(REQUIRED_COLUMNS)
                    - set(chunk.columns)
                )

                if missing_columns:

                    raise ValueError(
                        f"Missing columns: {missing_columns}"
                    )

                chunk = chunk[REQUIRED_COLUMNS].copy()

                # --------------------------------------------
                # DATE VALIDATION
                # --------------------------------------------

                chunk["observation_date"] = pd.to_datetime(
                    chunk["observation_date"],
                    errors="coerce"
                )

                chunk["vintage_date"] = pd.to_datetime(
                    chunk["vintage_date"],
                    errors="coerce"
                )

                if chunk["observation_date"].isna().any():

                    raise ValueError(
                        "Invalid observation_date detected."
                    )

                if chunk["vintage_date"].isna().any():

                    raise ValueError(
                        "Invalid vintage_date detected."
                    )

                # --------------------------------------------
                # SERIES VALIDATION
                # --------------------------------------------

                if not chunk["series_id"].eq(series_id).all():

                    raise ValueError(
                        f"Unexpected series_id in {series_id} file."
                    )

                # --------------------------------------------
                # SORTING AND DUPLICATE VALIDATION
                # --------------------------------------------

                keys = pd.MultiIndex.from_frame(
                    chunk[
                        [
                            "observation_date",
                            "vintage_date",
                        ]
                    ]
                )

                duplicate_mask = keys.duplicated(
                    keep=False
                )

                duplicate_keys += int(
                    duplicate_mask.sum()
                )

                if not keys.is_monotonic_increasing:

                    unsorted_rows += 1

                first_key = (
                    chunk["observation_date"].iloc[0],
                    chunk["vintage_date"].iloc[0],
                )

                last_key = (
                    chunk["observation_date"].iloc[-1],
                    chunk["vintage_date"].iloc[-1],
                )

                if previous_last_key is not None:

                    if first_key < previous_last_key:
                        unsorted_rows += 1

                    elif first_key == previous_last_key:
                        duplicate_keys += 1

                previous_last_key = last_key

                if duplicate_keys > 0:
                    raise ValueError(
                        "Duplicate observation/vintage keys detected."
                    )

                if unsorted_rows > 0:
                    raise ValueError(
                        "Input records are not correctly sorted."
                    )

                # --------------------------------------------
                # VINTAGE DATE ALIGNMENT
                # --------------------------------------------

                vintage_dates = chunk[
                    "vintage_date"
                ].to_numpy(
                    dtype="datetime64[ns]"
                )

                # side="right" guarantees:
                # Available_From_Date > vintage_date

                positions = np.searchsorted(
                    trading_dates,
                    vintage_dates,
                    side="right"
                )

                aligned_mask = (
                    positions < len(trading_dates)
                )

                available_dates = np.full(
                    len(chunk),
                    np.datetime64("NaT"),
                    dtype="datetime64[ns]"
                )

                available_indices = np.full(
                    len(chunk),
                    np.nan,
                    dtype=float
                )

                calendar_delays = np.full(
                    len(chunk),
                    np.nan,
                    dtype=float
                )

                if aligned_mask.any():

                    valid_positions = positions[
                        aligned_mask
                    ]

                    available_dates[
                        aligned_mask
                    ] = trading_dates[
                        valid_positions
                    ]

                    available_indices[
                        aligned_mask
                    ] = session_indices[
                        valid_positions
                    ]

                    calendar_delays[
                        aligned_mask
                    ] = (
                        available_dates[aligned_mask]
                        - vintage_dates[aligned_mask]
                    ).astype(
                        "timedelta64[D]"
                    ).astype(int)

                is_trading_session = np.isin(
                    vintage_dates,
                    trading_dates
                )

                alignment_status = np.where(
                    aligned_mask,
                    "ALIGNED",
                    "PENDING_CALENDAR_BOUNDARY"
                )

                # --------------------------------------------
                # ADD ALIGNMENT COLUMNS
                # --------------------------------------------

                chunk["Available_From_Date"] = (
                    available_dates
                )

                chunk["Available_Session_Index"] = (
                    available_indices
                )

                chunk["Calendar_Days_To_Availability"] = (
                    calendar_delays
                )

                chunk["Is_Vintage_Date_Trading_Session"] = (
                    is_trading_session
                )

                chunk["Alignment_Status"] = (
                    alignment_status
                )

                # --------------------------------------------
                # TEMPORAL SAFETY CHECK
                # --------------------------------------------

                if np.any(
                    available_dates[aligned_mask]
                    <= vintage_dates[aligned_mask]
                ):

                    raise ValueError(
                        "Look-ahead risk: availability date "
                        "is not strictly after vintage date."
                    )

                # --------------------------------------------
                # UPDATE COUNTERS
                # --------------------------------------------

                rows = len(chunk)

                chunk_aligned = int(
                    aligned_mask.sum()
                )

                chunk_pending = int(
                    (~aligned_mask).sum()
                )

                chunk_missing = int(
                    chunk["value"].isna().sum()
                )

                total_rows += rows
                aligned_rows += chunk_aligned
                pending_rows += chunk_pending
                missing_values += chunk_missing

                # --------------------------------------------
                # DELAY STATISTICS
                # --------------------------------------------

                valid_delays = calendar_delays[
                    aligned_mask
                ].astype(int)

                if len(valid_delays):

                    delay_sum += int(
                        valid_delays.sum()
                    )

                    current_min = int(
                        valid_delays.min()
                    )

                    current_max = int(
                        valid_delays.max()
                    )

                    delay_min = (
                        current_min
                        if delay_min is None
                        else min(delay_min, current_min)
                    )

                    delay_max = (
                        current_max
                        if delay_max is None
                        else max(delay_max, current_max)
                    )

                    delay_distribution.update(
                        Counter(valid_delays.tolist())
                    )

                # --------------------------------------------
                # VINTAGE DATE MAPPING STATISTICS
                # --------------------------------------------
                mapping_frame = pd.DataFrame({
                    "vintage_date": vintage_dates,
                    "Available_From_Date": available_dates,
                    "Available_Session_Index": available_indices,
                    "Calendar_Days_To_Availability": calendar_delays,
                    "Is_Vintage_Date_Trading_Session": is_trading_session,
                    "Alignment_Status": alignment_status,
                    "value": chunk["value"].to_numpy(),
                })

                grouped_mapping = mapping_frame.groupby(
                    "vintage_date",
                    sort=False
                )

                for vintage_date, group in grouped_mapping:

                    key = pd.Timestamp(vintage_date)

                    if key not in mapping_stats:

                        mapping_stats[key] = {
                            "Available_From_Date": (
                                group["Available_From_Date"].iloc[0]
                            ),
                            "Available_Session_Index": (
                                group["Available_Session_Index"].iloc[0]
                            ),
                            "Calendar_Days_To_Availability": (
                                group["Calendar_Days_To_Availability"].iloc[0]
                            ),
                            "Is_Vintage_Date_Trading_Session": (
                                group["Is_Vintage_Date_Trading_Session"].iloc[0]
                            ),
                            "Alignment_Status": (
                                group["Alignment_Status"].iloc[0]
                            ),
                            "Record_Count": 0,
                            "Missing_Value_Count": 0,
                        }

                    mapping_stats[key]["Record_Count"] += len(group)

                    mapping_stats[key]["Missing_Value_Count"] += int(
                            group["value"].isna().sum())

                # --------------------------------------------
                # WRITE ALIGNED CHUNK
                # --------------------------------------------
                

                write_header = not aligned_output_initialized

                chunk.to_csv(
                    TEMP_ALIGNED_FILE,
                    mode="w" if write_header else "a",
                    index=False,
                    header=write_header,
                    encoding=config.CSV_ENCODING,
                    date_format=config.CSV_DATE_FORMAT,
                )

                aligned_output_initialized = True
                
                if chunk_number % 5 == 0:

                    print(
                        f"  Processed chunks: {chunk_number:,} "
                        f"| Rows: {total_rows:,}"
                    )

            # ------------------------------------------------
            # SERIES COMPLETION
            # ------------------------------------------------

            if total_rows == 0:

                raise ValueError(
                    "Input series contains no records."
                )

            if aligned_rows + pending_rows != total_rows:

                raise ValueError(
                    "Aligned and pending row counts do not "
                    "equal total input rows."
                )

            mean_delay = (
                delay_sum / aligned_rows
                if aligned_rows > 0
                else None
            )

            summary_records.append({

                "series_id": series_id,

                "total_rows": total_rows,

                "aligned_rows": aligned_rows,

                "pending_rows": pending_rows,

                "alignment_percentage": (
                    aligned_rows / total_rows * 100
                ),

                "missing_values": missing_values,

                "mean_calendar_days_to_availability": mean_delay,

                "min_calendar_days_to_availability": delay_min,

                "max_calendar_days_to_availability": delay_max,

                "unique_vintage_dates": len(mapping_stats),

            })

            # ------------------------------------------------
            # MAPPING RECORDS
            # ------------------------------------------------

            for vintage_date, stats in sorted(
                mapping_stats.items()
            ):

                mapping_records.append({

                    "series_id": series_id,

                    "vintage_date": vintage_date,

                    **stats,

                })

            # ------------------------------------------------
            # SERIES AUDIT
            # ------------------------------------------------

            global_audit["series"][series_id] = {

                "status": "SUCCESS",

                "total_rows": total_rows,

                "aligned_rows": aligned_rows,

                "pending_rows": pending_rows,

                "missing_values": missing_values,

                "duplicate_keys": duplicate_keys,

                "unsorted_rows": unsorted_rows,

                "unique_vintage_dates": len(mapping_stats),

                "mean_calendar_days_to_availability": mean_delay,

                "min_calendar_days_to_availability": delay_min,

                "max_calendar_days_to_availability": delay_max,

                "delay_distribution": {
                    str(k): int(v)
                    for k, v in sorted(
                        delay_distribution.items()
                    )
                },

            }

            global_audit["successful_series"] += 1

            global_audit["total_input_rows"] += total_rows

            global_audit["total_output_rows"] += total_rows

            global_audit["total_aligned_rows"] += aligned_rows

            global_audit["total_pending_rows"] += pending_rows

            global_audit["total_missing_values"] += missing_values

            print("\nSeries completed:", series_id)
            print("Rows:", f"{total_rows:,}")
            print("Aligned:", f"{aligned_rows:,}")
            print("Pending:", f"{pending_rows:,}")
            print(
                "Alignment:",
                f"{aligned_rows / total_rows * 100:.4f}%"
            )

        except Exception as exc:

            global_audit["failed_series"] += 1

            error_message = (
                f"{series_id}: {type(exc).__name__}: {exc}"
            )

            global_audit["errors"].append(
                error_message
            )

            global_audit["series"][series_id] = {
                "status": "FAILED",
                "error": error_message,
            }

            print("\nFAILED:", error_message)

            # Stop rather than publish incomplete combined output.
            raise

    # ========================================================
    # FINALIZE OUTPUTS
    # ========================================================

    print("\n" + "=" * 75)
    print("FINALIZING FRED ALIGNMENT OUTPUTS")
    print("=" * 75)

    if global_audit["successful_series"] != len(target_series):

        raise RuntimeError(
            "Not all selected series were processed successfully."
        )

    # --------------------------------------------------------
    # SUMMARY
    # --------------------------------------------------------

    summary_df = pd.DataFrame(summary_records)

    summary_df.to_csv(
        TEMP_SUMMARY_FILE,
        index=False,
        encoding=config.CSV_ENCODING
    )

    # --------------------------------------------------------
    # MAPPING
    # --------------------------------------------------------

    mapping_df = pd.DataFrame(mapping_records)

    mapping_df["vintage_date"] = pd.to_datetime(
        mapping_df["vintage_date"]
    )

    mapping_df.to_csv(
        TEMP_MAPPING_FILE,
        index=False,
        encoding=config.CSV_ENCODING,
        date_format=config.CSV_DATE_FORMAT
    )

    # --------------------------------------------------------
    # GLOBAL AUDIT
    # --------------------------------------------------------

    global_audit["status"] = "SUCCESS"

    global_audit["alignment_percentage"] = (
        global_audit["total_aligned_rows"]
        / global_audit["total_output_rows"]
        * 100
        if global_audit["total_output_rows"] > 0
        else 0
    )

    global_audit["unmapped_vintage_dates"] = int(
        (
            mapping_df["Alignment_Status"]
            == "PENDING_CALENDAR_BOUNDARY"
        ).sum()
    )

    global_audit["total_unique_mapping_records"] = len(
        mapping_df
    )

    global_audit["output_files"] = {

        "aligned_data": str(config.ALIGNED_DATA_FILE),

        "calendar_mapping": str(config.CALENDAR_MAPPING_FILE),

        "summary": str(config.SUMMARY_FILE),

        "audit": str(config.AUDIT_FILE),

    }

    with open(
        TEMP_AUDIT_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            json_safe(global_audit),
            file,
            indent=4,
            ensure_ascii=False
        )

    # --------------------------------------------------------
    # ATOMIC REPLACEMENT AFTER SUCCESS
    # --------------------------------------------------------

    os.replace(
        TEMP_ALIGNED_FILE,
        config.ALIGNED_DATA_FILE
    )

    os.replace(
        TEMP_MAPPING_FILE,
        config.CALENDAR_MAPPING_FILE
    )

    os.replace(
        TEMP_SUMMARY_FILE,
        config.SUMMARY_FILE
    )

    os.replace(
        TEMP_AUDIT_FILE,
        config.AUDIT_FILE
    )

    # ========================================================
    # FINAL REPORT
    # ========================================================

    print("\n" + "=" * 75)
    print("FRED TEMPORAL ALIGNMENT COMPLETED")
    print("=" * 75)

    print("Status:", global_audit["status"])

    print("Successful series:", global_audit["successful_series"])

    print("Failed series:", global_audit["failed_series"])

    print(
        "Total input rows:",
        f"{global_audit['total_input_rows']:,}"
    )

    print(
        "Total output rows:",
        f"{global_audit['total_output_rows']:,}"
    )

    print(
        "Aligned rows:",
        f"{global_audit['total_aligned_rows']:,}"
    )

    print(
        "Pending rows:",
        f"{global_audit['total_pending_rows']:,}"
    )

    print(
        "Missing values:",
        f"{global_audit['total_missing_values']:,}"
    )

    print(
        "Alignment percentage:",
        f"{global_audit['alignment_percentage']:.4f}%"
    )

    print("\nOUTPUT FILES:")

    for name, path in global_audit["output_files"].items():
        print(f"{name}: {path}")

    print("\nPipeline execution: SUCCESS")


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    run_pipeline()