from pathlib import Path
import json
import hashlib
from datetime import datetime, timezone

import pandas as pd


# ============================================================
# PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "data/processed/economic/fred_alignment/"
    / "fred_historical_vintage_aligned.csv"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "data/processed/economic/integration/fred_pit"
)

AUDIT_DIR = OUTPUT_DIR / "audits"

LEDGER_FILE = OUTPUT_DIR / "fred_pit_event_ledger.csv"
PENDING_FILE = OUTPUT_DIR / "fred_pit_pending_events.csv"
AUDIT_FILE = AUDIT_DIR / "fred_pit_audit.json"

CHUNK_SIZE = 200_000


# ============================================================
# EXPECTED INPUT COLUMNS
# ============================================================

REQUIRED_COLUMNS = [
    "series_id",
    "observation_date",
    "vintage_date",
    "value",
    "Available_From_Date",
    "Available_Session_Index",
    "Calendar_Days_To_Availability",
    "Alignment_Status",
    "Is_Vintage_Date_Trading_Session",
]

OUTPUT_COLUMNS = REQUIRED_COLUMNS.copy()


# ============================================================
# HELPERS
# ============================================================

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)

    return digest.hexdigest()


def clean_value(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def is_aligned(status: pd.Series) -> pd.Series:
    return status.astype(str).str.strip().str.lower().eq("aligned")


def validate_input_columns(columns):
    missing = sorted(set(REQUIRED_COLUMNS) - set(columns))

    if missing:
        raise ValueError(
            f"Missing required input columns: {missing}"
        )


# ============================================================
# INITIALIZATION
# ============================================================

def main():

    print("=" * 70)
    print("FRED POINT-IN-TIME EVENT LEDGER")
    print("=" * 70)

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}"
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    AUDIT_DIR.mkdir(parents=True, exist_ok=True)

    input_hash = sha256_file(INPUT_FILE)

    print(f"\nInput file: {INPUT_FILE}")
    print(f"SHA256: {input_hash}")

    # Read header only
    header = pd.read_csv(INPUT_FILE, nrows=0)
    validate_input_columns(header.columns)

    # Remove previous outputs from this same stage
    for output in [LEDGER_FILE, PENDING_FILE]:
        if output.exists():
            output.unlink()

    # ========================================================
    # AUDIT COUNTERS
    # ========================================================

    total_rows = 0
    aligned_rows = 0
    pending_rows = 0

    missing_values = 0
    invalid_observation_dates = 0
    invalid_vintage_dates = 0
    invalid_availability_dates = 0
    invalid_session_indices = 0

    future_availability_violations = 0
    invalid_status_rows = 0

    series_counts = {}
    status_counts = {}

    ledger_first_write = True
    pending_first_write = True

    # ========================================================
    # CHUNK PROCESSING
    # ========================================================

    for chunk_number, chunk in enumerate(
        pd.read_csv(
            INPUT_FILE,
            usecols=REQUIRED_COLUMNS,
            chunksize=CHUNK_SIZE,
            low_memory=False,
        ),
        start=1,
    ):

        chunk = chunk[OUTPUT_COLUMNS].copy()

        total_rows += len(chunk)

        # Normalize identifiers
        chunk["series_id"] = (
            chunk["series_id"]
            .astype("string")
            .str.strip()
            .str.upper()
        )

        # Normalize dates
        date_columns = [
            "observation_date",
            "vintage_date",
            "Available_From_Date",
        ]

        for col in date_columns:
            chunk[col] = pd.to_datetime(
                chunk[col],
                errors="coerce",
            )

        # Normalize numeric fields
        chunk["value"] = clean_value(chunk["value"])

        chunk["Available_Session_Index"] = pd.to_numeric(
            chunk["Available_Session_Index"],
            errors="coerce",
        )

        chunk["Calendar_Days_To_Availability"] = pd.to_numeric(
            chunk["Calendar_Days_To_Availability"],
            errors="coerce",
        )

        # Normalize boolean field
        chunk["Is_Vintage_Date_Trading_Session"] = (
            chunk["Is_Vintage_Date_Trading_Session"]
            .astype("string")
            .str.strip()
            .str.lower()
            .map({
                "true": True,
                "false": False,
                "1": True,
                "0": False,
            })
        )

        # Normalize alignment status
        chunk["Alignment_Status"] = (
            chunk["Alignment_Status"]
            .astype("string")
            .str.strip()
        )

        status = chunk["Alignment_Status"]

        aligned_mask = is_aligned(status)

        # ====================================================
        # VALIDATION COUNTERS
        # ====================================================

        missing_values += int(chunk["value"].isna().sum())

        invalid_observation_dates += int(
            chunk["observation_date"].isna().sum()
        )

        invalid_vintage_dates += int(
            chunk["vintage_date"].isna().sum()
        )

        invalid_availability_dates += int(
            chunk["Available_From_Date"].isna().sum()
        )

        invalid_session_indices += int(
            chunk["Available_Session_Index"].isna().sum()
        )

        future_availability_violations += int(
            (
                chunk["Available_From_Date"].notna()
                & chunk["vintage_date"].notna()
                & (
                    chunk["Available_From_Date"]
                    <= chunk["vintage_date"]
                )
            ).sum()
        )

        invalid_status_rows += int(
            (~aligned_mask & status.notna()).sum()
        )

        # Series counts
        for series_id, count in (
            chunk["series_id"]
            .value_counts(dropna=False)
            .items()
        ):
            key = str(series_id)
            series_counts[key] = (
                series_counts.get(key, 0) + int(count)
            )

        # Status counts
        for alignment_status, count in (
            status.value_counts(dropna=False)
            .items()
        ):
            key = str(alignment_status)
            status_counts[key] = (
                status_counts.get(key, 0) + int(count)
            )

        # ====================================================
        # SPLIT ALIGNED / PENDING
        # ====================================================

        aligned_chunk = chunk.loc[aligned_mask].copy()
        pending_chunk = chunk.loc[~aligned_mask].copy()

        aligned_rows += len(aligned_chunk)
        pending_rows += len(pending_chunk)

        # ====================================================
        # WRITE LEDGER
        # ====================================================

        if not aligned_chunk.empty:

            aligned_chunk = aligned_chunk.sort_values(
                [
                    "series_id",
                    "observation_date",
                    "vintage_date",
                    "Available_From_Date",
                ],
                kind="mergesort",
            )

            aligned_chunk.to_csv(
                LEDGER_FILE,
                mode="w" if ledger_first_write else "a",
                header=ledger_first_write,
                index=False,
                date_format="%Y-%m-%d",
            )

            ledger_first_write = False

        # ====================================================
        # WRITE PENDING EVENTS
        # ====================================================

        if not pending_chunk.empty:

            pending_chunk.to_csv(
                PENDING_FILE,
                mode="w" if pending_first_write else "a",
                header=pending_first_write,
                index=False,
                date_format="%Y-%m-%d",
            )

            pending_first_write = False

        print(
            f"Chunk {chunk_number}: "
            f"{len(chunk):,} rows | "
            f"Aligned: {aligned_rows:,} | "
            f"Pending: {pending_rows:,}"
        )

    # ========================================================
    # OUTPUT VALIDATION
    # ========================================================

    if ledger_first_write:
        pd.DataFrame(columns=OUTPUT_COLUMNS).to_csv(
            LEDGER_FILE,
            index=False,
        )

    if pending_first_write:
        pd.DataFrame(columns=OUTPUT_COLUMNS).to_csv(
            PENDING_FILE,
            index=False,
        )

    # ========================================================
    # FINAL AUDIT
    # ========================================================

    audit = {
        "stage": "07.1_fred_point_in_time_event_ledger",
        "generated_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "input": {
            "file": str(INPUT_FILE.relative_to(PROJECT_ROOT)),
            "sha256": input_hash,
            "total_rows": total_rows,
        },

        "outputs": {
            "ledger": str(
                LEDGER_FILE.relative_to(PROJECT_ROOT)
            ),
            "pending": str(
                PENDING_FILE.relative_to(PROJECT_ROOT)
            ),
        },

        "counts": {
            "total_rows": total_rows,
            "aligned_rows": aligned_rows,
            "pending_rows": pending_rows,
            "missing_values": missing_values,
            "series_count": len(series_counts),
        },

        "series_counts": series_counts,
        "alignment_status_counts": status_counts,

        "validation": {
            "invalid_observation_dates": (
                invalid_observation_dates
            ),
            "invalid_vintage_dates": (
                invalid_vintage_dates
            ),
            "invalid_availability_dates": (
                invalid_availability_dates
            ),
            "invalid_session_indices": (
                invalid_session_indices
            ),
            "future_availability_violations": (
                future_availability_violations
            ),
            "invalid_status_rows": invalid_status_rows,
        },

        "methodology": {
            "preserve_original_vintage_records": True,
            "preserve_missing_values": True,
            "exclude_unaligned_records_from_ledger": True,
            "retain_unaligned_records_separately": True,
            "no_historical_rewriting": True,
            "no_imputation": True,
            "daily_snapshot_created": False,
            "usrec_predictive_use": False,
        },

        "source_hash": input_hash,
    }

    with AUDIT_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            audit,
            file,
            indent=4,
            ensure_ascii=False,
        )

    # ========================================================
    # SUMMARY
    # ========================================================

    print("\n" + "=" * 70)
    print("FINAL SUMMARY")
    print("=" * 70)

    print(f"Total rows: {total_rows:,}")
    print(f"Aligned rows: {aligned_rows:,}")
    print(f"Pending rows: {pending_rows:,}")
    print(f"Missing values: {missing_values:,}")
    print(f"Series count: {len(series_counts)}")

    print("\nValidation:")
    for key, value in audit["validation"].items():
        print(f"{key}: {value:,}")

    print("\nGenerated files:")
    print(LEDGER_FILE)
    print(PENDING_FILE)
    print(AUDIT_FILE)

    print("\nStage execution completed.")
    print("Independent validation is still required.")


if __name__ == "__main__":
    main()