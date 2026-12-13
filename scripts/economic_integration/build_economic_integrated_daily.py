from pathlib import Path
from datetime import datetime, timezone
import argparse
import hashlib
import json
import sys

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
# 2. CONFIGURATION
# ============================================================

STAGE_NAME = "07.3 - Daily Economic Data Integration"

INPUT_PATHS = {
    "trading_calendar": (
        PROJECT_ROOT
        / "data/processed/market/trading_calendar.csv"
    ),
    "fred_snapshot": (
        PROJECT_ROOT
        / "data/processed/economic/integration/fred_snapshot/"
        / "fred_daily_economic_snapshot.csv"
    ),
    "treasury_aligned": (
        PROJECT_ROOT
        / "data/processed/economic/treasury_aligned_features.csv"
    ),
}

OUTPUT_DIR = (
    PROJECT_ROOT
    / "data/processed/economic/integration/daily_integration"
)

AUDIT_DIR = OUTPUT_DIR / "audits"

OUTPUT_CSV = OUTPUT_DIR / "economic_integrated_daily.csv"
OUTPUT_AUDIT = AUDIT_DIR / "economic_integration_audit.json"


FRED_SERIES = [
    "DFF",
    "CPIAUCSL",
    "CPILFESL",
    "UNRATE",
    "PAYEMS",
    "DGS10",
    "DGS2",
    "DGS3MO",
    "VIXCLS",
    "INDPRO",
    "UMCSENT",
    "M2SL",
    "USREC",
    "NFCI",
    "BAMLH0A0HYM2",
]


FRED_FIELDS = [
    "value",
    "observation_date",
    "vintage_date",
    "First_Numeric_Vintage_Date",
    "Available_From_Date",
    "Calendar_Days_Since_Observation",
    "Calendar_Days_Since_Availability",
    "Is_Revised_Vintage",
    "Snapshot_Status",
    "Predictive_Eligibility",
]


FRED_OUTPUT_SUFFIXES = {
    "value": "Value",
    "observation_date": "Observation_Date",
    "vintage_date": "Vintage_Date",
    "First_Numeric_Vintage_Date": "First_Numeric_Vintage_Date",
    "Available_From_Date": "Available_From_Date",
    "Calendar_Days_Since_Observation": (
        "Calendar_Days_Since_Observation"
    ),
    "Calendar_Days_Since_Availability": (
        "Calendar_Days_Since_Availability"
    ),
    "Is_Revised_Vintage": "Is_Revised_Vintage",
    "Snapshot_Status": "Snapshot_Status",
    "Predictive_Eligibility": "Predictive_Eligibility",
}


TREASURY_FEATURES = [
    "TGA_Closing_Balance",
    "Total_Deposits",
    "Total_Withdrawals",
    "Net_TGA_Flow",
    "TGA_Daily_Change",
    "TGA_Pct_Change",
    "TGA_Change_5D",
    "TGA_Change_20D",
    "TGA_Change_5D_Pct",
    "TGA_Change_20D_Pct",
    "Net_TGA_Flow_5D",
    "Net_TGA_Flow_20D",
    "Deposits_5D",
    "Withdrawals_5D",
    "Deposits_20D",
    "Withdrawals_20D",
]


TREASURY_SOURCE_METADATA = [
    "Publication_Date",
    "Following_Business_Day",
    "Available_From_Date",
    "Available_Session_Index",
]


TREASURY_OUTPUT_METADATA = [
    "TREASURY_Publication_Date",
    "TREASURY_Following_Business_Day",
    "TREASURY_Available_From_Date",
    "TREASURY_Calendar_Days_Since_Availability",
    "TREASURY_Trading_Sessions_Since_Availability",
]


# ============================================================
# 3. HELPERS
# ============================================================

def log(message):
    print(message, flush=True)


def require_columns(df, required, label):
    missing = sorted(set(required) - set(df.columns))

    if missing:
        raise ValueError(
            f"{label}: missing required columns: {missing}"
        )


def sha256_file(path, chunk_size=1024 * 1024):
    digest = hashlib.sha256()

    with open(path, "rb") as file:
        while True:
            chunk = file.read(chunk_size)

            if not chunk:
                break

            digest.update(chunk)

    return digest.hexdigest()


def parse_date_column(df, column, label):
    parsed = pd.to_datetime(
        df[column],
        format="%Y-%m-%d",
        errors="coerce",
    )

    invalid = parsed.isna() & df[column].notna()

    if invalid.any():
        examples = df.loc[invalid, column].head(10).tolist()

        raise ValueError(
            f"{label}.{column}: invalid dates found: {examples}"
        )

    return parsed


def json_safe(value):
    if isinstance(value, dict):
        return {
            str(k): json_safe(v)
            for k, v in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [json_safe(v) for v in value]

    if isinstance(value, (np.integer,)):
        return int(value)

    if isinstance(value, (np.floating,)):
        return None if np.isnan(value) else float(value)

    if isinstance(value, (np.bool_,)):
        return bool(value)

    if isinstance(value, (pd.Timestamp, datetime)):
        return value.isoformat()

    if pd.isna(value):
        return None

    return value


def write_json_atomic(data, path):
    temporary_path = path.with_suffix(".tmp")

    with open(temporary_path, "w", encoding="utf-8") as file:
        json.dump(
            json_safe(data),
            file,
            indent=4,
            ensure_ascii=False,
        )

    temporary_path.replace(path)


def write_csv_atomic(df, path):
    temporary_path = path.with_suffix(".tmp")

    df.to_csv(
        temporary_path,
        index=False,
        date_format="%Y-%m-%d",
    )

    temporary_path.replace(path)


# ============================================================
# 4. LOAD INPUTS
# ============================================================

def load_inputs():

    log("\n" + "=" * 80)
    log("LOADING INPUT DATA")
    log("=" * 80)

    for name, path in INPUT_PATHS.items():

        if not path.exists():
            raise FileNotFoundError(
                f"Required input not found: {path}"
            )

        log(f"{name}: {path}")

    calendar = pd.read_csv(
        INPUT_PATHS["trading_calendar"],
        low_memory=False,
    )

    fred = pd.read_csv(
        INPUT_PATHS["fred_snapshot"],
        low_memory=False,
    )

    treasury = pd.read_csv(
        INPUT_PATHS["treasury_aligned"],
        low_memory=False,
    )

    return calendar, fred, treasury


# ============================================================
# 5. VALIDATE TRADING CALENDAR
# ============================================================

def validate_calendar(calendar):

    log("\n" + "=" * 80)
    log("TRADING CALENDAR VALIDATION")
    log("=" * 80)

    required = [
        "Date",
        "Trading_Session_Index",
    ]

    require_columns(calendar, required, "Trading Calendar")

    calendar = calendar.copy()

    calendar["Date"] = parse_date_column(
        calendar,
        "Date",
        "Trading Calendar",
    )

    if calendar["Date"].isna().any():
        raise ValueError("Trading Calendar contains missing dates.")

    if calendar["Date"].duplicated().any():
        raise ValueError("Trading Calendar contains duplicate dates.")

    if calendar["Trading_Session_Index"].isna().any():
        raise ValueError("Trading Session Index contains missing values.")

    calendar = calendar.sort_values("Date").reset_index(drop=True)

    expected_index = np.arange(len(calendar))

    if not np.array_equal(
        calendar["Trading_Session_Index"].to_numpy(),
        expected_index,
    ):
        raise ValueError(
            "Trading_Session_Index is not a continuous zero-based index."
        )

    if not calendar["Date"].is_monotonic_increasing:
        raise ValueError("Calendar dates are not sorted.")

    log(f"Calendar sessions: {len(calendar):,}")
    log(f"First session: {calendar['Date'].min().date()}")
    log(f"Last session: {calendar['Date'].max().date()}")

    return calendar


# ============================================================
# 6. VALIDATE AND TRANSFORM FRED SNAPSHOT
# ============================================================

def build_fred_wide(fred, calendar):

    log("\n" + "=" * 80)
    log("FRED SNAPSHOT VALIDATION AND PIVOT")
    log("=" * 80)

    required = [
        "Date",
        "Trading_Session_Index",
        "series_id",
        *FRED_FIELDS,
    ]

    require_columns(fred, required, "FRED Snapshot")

    fred = fred.copy()

    fred["Date"] = parse_date_column(
        fred,
        "Date",
        "FRED Snapshot",
    )

    date_fields = [
        "observation_date",
        "vintage_date",
        "First_Numeric_Vintage_Date",
        "Available_From_Date",
    ]

    for col in date_fields:
        fred[col] = parse_date_column(
            fred,
            col,
            "FRED Snapshot",
        )

    if fred["Date"].isna().any():
        raise ValueError("FRED Snapshot contains missing Date values.")

    if fred["series_id"].isna().any():
        raise ValueError("FRED Snapshot contains missing series_id values.")

    actual_series = set(fred["series_id"].unique())
    expected_series = set(FRED_SERIES)

    if actual_series != expected_series:
        raise ValueError(
            "FRED series mismatch. "
            f"Missing: {sorted(expected_series - actual_series)}; "
            f"Unexpected: {sorted(actual_series - expected_series)}"
        )

    duplicate_keys = fred.duplicated(
        ["Date", "series_id"],
        keep=False,
    )

    if duplicate_keys.any():
        raise ValueError(
            "FRED Snapshot contains duplicate (Date, series_id) keys."
        )

    expected_rows = len(calendar) * len(FRED_SERIES)

    if len(fred) != expected_rows:
        raise ValueError(
            f"Unexpected FRED row count: {len(fred):,}; "
            f"expected {expected_rows:,}."
        )

    # Verify complete calendar coverage.
    calendar_dates = set(calendar["Date"])
    fred_dates = set(fred["Date"])

    if fred_dates != calendar_dates:
        raise ValueError(
            "FRED dates do not match the Trading Calendar."
        )

    # Verify the session index against the reference calendar.
    index_map = calendar.set_index("Date")["Trading_Session_Index"]

    expected_indices = fred["Date"].map(index_map)

    if not np.array_equal(
        fred["Trading_Session_Index"].to_numpy(),
        expected_indices.to_numpy(),
    ):
        raise ValueError(
            "FRED Trading_Session_Index does not match the calendar."
        )

    # Check temporal consistency for available values.
    available = fred["value"].notna()

    temporal_fields = [
        "observation_date",
        "vintage_date",
        "First_Numeric_Vintage_Date",
        "Available_From_Date",
    ]

    if fred.loc[available, temporal_fields].isna().any().any():
        raise ValueError(
            "Numeric FRED records contain missing temporal metadata."
        )

    if (
        fred.loc[available, "observation_date"]
        > fred.loc[available, "Date"]
    ).any():
        raise ValueError(
            "FRED observation date occurs after its snapshot date."
        )

    if (
        fred.loc[available, "vintage_date"]
        > fred.loc[available, "Date"]
    ).any():
        raise ValueError(
            "FRED vintage date occurs after its snapshot date."
        )

    if (
        fred.loc[available, "Available_From_Date"]
        > fred.loc[available, "Date"]
    ).any():
        raise ValueError(
            "FRED availability date occurs after its snapshot date."
        )

    # Validate revised-vintage flags.
    if fred["Is_Revised_Vintage"].isna().any():
        raise ValueError(
            "FRED Is_Revised_Vintage contains missing values."
        )

    # Build deterministic wide output.
    wide_parts = []

    for series_id in FRED_SERIES:

        subset = fred.loc[
            fred["series_id"].eq(series_id),
            ["Date", *FRED_FIELDS],
        ].copy()

        subset = subset.set_index("Date")

        renamed = {}

        for source_field, output_suffix in FRED_OUTPUT_SUFFIXES.items():
            renamed[source_field] = (
                f"FRED_{series_id}_{output_suffix}"
            )

        subset = subset.rename(columns=renamed)

        wide_parts.append(subset)

    fred_wide = pd.concat(wide_parts, axis=1)

    fred_wide = (
        fred_wide
        .reindex(calendar["Date"])
        .reset_index()
    )

    if len(fred_wide) != len(calendar):
        raise ValueError("FRED Wide row count does not match calendar.")

    if fred_wide["Date"].duplicated().any():
        raise ValueError("FRED Wide contains duplicate dates.")

    # Preserve original per-series status counts for the audit.
    per_series = {}

    for series_id in FRED_SERIES:

        subset = fred.loc[fred["series_id"].eq(series_id)]

        per_series[series_id] = {
            "rows": len(subset),
            "numeric_values": int(subset["value"].notna().sum()),
            "missing_values": int(subset["value"].isna().sum()),
            "snapshot_status": (
                subset["Snapshot_Status"]
                .value_counts(dropna=False)
                .to_dict()
            ),
            "predictive_eligibility": (
                subset["Predictive_Eligibility"]
                .value_counts(dropna=False)
                .to_dict()
            ),
        }

    log(f"FRED source rows: {len(fred):,}")
    log(f"FRED wide rows: {len(fred_wide):,}")
    log(f"FRED series: {len(FRED_SERIES)}")
    log(f"FRED wide columns: {len(fred_wide.columns) - 1}")

    return fred_wide, fred, per_series


# ============================================================
# 7. VALIDATE AND PREPARE TREASURY DATA
# ============================================================

def prepare_treasury(treasury, calendar):

    log("\n" + "=" * 80)
    log("TREASURY VALIDATION AND PREPARATION")
    log("=" * 80)

    required = [
        *TREASURY_FEATURES,
        *TREASURY_SOURCE_METADATA,
    ]

    require_columns(treasury, required, "Treasury Aligned Features")

    treasury = treasury.copy()

    date_columns = [
        "Publication_Date",
        "Following_Business_Day",
        "Available_From_Date",
    ]

    for col in date_columns:
        treasury[col] = parse_date_column(
            treasury,
            col,
            "Treasury",
        )

    if treasury["Publication_Date"].isna().any():
        raise ValueError(
            "Treasury Publication_Date contains missing values."
        )

    if treasury["Publication_Date"].duplicated().any():
        raise ValueError(
            "Treasury contains duplicate Publication_Date values."
        )

    # Separate calendar-boundary records.
    pending_mask = (
        treasury["Available_From_Date"].isna()
        | treasury["Available_Session_Index"].isna()
    )

    pending = treasury.loc[pending_mask].copy()
    mapped = treasury.loc[~pending_mask].copy()

    # Every mapped row must have both availability fields.
    if mapped[
        ["Available_From_Date", "Available_Session_Index"]
    ].isna().any().any():
        raise ValueError(
            "Treasury mapped records contain incomplete availability fields."
        )

    # Availability dates must exist in the reference calendar.
    calendar_index = calendar.set_index("Date")[
        "Trading_Session_Index"
    ]

    expected_session_index = mapped[
        "Available_From_Date"
    ].map(calendar_index)

    if expected_session_index.isna().any():
        raise ValueError(
            "Treasury contains availability dates outside the calendar."
        )

    if not np.array_equal(
        mapped["Available_Session_Index"].astype(int).to_numpy(),
        expected_session_index.astype(int).to_numpy(),
    ):
        raise ValueError(
            "Treasury Available_Session_Index does not match calendar."
        )

    if (
        mapped["Following_Business_Day"]
        >= mapped["Available_From_Date"]
    ).any():
        # Availability must be strictly after the following business day.
        raise ValueError(
            "Treasury availability is not strictly after "
            "Following_Business_Day."
        )

    # Detect duplicate availability groups.
    duplicate_mask = mapped.duplicated(
        "Available_From_Date",
        keep=False,
    )

    duplicate_rows = mapped.loc[duplicate_mask].copy()

    duplicate_group_count = int(
        duplicate_rows["Available_From_Date"].nunique()
    )

    duplicate_row_count = len(duplicate_rows)

    # Resolve same-availability records by latest publication date.
    # If Publication_Date also ties, stop rather than choose arbitrarily.
    duplicate_publication = mapped.duplicated(
        ["Available_From_Date", "Publication_Date"],
        keep=False,
    )

    if duplicate_publication.any():
        raise ValueError(
            "Treasury has tied Publication_Date values within "
            "the same Available_From_Date."
        )

    mapped = (
        mapped
        .sort_values(
            ["Available_From_Date", "Publication_Date"]
        )
        .drop_duplicates(
            subset=["Available_From_Date"],
            keep="last",
        )
        .copy()
    )

    # Ensure one record per availability date after resolution.
    if mapped["Available_From_Date"].duplicated().any():
        raise ValueError(
            "Treasury availability dates remain duplicated."
        )

    mapped = mapped.sort_values(
        "Available_From_Date"
    ).reset_index(drop=True)

    # Rename Treasury features.
    feature_rename = {
        col: f"TREASURY_{col}"
        for col in TREASURY_FEATURES
    }

    mapped = mapped.rename(columns=feature_rename)

    # Preserve timing metadata.
    mapped = mapped.rename(
        columns={
            "Publication_Date": "TREASURY_Publication_Date",
            "Following_Business_Day": (
                "TREASURY_Following_Business_Day"
            ),
            "Available_From_Date": (
                "TREASURY_Available_From_Date"
            ),
        }
    )

    mapped = mapped[
        [
            "TREASURY_Available_From_Date",
            "Available_Session_Index",
            "TREASURY_Publication_Date",
            "TREASURY_Following_Business_Day",
            "TREASURY_Available_From_Date",
            *[f"TREASURY_{col}" for col in TREASURY_FEATURES],
        ]
    ]

    # Remove duplicated column selection.
    mapped = mapped.loc[:, ~mapped.columns.duplicated()].copy()

    log(f"Treasury source rows: {len(treasury):,}")
    log(f"Treasury mapped rows: {len(treasury) - len(pending):,}")
    log(f"Treasury pending rows: {len(pending):,}")
    log(f"Duplicate availability groups: {duplicate_group_count}")
    log(f"Duplicate availability rows: {duplicate_row_count}")
    log(f"Treasury records after resolution: {len(mapped):,}")

    duplicate_details = (
        duplicate_rows[
            [
                "Publication_Date",
                "Following_Business_Day",
                "Available_From_Date",
            ]
        ]
        .sort_values(
            ["Available_From_Date", "Publication_Date"]
        )
        .to_dict("records")
    )

    pending_details = (
        pending[
            [
                "Publication_Date",
                "Following_Business_Day",
                "Available_From_Date",
            ]
        ]
        .to_dict("records")
    )

    treasury_audit = {
        "source_rows": len(treasury),
        "mapped_source_rows": len(treasury) - len(pending),
        "pending_rows": len(pending),
        "duplicate_availability_groups": duplicate_group_count,
        "duplicate_availability_rows": duplicate_row_count,
        "records_after_duplicate_resolution": len(mapped),
        "duplicate_resolution_rule": (
            "Latest Publication_Date retained for each "
            "Available_From_Date."
        ),
        "duplicate_details": duplicate_details,
        "pending_records": pending_details,
    }

    return mapped, treasury_audit


# ============================================================
# 8. TREASURY BACKWARD AS-OF JOIN
# ============================================================

def merge_treasury_asof(calendar, treasury):

    log("\n" + "=" * 80)
    log("TREASURY BACKWARD AS-OF JOIN")
    log("=" * 80)

    base = calendar[
        ["Date", "Trading_Session_Index"]
    ].copy()

    right = treasury.copy()

    base = base.sort_values("Date")
    right = right.sort_values("TREASURY_Available_From_Date")

    merged = pd.merge_asof(
        base,
        right,
        left_on="Date",
        right_on="TREASURY_Available_From_Date",
        direction="backward",
        allow_exact_matches=True,
    )

    # Calculate age only where a Treasury record is available.
    matched = merged["TREASURY_Available_From_Date"].notna()

    merged[
        "TREASURY_Calendar_Days_Since_Availability"
    ] = np.nan

    merged[
        "TREASURY_Trading_Sessions_Since_Availability"
    ] = np.nan

    merged.loc[
        matched,
        "TREASURY_Calendar_Days_Since_Availability",
    ] = (
        merged.loc[matched, "Date"]
        - merged.loc[matched, "TREASURY_Available_From_Date"]
    ).dt.days

    merged.loc[
        matched,
        "TREASURY_Trading_Sessions_Since_Availability",
    ] = (
        merged.loc[matched, "Trading_Session_Index"]
        - merged.loc[matched, "Available_Session_Index"]
    )

    # Validate no future Treasury records were selected.
    future_rows = (
        merged["TREASURY_Available_From_Date"].notna()
        & (
            merged["TREASURY_Available_From_Date"]
            > merged["Date"]
        )
    )

    if future_rows.any():
        raise ValueError(
            "Treasury As-Of Join selected future availability records."
        )

    if (
        merged.loc[
            matched,
            "TREASURY_Calendar_Days_Since_Availability",
        ] < 0
    ).any():
        raise ValueError("Negative Treasury calendar age detected.")

    if (
        merged.loc[
            matched,
            "TREASURY_Trading_Sessions_Since_Availability",
        ] < 0
    ).any():
        raise ValueError("Negative Treasury session age detected.")

    # Validate exact-match session age.
    exact = (
        matched
        & (
            merged["Date"]
            == merged["TREASURY_Available_From_Date"]
        )
    )

    if not (
        merged.loc[
            exact,
            "TREASURY_Trading_Sessions_Since_Availability",
        ] == 0
    ).all():
        raise ValueError(
            "Treasury exact-match session age is not zero."
        )

    matched_count = int(matched.sum())
    unmatched_count = int((~matched).sum())

    log(f"Calendar sessions: {len(merged):,}")
    log(f"Sessions with Treasury data: {matched_count:,}")
    log(f"Sessions without Treasury data: {unmatched_count:,}")

    return merged, {
        "calendar_sessions": len(merged),
        "sessions_with_treasury": matched_count,
        "sessions_without_treasury": unmatched_count,
        "future_availability_violations": int(future_rows.sum()),
    }


# ============================================================
# 9. BUILD FINAL DATASET
# ============================================================

def build_integrated_dataset(
    calendar,
    fred_wide,
    treasury_merged,
):

    log("\n" + "=" * 80)
    log("BUILDING FINAL INTEGRATED DATASET")
    log("=" * 80)

    result = calendar[["Date"]].merge(
        fred_wide,
        on="Date",
        how="left",
        validate="one_to_one",
    )

    treasury_columns = [
        "Date",
        *[
            f"TREASURY_{col}"
            for col in TREASURY_FEATURES
        ],
        *TREASURY_OUTPUT_METADATA,
    ]

    treasury_output = treasury_merged[
        [
            "Date",
            *[
                f"TREASURY_{col}"
                for col in TREASURY_FEATURES
            ],
            "TREASURY_Publication_Date",
            "TREASURY_Following_Business_Day",
            "TREASURY_Available_From_Date",
            "TREASURY_Calendar_Days_Since_Availability",
            "TREASURY_Trading_Sessions_Since_Availability",
        ]
    ].copy()

    result = result.merge(
        treasury_output,
        on="Date",
        how="left",
        validate="one_to_one",
    )

    result = result.sort_values("Date").reset_index(drop=True)

    # Deterministic column order.
    expected_columns = ["Date"]

    for series_id in FRED_SERIES:
        for source_field in FRED_FIELDS:
            suffix = FRED_OUTPUT_SUFFIXES[source_field]
            expected_columns.append(
                f"FRED_{series_id}_{suffix}"
            )

    expected_columns.extend(
        [f"TREASURY_{col}" for col in TREASURY_FEATURES]
    )

    expected_columns.extend(TREASURY_OUTPUT_METADATA)

    if set(result.columns) != set(expected_columns):
        missing = sorted(set(expected_columns) - set(result.columns))
        unexpected = sorted(set(result.columns) - set(expected_columns))

        raise ValueError(
            f"Output column mismatch. Missing={missing}; "
            f"Unexpected={unexpected}"
        )

    result = result[expected_columns]

    expected_rows = len(calendar)
    expected_columns_count = (
        1
        + len(FRED_SERIES) * len(FRED_FIELDS)
        + len(TREASURY_FEATURES)
        + len(TREASURY_OUTPUT_METADATA)
    )

    if result.shape != (expected_rows, expected_columns_count):
        raise ValueError(
            f"Unexpected output shape: {result.shape}; "
            f"expected {(expected_rows, expected_columns_count)}."
        )

    if result["Date"].duplicated().any():
        raise ValueError("Integrated dataset contains duplicate dates.")

    if result["Date"].isna().any():
        raise ValueError("Integrated dataset contains missing dates.")

    log(f"Final rows: {len(result):,}")
    log(f"Final columns: {len(result.columns):,}")

    return result


# ============================================================
# 10. FINAL DATASET VALIDATION
# ============================================================

def validate_final_dataset(result, calendar, fred, treasury_merged):

    log("\n" + "=" * 80)
    log("FINAL DATASET VALIDATION")
    log("=" * 80)

    checks = {}

    checks["row_count_matches_calendar"] = (
        len(result) == len(calendar)
    )

    checks["unique_dates"] = (
        result["Date"].nunique() == len(result)
    )

    checks["dates_match_calendar"] = (
        result["Date"].equals(calendar["Date"])
    )

    checks["expected_column_count"] = (
        len(result.columns) == 172
    )

    checks["no_duplicate_columns"] = (
        result.columns.is_unique
    )

    checks["fred_series_count"] = (
        sum(
            col.endswith("_Value")
            for col in result.columns
            if col.startswith("FRED_")
        ) == len(FRED_SERIES)
    )

    checks["treasury_feature_count"] = (
        sum(
            col.startswith("TREASURY_")
            and col in [
                f"TREASURY_{feature}"
                for feature in TREASURY_FEATURES
            ]
            for col in result.columns
        ) == len(TREASURY_FEATURES)
    )

    checks["no_future_treasury_availability"] = (
        (
            result["TREASURY_Available_From_Date"].isna()
            | (
                result["TREASURY_Available_From_Date"]
                <= result["Date"]
            )
        ).all()
    )

    checks["no_negative_treasury_calendar_age"] = (
        (
            result[
                "TREASURY_Calendar_Days_Since_Availability"
            ].dropna() >= 0
        ).all()
    )

    checks["no_negative_treasury_session_age"] = (
        (
            result[
                "TREASURY_Trading_Sessions_Since_Availability"
            ].dropna() >= 0
        ).all()
    )

    # Verify USREC remains excluded in every session.
    usrec_eligibility = result[
        "FRED_USREC_Predictive_Eligibility"
    ]

    checks["usrec_excluded_from_predictive_eligibility"] = (
        usrec_eligibility.eq("EXCLUDED_USREC").all()
    )

    # Verify the FRED pivot preserved source numeric values.
    for series_id in FRED_SERIES:

        output_col = f"FRED_{series_id}_Value"

        source = (
            fred.loc[
                fred["series_id"].eq(series_id),
                ["Date", "value"],
            ]
            .sort_values("Date")
            .reset_index(drop=True)
        )

        output = (
            result[["Date", output_col]]
            .rename(columns={output_col: "value"})
            .sort_values("Date")
            .reset_index(drop=True)
        )

        same = (
            source["Date"].equals(output["Date"])
            and np.allclose(
                source["value"].to_numpy(dtype=float),
                output["value"].to_numpy(dtype=float),
                equal_nan=True,
                rtol=0,
                atol=0,
            )
        )

        checks[f"fred_values_preserved_{series_id}"] = bool(same)

    # Verify Treasury feature values against the selected as-of rows.
    for feature in TREASURY_FEATURES:

        col = f"TREASURY_{feature}"

        source = treasury_merged[col].to_numpy(dtype=float)
        output = result[col].to_numpy(dtype=float)

        same = np.allclose(
            source,
            output,
            equal_nan=True,
            rtol=0,
            atol=0,
        )

        checks[f"treasury_values_preserved_{feature}"] = bool(same)

    for name, passed in checks.items():
        log(f"{name}: {'PASS' if passed else 'FAIL'}")

    failed = [
        name for name, passed in checks.items()
        if not passed
    ]

    if failed:
        raise RuntimeError(
            f"Final validation failed: {failed}"
        )

    log(f"\nFINAL DATASET VALIDATION: PASS ({len(checks)}/{len(checks)})")

    return checks


# ============================================================
# 11. BUILD AUDIT
# ============================================================

def build_audit(
    calendar,
    fred,
    fred_wide,
    fred_per_series,
    treasury,
    treasury_audit,
    treasury_join_audit,
    result,
    checks,
):

    fred_available = int(fred["value"].notna().sum())
    fred_missing = int(fred["value"].isna().sum())

    audit = {
        "metadata": {
            "stage": STAGE_NAME,
            "execution_status": "SUCCESS",
            "execution_timestamp_utc": (
                datetime.now(timezone.utc).isoformat()
            ),
            "project_root": str(PROJECT_ROOT),
        },

        "inputs": {
            name: {
                "path": str(path),
                "sha256": sha256_file(path),
                "size_bytes": path.stat().st_size,
            }
            for name, path in INPUT_PATHS.items()
        },

        "calendar": {
            "rows": len(calendar),
            "unique_dates": int(calendar["Date"].nunique()),
            "start_date": calendar["Date"].min(),
            "end_date": calendar["Date"].max(),
            "source_path": str(INPUT_PATHS["trading_calendar"]),
        },

        "fred": {
            "source_rows": len(fred),
            "wide_rows": len(fred_wide),
            "series_count": len(FRED_SERIES),
            "series_ids": FRED_SERIES,
            "numeric_values": fred_available,
            "missing_values": fred_missing,
            "duplicate_date_series_keys": int(
                fred.duplicated(["Date", "series_id"]).sum()
            ),
            "per_series": fred_per_series,
            "usrec_predictive_eligibility": (
                fred.loc[
                    fred["series_id"].eq("USREC"),
                    "Predictive_Eligibility",
                ]
                .value_counts(dropna=False)
                .to_dict()
            ),
        },

        "treasury": {
            **treasury_audit,
            **treasury_join_audit,
            "feature_columns": TREASURY_FEATURES,
        },

        "temporal_validation": {
            "treasury_join_direction": "backward",
            "allow_exact_matches": True,
            "treasury_join_key": "Available_From_Date",
            "treasury_rule": (
                "Latest Treasury record with "
                "Available_From_Date <= Trading Date."
            ),
            "fred_availability_rule": (
                "Original FRED Snapshot availability metadata "
                "preserved without modification."
            ),
            "future_availability_violations": (
                treasury_join_audit[
                    "future_availability_violations"
                ]
            ),
        },

        "data_integrity": {
            "checks": checks,
            "all_checks_passed": all(checks.values()),
        },

        "output": {
            "path": str(OUTPUT_CSV),
            "rows": len(result),
            "columns": len(result.columns),
            "column_names": result.columns.tolist(),
        },
    }

    return audit


# ============================================================
# 12. MAIN
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description=STAGE_NAME
    )

    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Allow replacing existing output CSV and Audit.",
    )

    args = parser.parse_args()

    log("=" * 80)
    log(STAGE_NAME.upper())
    log("=" * 80)

    log(f"Project root: {PROJECT_ROOT}")
    log(f"Output directory: {OUTPUT_DIR}")

    if not args.overwrite:
        existing = [
            path for path in [OUTPUT_CSV, OUTPUT_AUDIT]
            if path.exists()
        ]

        if existing:
            raise FileExistsError(
                "Output files already exist. "
                "Use --overwrite only if replacement is intentional: "
                f"{existing}"
            )

    calendar, fred, treasury = load_inputs()

    calendar = validate_calendar(calendar)

    fred_wide, fred, fred_per_series = build_fred_wide(
        fred,
        calendar,
    )

    treasury_prepared, treasury_audit = prepare_treasury(
        treasury,
        calendar,
    )

    treasury_merged, treasury_join_audit = merge_treasury_asof(
        calendar,
        treasury_prepared,
    )

    result = build_integrated_dataset(
        calendar,
        fred_wide,
        treasury_merged,
    )

    checks = validate_final_dataset(
        result,
        calendar,
        fred,
        treasury_merged,
    )

    audit = build_audit(
        calendar,
        fred,
        fred_wide,
        fred_per_series,
        treasury,
        treasury_audit,
        treasury_join_audit,
        result,
        checks,
    )

    # Create output directories only after successful validation.
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    AUDIT_DIR.mkdir(parents=True, exist_ok=True)

    write_csv_atomic(result, OUTPUT_CSV)

    audit["output"]["sha256"] = sha256_file(OUTPUT_CSV)
    audit["output"]["size_bytes"] = OUTPUT_CSV.stat().st_size

    write_json_atomic(audit, OUTPUT_AUDIT)

    log("\n" + "=" * 80)
    log("OUTPUTS CREATED")
    log("=" * 80)

    log(f"Dataset: {OUTPUT_CSV}")
    log(f"Audit:   {OUTPUT_AUDIT}")

    log(f"Dataset shape: {result.shape}")
    log(f"Dataset SHA256: {audit['output']['sha256']}")

    log("\nSTAGE 07.3 SCRIPT EXECUTION: SUCCESS")
    log("Independent Notebook Review is still required.")


if __name__ == "__main__":
    try:
        main()

    except Exception as exc:
        log("\n" + "=" * 80)
        log("STAGE 07.3 EXECUTION FAILED")
        log("=" * 80)
        log(f"{type(exc).__name__}: {exc}")
        sys.exit(1)