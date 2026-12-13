from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


# ============================================================
# CONFIG IMPORT
# ============================================================

try:
    from .config import (
        PROJECT_ROOT,
        FRED_API_KEY,
        TARGET_SERIES,
        OBSERVATION_START,
        OBSERVATION_END,
        REALTIME_START,
        REALTIME_END,
        OUTPUT_TYPE,
        FRED_VINTAGE_DIR,
        INDIVIDUAL_DIR,
        SUMMARY_DIR,
        AUDIT_DIR,
        HISTORICAL_VINTAGE_FILE,
        EXPORT_INDIVIDUAL_FILES,
        EXPORT_WIDE_FILES,
        RUN_ALL_SERIES,
        SELECTED_SERIES,
    )

except ImportError:
    from config import (
        PROJECT_ROOT,
        FRED_API_KEY,
        TARGET_SERIES,
        OBSERVATION_START,
        OBSERVATION_END,
        REALTIME_START,
        REALTIME_END,
        OUTPUT_TYPE,
        FRED_VINTAGE_DIR,
        INDIVIDUAL_DIR,
        SUMMARY_DIR,
        AUDIT_DIR,
        HISTORICAL_VINTAGE_FILE,
        EXPORT_INDIVIDUAL_FILES,
        EXPORT_WIDE_FILES,
        RUN_ALL_SERIES,
        SELECTED_SERIES,
    )


# ============================================================
# CONSTANTS
# ============================================================

FRED_API_URL = (
    "https://api.stlouisfed.org/fred/series/observations"
)

API_LIMIT = 100000
REQUEST_TIMEOUT = 120

SUMMARY_FILE = (
    SUMMARY_DIR / "fred_historical_vintage_summary.csv"
)

AUDIT_FILE = (
    AUDIT_DIR / "fred_vintage_extraction_audit.json"
)

LONG_COLUMNS = [
    "series_id",
    "observation_date",
    "vintage_date",
    "value",
]


# ============================================================
# DIRECTORY SETUP
# ============================================================

def create_output_directories():

    directories = [
        FRED_VINTAGE_DIR,
        INDIVIDUAL_DIR,
        SUMMARY_DIR,
        AUDIT_DIR,
    ]

    for directory in directories:
        directory.mkdir(
            parents=True,
            exist_ok=True,
        )


# ============================================================
# SERIES SELECTION
# ============================================================

def get_selected_series():

    if RUN_ALL_SERIES:

        selected = TARGET_SERIES.copy()

    else:

        if not SELECTED_SERIES:
            raise ValueError(
                "RUN_ALL_SERIES is False, but "
                "SELECTED_SERIES is empty."
            )

        unknown = [
            series_id
            for series_id in SELECTED_SERIES
            if series_id not in TARGET_SERIES
        ]

        if unknown:
            raise ValueError(
                f"Unknown series IDs: {unknown}"
            )

        selected = {
            series_id: TARGET_SERIES[series_id]
            for series_id in SELECTED_SERIES
        }

    if not selected:
        raise ValueError("No FRED series selected.")

    return selected


# ============================================================
# HTTP SESSION
# ============================================================

def create_session():

    retry_strategy = Retry(
        total=5,
        connect=5,
        read=5,
        backoff_factor=2,
        status_forcelist=[
            429,
            500,
            502,
            503,
            504,
        ],
        allowed_methods=["GET"],
    )

    adapter = HTTPAdapter(
        max_retries=retry_strategy
    )

    session = requests.Session()

    session.mount(
        "https://",
        adapter,
    )

    session.mount(
        "http://",
        adapter,
    )

    return session


# ============================================================
# VINTAGE DATE PARSER
# ============================================================

def parse_vintage_date(column_name):

    """
    Supports column formats such as:

    20220112
    2022-01-12
    CPIAUCSL_20220112
    CPIAUCSL_2022-01-12
    """

    column_name = str(column_name)

    match = re.search(
        r"(\d{4}-\d{2}-\d{2}|\d{8})$",
        column_name,
    )

    if match is None:
        return None

    date_string = match.group(1)

    try:

        if "-" in date_string:
            return pd.to_datetime(
                date_string,
                format="%Y-%m-%d",
                errors="raise",
            )

        return pd.to_datetime(
            date_string,
            format="%Y%m%d",
            errors="raise",
        )

    except ValueError:
        return None


# ============================================================
# API REQUEST
# ============================================================

def request_fred_vintage(
    session,
    series_id,
):

    params = {
        "series_id": series_id,
        "api_key": FRED_API_KEY,
        "file_type": "json",
        "observation_start": OBSERVATION_START,
        "observation_end": OBSERVATION_END,
        "realtime_start": REALTIME_START,
        "realtime_end": REALTIME_END,
        "output_type": OUTPUT_TYPE,
        "limit": API_LIMIT,
        "offset": 0,
        "sort_order": "asc",
    }

    response = session.get(
        FRED_API_URL,
        params=params,
        timeout=REQUEST_TIMEOUT,
    )

    response.raise_for_status()

    payload = response.json()

    if "error_code" in payload:
        raise RuntimeError(
            payload.get("error_message", "FRED API error")
        )

    observations = payload.get(
        "observations",
        [],
    )

    if not isinstance(observations, list):
        raise ValueError(
            "Unexpected FRED API response format."
        )

    return payload, observations


# ============================================================
# WIDE TO LONG CONVERSION
# ============================================================

def convert_wide_to_long(
    raw_observations,
    series_id,
):

    if not raw_observations:
        raise ValueError(
            f"No observations returned for {series_id}."
        )

    wide_df = pd.DataFrame(
        raw_observations
    )

    # --------------------------------------------------------
    # Identify observation date column
    # --------------------------------------------------------

    possible_date_columns = [
        "date",
        "observation_date",
    ]

    observation_column = next(
        (
            column
            for column in possible_date_columns
            if column in wide_df.columns
        ),
        None,
    )

    if observation_column is None:
        raise ValueError(
            f"Observation date column not found "
            f"for {series_id}."
        )

    # --------------------------------------------------------
    # Identify vintage columns
    # --------------------------------------------------------

    vintage_columns = []

    vintage_dates = {}

    excluded_columns = {
        "date",
        "observation_date",
        "realtime_start",
        "realtime_end",
        "value",
    }

    for column in wide_df.columns:

        if column in excluded_columns:
            continue

        vintage_date = parse_vintage_date(column)

        if vintage_date is not None:

            vintage_columns.append(column)

            vintage_dates[column] = vintage_date

    if not vintage_columns:
        raise ValueError(
            f"No vintage columns identified for {series_id}. "
            f"Returned columns: {list(wide_df.columns[:20])}"
        )

    # --------------------------------------------------------
    # Check duplicate vintage dates
    # --------------------------------------------------------

    parsed_dates = list(
        vintage_dates.values()
    )

    if len(parsed_dates) != len(set(parsed_dates)):
        raise ValueError(
            f"Duplicate vintage date columns found "
            f"for {series_id}."
        )

    # --------------------------------------------------------
    # Convert observation dates
    # --------------------------------------------------------

    wide_df[observation_column] = pd.to_datetime(
        wide_df[observation_column],
        errors="coerce",
    )

    if wide_df[observation_column].isna().any():
        raise ValueError(
            f"Invalid observation dates found "
            f"for {series_id}."
        )

    # --------------------------------------------------------
    # Convert Wide to Long
    # --------------------------------------------------------

    long_df = wide_df.melt(
        id_vars=[observation_column],
        value_vars=vintage_columns,
        var_name="vintage_column",
        value_name="value",
    )

    long_df = long_df.rename(
        columns={
            observation_column: "observation_date"
        }
    )

    long_df["vintage_date"] = (
        long_df["vintage_column"]
        .map(vintage_dates)
    )

    # --------------------------------------------------------
    # Numeric conversion
    # --------------------------------------------------------

    long_df["value"] = (
        long_df["value"]
        .replace(
            {
                ".": np.nan,
                "": np.nan,
            }
        )
    )

    long_df["value"] = pd.to_numeric(
        long_df["value"],
        errors="coerce",
    )

    long_df["series_id"] = series_id

    # --------------------------------------------------------
    # Final column selection
    # --------------------------------------------------------

    long_df = long_df[
        LONG_COLUMNS
    ]

    long_df = long_df.sort_values(
        [
            "observation_date",
            "vintage_date",
        ]
    ).reset_index(
        drop=True
    )

    return long_df, wide_df, vintage_columns


# ============================================================
# SERIES EXTRACTION
# ============================================================

def extract_one_series(
    session,
    series_id,
    series_name,
):

    print("\n" + "=" * 70)
    print(f"EXTRACTING: {series_id}")
    print(series_name)
    print("=" * 70)

    result = {
        "series_id": series_id,
        "series_name": series_name,
        "status": "FAILED",
        "error": None,
    }

    try:

        payload, raw_observations = request_fred_vintage(
            session,
            series_id,
        )

        long_df, wide_df, vintage_columns = (
            convert_wide_to_long(
                raw_observations,
                series_id,
            )
        )

        # ----------------------------------------------------
        # Structural extraction statistics
        # ----------------------------------------------------

        observation_count = (
            long_df["observation_date"].nunique()
        )

        vintage_count = (
            long_df["vintage_date"].nunique()
        )

        expected_records = (
            observation_count * vintage_count
        )

        actual_records = len(long_df)

        duplicate_pairs = int(
            long_df.duplicated(
                [
                    "observation_date",
                    "vintage_date",
                ]
            ).sum()
        )

        missing_values = int(
            long_df["value"].isna().sum()
        )

        # ----------------------------------------------------
        # Basic extraction validation
        # ----------------------------------------------------

        if actual_records != expected_records:
            raise ValueError(
                f"Unexpected matrix size. "
                f"Expected {expected_records}, "
                f"received {actual_records}."
            )

        if duplicate_pairs > 0:
            raise ValueError(
                f"Duplicate observation/vintage pairs: "
                f"{duplicate_pairs}"
            )

        if long_df["vintage_date"].isna().any():
            raise ValueError(
                "Missing vintage dates detected."
            )

        # ----------------------------------------------------
        # Individual Long CSV
        # ----------------------------------------------------

        if EXPORT_INDIVIDUAL_FILES:

            individual_file = (
                INDIVIDUAL_DIR
                / f"{series_id}.csv"
            )

            long_df.to_csv(
                individual_file,
                index=False,
                date_format="%Y-%m-%d",
            )

        # ----------------------------------------------------
        # Optional Wide CSV
        # ----------------------------------------------------

        if EXPORT_WIDE_FILES:

            wide_file = (
                INDIVIDUAL_DIR
                / f"{series_id}_wide.csv"
            )

            wide_df.to_csv(
                wide_file,
                index=False,
            )

        # ----------------------------------------------------
        # Result metadata
        # ----------------------------------------------------

        result.update(
            {
                "status": "SUCCESS",
                "api_count": payload.get("count"),
                "returned_rows": len(raw_observations),
                "observation_count": observation_count,
                "vintage_count": vintage_count,
                "long_records": actual_records,
                "expected_records": expected_records,
                "missing_values": missing_values,
                "non_missing_values": (
                    actual_records - missing_values
                ),
                "duplicate_pairs": duplicate_pairs,
                "first_observation_date": (
                    long_df["observation_date"]
                    .min()
                    .strftime("%Y-%m-%d")
                ),
                "last_observation_date": (
                    long_df["observation_date"]
                    .max()
                    .strftime("%Y-%m-%d")
                ),
                "first_vintage_date": (
                    long_df["vintage_date"]
                    .min()
                    .strftime("%Y-%m-%d")
                ),
                "last_vintage_date": (
                    long_df["vintage_date"]
                    .max()
                    .strftime("%Y-%m-%d")
                ),
            }
        )

        print(
            f"Observations: {observation_count:,}"
        )

        print(
            f"Vintage dates: {vintage_count:,}"
        )

        print(
            f"Long records: {actual_records:,}"
        )

        print(
            f"Missing values: {missing_values:,}"
        )

        print(
            f"Duplicate pairs: {duplicate_pairs:,}"
        )

        print("Status: SUCCESS")

        return long_df, result

    except Exception as error:

        result["error"] = str(error)

        print(
            f"Status: FAILED"
        )

        print(
            f"Error: {error}"
        )

        return None, result


# ============================================================
# SUMMARY BUILDER
# ============================================================

def build_summary(results):

    summary_rows = []

    for result in results:

        summary_rows.append(
            {
                "series_id": result["series_id"],
                "series_name": result["series_name"],
                "status": result["status"],
                "api_count": result.get("api_count"),
                "returned_rows": result.get("returned_rows"),
                "observation_count": result.get("observation_count"),
                "vintage_count": result.get("vintage_count"),
                "long_records": result.get("long_records"),
                "missing_values": result.get("missing_values"),
                "non_missing_values": result.get("non_missing_values"),
                "duplicate_pairs": result.get("duplicate_pairs"),
                "first_observation_date": result.get("first_observation_date"),
                "last_observation_date": result.get("last_observation_date"),
                "first_vintage_date": result.get("first_vintage_date"),
                "last_vintage_date": result.get("last_vintage_date"),
                "error": result.get("error"),
            }
        )

    return pd.DataFrame(
        summary_rows
    )


# ============================================================
# MAIN PIPELINE
# ============================================================

def run_extraction():

    print("\n")
    print("=" * 70)
    print("FRED HISTORICAL VINTAGE EXTRACTION PIPELINE")
    print("=" * 70)

    print(
        f"Project root: {PROJECT_ROOT}"
    )

    print(
        f"Observation period: "
        f"{OBSERVATION_START} to {OBSERVATION_END}"
    )

    print(
        f"Vintage period: "
        f"{REALTIME_START} to {REALTIME_END}"
    )

    create_output_directories()

    selected_series = get_selected_series()

    print(
        f"\nSelected series: {len(selected_series)}"
    )

    print(
        f"Individual exports: {EXPORT_INDIVIDUAL_FILES}"
    )

    print(
        f"Wide exports: {EXPORT_WIDE_FILES}"
    )

    session = create_session()

    all_long_data = []

    results = []

    # --------------------------------------------------------
    # Extract each series independently
    # --------------------------------------------------------

    for series_id, series_name in selected_series.items():

        long_df, result = extract_one_series(
            session=session,
            series_id=series_id,
            series_name=series_name,
        )

        results.append(result)

        if long_df is not None:
            all_long_data.append(long_df)

    session.close()

    # --------------------------------------------------------
    # Combine successful series
    # --------------------------------------------------------

    if all_long_data:

        combined_df = pd.concat(
            all_long_data,
            ignore_index=True,
        )

        combined_df = combined_df[
            LONG_COLUMNS
        ]

        combined_df = combined_df.sort_values(
            [
                "series_id",
                "observation_date",
                "vintage_date",
            ]
        ).reset_index(
            drop=True
        )

        combined_df.to_csv(
            HISTORICAL_VINTAGE_FILE,
            index=False,
            date_format="%Y-%m-%d",
        )

    else:

        combined_df = pd.DataFrame(
            columns=LONG_COLUMNS
        )

    # --------------------------------------------------------
    # Summary CSV
    # --------------------------------------------------------

    summary_df = build_summary(
        results
    )

    summary_df.to_csv(
        SUMMARY_FILE,
        index=False,
    )

    # --------------------------------------------------------
    # Overall status
    # --------------------------------------------------------

    successful = sum(
        result["status"] == "SUCCESS"
        for result in results
    )

    failed = sum(
        result["status"] == "FAILED"
        for result in results
    )

    if failed == 0:
        overall_status = "SUCCESS"

    elif successful > 0:
        overall_status = "PARTIAL_SUCCESS"

    else:
        overall_status = "FAILED"

    # --------------------------------------------------------
    # JSON Audit
    # --------------------------------------------------------

    audit = {
        "pipeline": "FRED Historical Vintage Extraction",
        "pipeline_version": "1.0",
        "execution_timestamp_utc": (
            datetime.now(timezone.utc).isoformat()
        ),
        "overall_status": overall_status,
        "configuration": {
            "observation_start": OBSERVATION_START,
            "observation_end": OBSERVATION_END,
            "realtime_start": REALTIME_START,
            "realtime_end": REALTIME_END,
            "output_type": OUTPUT_TYPE,
            "run_all_series": RUN_ALL_SERIES,
            "export_individual_files": EXPORT_INDIVIDUAL_FILES,
            "export_wide_files": EXPORT_WIDE_FILES,
        },
        "statistics": {
            "total_series": len(selected_series),
            "successful_series": successful,
            "failed_series": failed,
            "total_long_records": len(combined_df),
            "total_missing_values": int(
                combined_df["value"].isna().sum()
            ),
            "total_non_missing_values": int(
                combined_df["value"].notna().sum()
            ),
        },
        "output_files": {
            "combined_long": str(
                HISTORICAL_VINTAGE_FILE
            ),
            "summary_csv": str(
                SUMMARY_FILE
            ),
            "individual_directory": str(
                INDIVIDUAL_DIR
            ),
        },
        "series": {
            result["series_id"]: result
            for result in results
        },
    }

    with open(
        AUDIT_FILE,
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            audit,
            file,
            indent=4,
            ensure_ascii=False,
            allow_nan=False,
            default=str,
        )

    # --------------------------------------------------------
    # Final report
    # --------------------------------------------------------

    print("\n")
    print("=" * 70)
    print("FRED VINTAGE EXTRACTION SUMMARY")
    print("=" * 70)

    print(
        f"Overall status: {overall_status}"
    )

    print(
        f"Total series: {len(selected_series)}"
    )

    print(
        f"Successful: {successful}"
    )

    print(
        f"Failed: {failed}"
    )

    print(
        f"Combined long records: {len(combined_df):,}"
    )

    print(
        f"Missing values: "
        f"{combined_df['value'].isna().sum():,}"
    )

    print("\nOutput files:")

    print(
        f"Combined: {HISTORICAL_VINTAGE_FILE}"
    )

    print(
        f"Summary: {SUMMARY_FILE}"
    )

    print(
        f"Audit: {AUDIT_FILE}"
    )

    print("\nPer-series status:")

    print(
        summary_df[
            [
                "series_id",
                "status",
                "observation_count",
                "vintage_count",
                "long_records",
            ]
        ].to_string(index=False)
    )

    print("\nExtraction pipeline finished.")

    return {
        "combined_df": combined_df,
        "summary_df": summary_df,
        "audit": audit,
    }


# ============================================================
# SCRIPT ENTRY POINT
# ============================================================

if __name__ == "__main__":

    run_extraction()