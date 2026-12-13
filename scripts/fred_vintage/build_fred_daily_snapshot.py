from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timezone
import json

import pandas as pd
import numpy as np


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

LEDGER_FILE = (
    PROJECT_ROOT
    / "data/processed/economic/integration/fred_pit/"
    / "fred_pit_event_ledger.csv"
)

CALENDAR_FILE = (
    PROJECT_ROOT
    / "data/processed/market/trading_calendar.csv"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "data/processed/economic/integration/fred_snapshot"
)

AUDIT_DIR = OUTPUT_DIR / "audits"

OUTPUT_FILE = OUTPUT_DIR / "fred_daily_economic_snapshot.csv"
AUDIT_FILE = AUDIT_DIR / "fred_snapshot_audit.json"

CHUNK_SIZE = 200_000

SERIES_IDS = [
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

LEDGER_COLUMNS = [
    "series_id",
    "observation_date",
    "vintage_date",
    "value",
    "Available_From_Date",
]

OUTPUT_COLUMNS = [
    "Date",
    "Trading_Session_Index",
    "series_id",
    "observation_date",
    "vintage_date",
    "First_Numeric_Vintage_Date",
    "value",
    "Available_From_Date",
    "Calendar_Days_Since_Observation",
    "Calendar_Days_Since_Availability",
    "Is_Revised_Vintage",
    "Snapshot_Status",
    "Predictive_Eligibility",
]


# ============================================================
# HELPERS
# ============================================================

def load_calendar():

    calendar = pd.read_csv(
        CALENDAR_FILE,
        parse_dates=["Date"],
    )

    required = [
        "Date",
        "Trading_Session_Index",
    ]

    missing = set(required) - set(calendar.columns)

    if missing:
        raise ValueError(
            f"Missing calendar columns: {sorted(missing)}"
        )

    calendar = calendar[required].copy()

    calendar = calendar.sort_values("Date").reset_index(drop=True)

    if calendar["Date"].duplicated().any():
        raise ValueError("Duplicate trading dates found.")

    if calendar["Trading_Session_Index"].duplicated().any():
        raise ValueError("Duplicate trading session indices found.")

    if calendar[required].isna().any().any():
        raise ValueError("Missing calendar values found.")

    return calendar


def normalize_event_chunk(chunk):

    chunk = chunk[LEDGER_COLUMNS].copy()

    chunk["series_id"] = (
        chunk["series_id"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    for col in [
        "observation_date",
        "vintage_date",
        "Available_From_Date",
    ]:
        chunk[col] = pd.to_datetime(
            chunk[col],
            errors="coerce",
        )

    chunk["value"] = pd.to_numeric(
        chunk["value"],
        errors="coerce",
    )

    return chunk


# ============================================================
# BUILD TEMPORARY SERIES EVENT FILES
# ============================================================

def split_events_by_series(temp_dir):

    print("\n" + "=" * 70)
    print("PREPARING FRED EVENTS")
    print("=" * 70)

    total_ledger_rows = 0
    numeric_event_rows = 0
    missing_value_rows = 0

    series_counts = {}

    for chunk_number, chunk in enumerate(
        pd.read_csv(
            LEDGER_FILE,
            usecols=LEDGER_COLUMNS,
            chunksize=CHUNK_SIZE,
            low_memory=False,
        ),
        start=1,
    ):

        chunk = normalize_event_chunk(chunk)

        total_ledger_rows += len(chunk)

        missing_value_rows += int(
            chunk["value"].isna().sum()
        )

        if chunk[
            [
                "series_id",
                "observation_date",
                "vintage_date",
                "Available_From_Date",
            ]
        ].isna().any().any():

            raise ValueError(
                f"Invalid event keys or availability in chunk "
                f"{chunk_number}"
            )

        for series_id, group in chunk.groupby("series_id"):

            if series_id not in SERIES_IDS:
                raise ValueError(
                    f"Unexpected FRED series: {series_id}"
                )

            # Missing values remain in the original event ledger.
            # Only numeric events participate in daily value selection.
            numeric_group = group.loc[
                group["value"].notna()
            ].copy()

            if numeric_group.empty:
                continue

            file_path = temp_dir / f"{series_id}.csv"

            numeric_group.to_csv(
                file_path,
                mode="a" if file_path.exists() else "w",
                header=not file_path.exists(),
                index=False,
                date_format="%Y-%m-%d",
            )

            count = len(numeric_group)

            numeric_event_rows += count

            series_counts[series_id] = (
                series_counts.get(series_id, 0) + count
            )

        print(
            f"Chunk {chunk_number}: "
            f"{len(chunk):,} rows | "
            f"Numeric events: {numeric_event_rows:,}"
        )

    return {
        "ledger_rows": total_ledger_rows,
        "numeric_event_rows": numeric_event_rows,
        "missing_value_rows": missing_value_rows,
        "series_counts": series_counts,
    }


# ============================================================
# RECONSTRUCT DAILY SNAPSHOT FOR ONE SERIES
# ============================================================

def build_series_snapshot(series_id, event_file, calendar):

    if not event_file.exists():
        events = pd.DataFrame(columns=LEDGER_COLUMNS)

    else:

        events = pd.read_csv(
            event_file,
            parse_dates=[
                "observation_date",
                "vintage_date",
                "Available_From_Date",
            ],
        )

        events["value"] = pd.to_numeric(
            events["value"],
            errors="coerce",
        )

        events = events.dropna(
            subset=[
                "observation_date",
                "vintage_date",
                "Available_From_Date",
                "value",
            ]
        )

        # First numeric vintage for every observation.
        first_vintage = (
            events.groupby("observation_date")["vintage_date"]
            .min()
            .rename("First_Numeric_Vintage_Date")
        )

        events = events.join(
            first_vintage,
            on="observation_date",
        )

        # Global ordering is essential.
        events = events.sort_values(
            [
                "Available_From_Date",
                "vintage_date",
                "observation_date",
            ],
            kind="mergesort",
        ).reset_index(drop=True)

    # Current known state for each economic observation.
    current_state = {}

    latest_observation_date = None

    event_position = 0
    event_count = len(events)

    rows = []

    if event_count:

        availability_dates = (
            events["Available_From_Date"].to_numpy()
        )

        observation_dates = (
            events["observation_date"].to_numpy()
        )

        vintage_dates = (
            events["vintage_date"].to_numpy()
        )

        first_vintage_dates = (
            events["First_Numeric_Vintage_Date"].to_numpy()
        )

        values = events["value"].to_numpy(dtype=float)

    for session in calendar.itertuples(index=False):

        session_date = pd.Timestamp(session.Date)

        # Apply all events available on or before this session.
        while event_position < event_count:

            available_date = pd.Timestamp(
                availability_dates[event_position]
            )

            if available_date > session_date:
                break

            observation_date = pd.Timestamp(
                observation_dates[event_position]
            )

            current_state[observation_date] = {
                "vintage_date": pd.Timestamp(
                    vintage_dates[event_position]
                ),
                "first_vintage_date": pd.Timestamp(
                    first_vintage_dates[event_position]
                ),
                "value": float(values[event_position]),
                "available_from": available_date,
            }

            if (
                latest_observation_date is None
                or observation_date > latest_observation_date
            ):
                latest_observation_date = observation_date

            event_position += 1

        # No numeric observation has become available yet.
        if latest_observation_date is None:

            rows.append({
                "Date": session_date,
                "Trading_Session_Index": int(
                    session.Trading_Session_Index
                ),
                "series_id": series_id,
                "observation_date": pd.NaT,
                "vintage_date": pd.NaT,
                "First_Numeric_Vintage_Date": pd.NaT,
                "value": np.nan,
                "Available_From_Date": pd.NaT,
                "Calendar_Days_Since_Observation": np.nan,
                "Calendar_Days_Since_Availability": np.nan,
                "Is_Revised_Vintage": False,
                "Snapshot_Status": "NO_VALUE_AVAILABLE",
                "Predictive_Eligibility": (
                    "EXCLUDED_USREC"
                    if series_id == "USREC"
                    else "NO_VALUE"
                ),
            })

            continue

        selected = current_state[latest_observation_date]

        observation_age = (
            session_date - latest_observation_date
        ).days

        availability_age = (
            session_date - selected["available_from"]
        ).days

        is_revised = (
            selected["vintage_date"]
            > selected["first_vintage_date"]
        )

        rows.append({
            "Date": session_date,
            "Trading_Session_Index": int(
                session.Trading_Session_Index
            ),
            "series_id": series_id,
            "observation_date": latest_observation_date,
            "vintage_date": selected["vintage_date"],
            "First_Numeric_Vintage_Date": (
                selected["first_vintage_date"]
            ),
            "value": selected["value"],
            "Available_From_Date": selected["available_from"],
            "Calendar_Days_Since_Observation": observation_age,
            "Calendar_Days_Since_Availability": availability_age,
            "Is_Revised_Vintage": bool(is_revised),
            "Snapshot_Status": "AVAILABLE",
            "Predictive_Eligibility": (
                "EXCLUDED_USREC"
                if series_id == "USREC"
                else "ELIGIBLE_FOR_REVIEW"
            ),
        })

    return pd.DataFrame(rows, columns=OUTPUT_COLUMNS)


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 70)
    print("FRED DAILY ECONOMIC SNAPSHOT")
    print("=" * 70)

    if not LEDGER_FILE.exists():
        raise FileNotFoundError(LEDGER_FILE)

    if not CALENDAR_FILE.exists():
        raise FileNotFoundError(CALENDAR_FILE)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    AUDIT_DIR.mkdir(parents=True, exist_ok=True)

    calendar = load_calendar()

    print("\nTrading calendar:")
    print("Sessions:", len(calendar))
    print("First session:", calendar["Date"].min())
    print("Last session:", calendar["Date"].max())

    # Preserve the existing calendar boundary.
    calendar_start = calendar["Date"].min()
    calendar_end = calendar["Date"].max()

    # Do not overwrite an existing result silently.
    if OUTPUT_FILE.exists():
        raise FileExistsError(
            f"Output already exists: {OUTPUT_FILE}\n"
            "Move or rename the previous output before rerunning."
        )

    all_snapshots = []

    with TemporaryDirectory(
        prefix="fred_snapshot_"
    ) as temp_directory:

        temp_dir = Path(temp_directory)

        preparation = split_events_by_series(temp_dir)


        if preparation["ledger_rows"] != 9_438_556:
            raise ValueError(
                "Ledger row count differs from approved stage 07.1."
            )

        # ----------------------------------------------------
        # Build one series at a time
        # ----------------------------------------------------

        for series_id in SERIES_IDS:

            print(f"\nProcessing {series_id}...")

            event_file = temp_dir / f"{series_id}.csv"

            snapshot = build_series_snapshot(
                series_id,
                event_file,
                calendar,
            )

            print(
                f"Sessions: {len(snapshot):,} | "
                f"Available: "
                f"{(snapshot['Snapshot_Status'] == 'AVAILABLE').sum():,}"
            )

            all_snapshots.append(snapshot)

    # --------------------------------------------------------
    # Combine results
    # --------------------------------------------------------

    result = pd.concat(
        all_snapshots,
        ignore_index=True,
    )

    result = result.sort_values(
        ["Date", "series_id"],
        kind="mergesort",
    ).reset_index(drop=True)

    # --------------------------------------------------------
    # Validation
    # --------------------------------------------------------

    expected_rows = len(calendar) * len(SERIES_IDS)

    duplicate_pairs = int(
        result.duplicated(
            ["Date", "series_id"]
        ).sum()
    )

    invalid_availability = int(
        (
            result["Available_From_Date"].notna()
            & (
                result["Available_From_Date"]
                > result["Date"]
            )
        ).sum()
    )

    invalid_observation_dates = int(
        (
            result["observation_date"].notna()
            & (
                result["observation_date"]
                > result["Date"]
            )
        ).sum()
    )

    invalid_vintage_dates = int(
        (
            result["vintage_date"].notna()
            & (
                result["vintage_date"]
                > result["Date"]
            )
        ).sum()
    )

    invalid_revision_flags = int(
        (
            result["Is_Revised_Vintage"]
            & (
                result["vintage_date"]
                <= result["First_Numeric_Vintage_Date"]
            )
        ).sum()
    )

    invalid_negative_ages = int(
        (
            result[
                [
                    "Calendar_Days_Since_Observation",
                    "Calendar_Days_Since_Availability",
                ]
            ] < 0
        ).sum().sum()
    )

    date_coverage = (
        result.groupby("series_id")["Date"].nunique()
    )

    availability_counts = (
        result.groupby("series_id")["Snapshot_Status"]
        .value_counts()
        .unstack(fill_value=0)
    )

    # --------------------------------------------------------
    # Final assertions
    # --------------------------------------------------------

    assert len(result) == expected_rows
    assert duplicate_pairs == 0
    assert invalid_availability == 0
    assert invalid_observation_dates == 0
    assert invalid_vintage_dates == 0
    assert invalid_revision_flags == 0
    assert invalid_negative_ages == 0

    assert set(result["series_id"].unique()) == set(SERIES_IDS)

    assert (date_coverage == len(calendar)).all()

    # --------------------------------------------------------
    # Write output
    # --------------------------------------------------------

    result.to_csv(
        OUTPUT_FILE,
        index=False,
        date_format="%Y-%m-%d",
    )

    # --------------------------------------------------------
    # Audit
    # --------------------------------------------------------

    audit = {
        "stage": "07.2_fred_daily_economic_snapshot",

        "generated_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "inputs": {
            "event_ledger": str(
                LEDGER_FILE.relative_to(PROJECT_ROOT)
            ),
            "trading_calendar": str(
                CALENDAR_FILE.relative_to(PROJECT_ROOT)
            ),
        },

        "calendar": {
            "sessions": len(calendar),
            "first_session": str(calendar_start.date()),
            "last_session": str(calendar_end.date()),
        },

        "expected": {
            "series_count": len(SERIES_IDS),
            "rows": expected_rows,
        },

        "actual": {
            "rows": len(result),
            "series_count": result["series_id"].nunique(),
            "available_rows": int(
                (result["Snapshot_Status"] == "AVAILABLE").sum()
            ),
            "no_value_rows": int(
                (result["Snapshot_Status"] == "NO_VALUE_AVAILABLE").sum()
            ),
            "revised_vintage_rows": int(
                result["Is_Revised_Vintage"].sum()
            ),
        },

        "preparation": preparation,

        "per_series_availability": (
            availability_counts.to_dict(orient="index")
        ),

        "validation": {
            "duplicate_date_series_pairs": duplicate_pairs,
            "future_availability_violations": invalid_availability,
            "future_observation_date_violations": (
                invalid_observation_dates
            ),
            "future_vintage_date_violations": invalid_vintage_dates,
            "invalid_revision_flags": invalid_revision_flags,
            "negative_age_values": invalid_negative_ages,
            "all_series_cover_full_calendar": bool(
                (date_coverage == len(calendar)).all()
            ),
        },

        "methodology": {
            "latest_available_observation": True,
            "latest_available_vintage_per_observation": True,
            "missing_values_preserved_in_event_ledger": True,
            "missing_values_excluded_from_numeric_selection": True,
            "no_forward_use_of_future_information": True,
            "calendar_boundary_preserved": True,
            "usrec_excluded_from_predictive_features": True,
            "daily_snapshot_is_not_full_historical_state_panel": True,
        },

        "output": str(
            OUTPUT_FILE.relative_to(PROJECT_ROOT)
        ),
    }

    with AUDIT_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            audit,
            file,
            indent=4,
            ensure_ascii=False,
        )

    # --------------------------------------------------------
    # Summary
    # --------------------------------------------------------

    print("\n" + "=" * 70)
    print("FINAL SUMMARY")
    print("=" * 70)

    print("Expected rows:", expected_rows)
    print("Actual rows:", len(result))
    print("Series:", result["series_id"].nunique())
    print("Available rows:", audit["actual"]["available_rows"])
    print("No-value rows:", audit["actual"]["no_value_rows"])
    print("Revised-vintage rows:", audit["actual"]["revised_vintage_rows"])

    print("\nValidation:")
    for key, value in audit["validation"].items():
        print(f"{key}: {value}")

    print("\nPer-series availability:")
    print(availability_counts)

    print("\nGenerated files:")
    print(OUTPUT_FILE)
    print(AUDIT_FILE)

    print("\nExecution completed.")
    print("Independent validation is required before approval.")


if __name__ == "__main__":
    main()