from pathlib import Path
import json

import numpy as np
import pandas as pd
from pandas.tseries.offsets import CustomBusinessDay
from pandas.tseries.holiday import USFederalHolidayCalendar


# =========================================================
# PATHS
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = (
    PROJECT_ROOT
    / "data/processed/economic/treasury_daily_features.csv"
)

CALENDAR_FILE = (
    PROJECT_ROOT
    / "data/processed/market/trading_calendar.csv"
)

OUTPUT_DIR = PROJECT_ROOT / "data/processed/economic"
AUDIT_DIR = OUTPUT_DIR / "audits"

OUTPUT_FILE = OUTPUT_DIR / "treasury_aligned_features.csv"
AUDIT_FILE = AUDIT_DIR / "treasury_alignment_audit.json"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
AUDIT_DIR.mkdir(parents=True, exist_ok=True)


# =========================================================
# CONFIGURATION
# =========================================================

DATE_COLUMN = "Publication_Date"

# US federal business-day calendar.
US_BUSINESS_DAY = CustomBusinessDay(
    calendar=USFederalHolidayCalendar()
)


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def date_to_string(value):
    """Convert a date-like value into a JSON-safe string."""

    if pd.isna(value):
        return None

    return pd.Timestamp(value).strftime("%Y-%m-%d")


def save_json(data, path):
    """Save an audit dictionary as formatted JSON."""

    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)


# =========================================================
# MAIN PROCESS
# =========================================================

def main():

    print("=" * 70)
    print("BUILDING TREASURY TEMPORAL ALIGNMENT")
    print("=" * 70)

    # -----------------------------------------------------
    # 1. LOAD INPUT DATA
    # -----------------------------------------------------

    print("\nLoading Treasury features...")

    treasury = pd.read_csv(
        INPUT_FILE,
        parse_dates=[DATE_COLUMN]
    )

    print(f"Treasury rows: {len(treasury):,}")
    print(f"Treasury columns: {len(treasury.columns)}")

    print("\nLoading SPY trading calendar...")

    calendar = pd.read_csv(
        CALENDAR_FILE,
        parse_dates=["Date"]
    )

    print(f"Trading sessions: {len(calendar):,}")

    # -----------------------------------------------------
    # 2. VALIDATE INPUT STRUCTURE
    # -----------------------------------------------------

    required_treasury_columns = [DATE_COLUMN]
    required_calendar_columns = ["Date", "Trading_Session_Index"]

    missing_treasury_columns = [
        col for col in required_treasury_columns
        if col not in treasury.columns
    ]

    missing_calendar_columns = [
        col for col in required_calendar_columns
        if col not in calendar.columns
    ]

    if missing_treasury_columns:
        raise ValueError(
            f"Missing Treasury columns: {missing_treasury_columns}"
        )

    if missing_calendar_columns:
        raise ValueError(
            f"Missing calendar columns: {missing_calendar_columns}"
        )

    if treasury.empty or calendar.empty:
        raise ValueError("Input dataset is empty.")

    # -----------------------------------------------------
    # 3. PREPARE DATES
    # -----------------------------------------------------

    treasury[DATE_COLUMN] = pd.to_datetime(
        treasury[DATE_COLUMN],
        errors="coerce"
    ).dt.normalize()

    calendar["Date"] = pd.to_datetime(
        calendar["Date"],
        errors="coerce"
    ).dt.normalize()

    calendar = (
        calendar[["Date", "Trading_Session_Index"]]
        .dropna(subset=["Date"])
        .sort_values("Date")
        .reset_index(drop=True)
    )

    treasury = treasury.sort_values(
        DATE_COLUMN
    ).reset_index(drop=True)

    # -----------------------------------------------------
    # 4. CHECK DUPLICATES
    # -----------------------------------------------------

    duplicate_publication_dates = int(
        treasury[DATE_COLUMN].duplicated().sum()
    )

    duplicate_calendar_dates = int(
        calendar["Date"].duplicated().sum()
    )

    if duplicate_calendar_dates > 0:
        raise ValueError(
            "Trading calendar contains duplicate dates."
        )

    # -----------------------------------------------------
    # 5. CALCULATE FOLLOWING BUSINESS DAY
    # -----------------------------------------------------

    print("\nCalculating following business days...")

    treasury["Following_Business_Day"] = (
        treasury[DATE_COLUMN] + US_BUSINESS_DAY
    )

    # -----------------------------------------------------
    # 6. MAP TO FIRST SAFE TRADING SESSION
    # -----------------------------------------------------

    print("Mapping Treasury availability to SPY sessions...")

    trading_dates = pd.DatetimeIndex(
        calendar["Date"]
    ).to_numpy(dtype="datetime64[ns]")

    trading_session_indices = calendar[
        "Trading_Session_Index"
    ].to_numpy()

    release_dates = treasury[
        "Following_Business_Day"
    ].to_numpy(dtype="datetime64[ns]")

    valid_release_dates = ~pd.isna(release_dates)

    # side="right" ensures that the available session is
    # strictly AFTER the following business day.
    positions = np.full(
        len(treasury),
        -1,
        dtype=int
    )

    positions[valid_release_dates] = np.searchsorted(
        trading_dates,
        release_dates[valid_release_dates],
        side="right"
    )

    valid_positions = (
        valid_release_dates
        & (positions >= 0)
        & (positions < len(calendar))
    )

    # Initialize output columns.
    treasury["Available_From_Date"] = pd.NaT

    treasury["Available_Session_Index"] = pd.Series(
        pd.NA,
        index=treasury.index,
        dtype="Int64"
    )

    # Assign matched trading dates.
    treasury.loc[
        valid_positions,
        "Available_From_Date"
    ] = pd.to_datetime(
        trading_dates[positions[valid_positions]]
    )

    treasury.loc[
        valid_positions,
        "Available_Session_Index"
    ] = trading_session_indices[
        positions[valid_positions]
    ]

    treasury["Available_From_Date"] = pd.to_datetime(
        treasury["Available_From_Date"]
    )

    # -----------------------------------------------------
    # 7. CALCULATE ALIGNMENT DIAGNOSTICS
    # -----------------------------------------------------

    treasury["Calendar_Days_To_Availability"] = (
        treasury["Available_From_Date"]
        - treasury[DATE_COLUMN]
    ).dt.days

    treasury["Business_Day_To_Availability"] = (
        treasury["Available_From_Date"]
        - treasury["Following_Business_Day"]
    ).dt.days

    # -----------------------------------------------------
    # 8. TEMPORAL INTEGRITY CHECKS
    # -----------------------------------------------------

    publication_dates_valid = (
        treasury[DATE_COLUMN].notna().all()
    )

    availability_dates_valid = (
        treasury["Available_From_Date"].notna().all()
    )

    availability_after_release = (
        treasury.loc[
            treasury["Available_From_Date"].notna(),
            "Available_From_Date"
        ]
        >
        treasury.loc[
            treasury["Available_From_Date"].notna(),
            "Following_Business_Day"
        ]
    ).all()

    rows_preserved = (
        len(treasury) == len(pd.read_csv(INPUT_FILE))
    )

    dates_sorted = treasury[DATE_COLUMN].is_monotonic_increasing

    no_duplicate_publication_dates = (
        duplicate_publication_dates == 0
    )

    no_duplicate_calendar_dates = (
        duplicate_calendar_dates == 0
    )

    # -----------------------------------------------------
    # 9. BUILD AUDIT
    # -----------------------------------------------------

    valid_availability = treasury[
        "Available_From_Date"
    ].notna()

    audit = {
        "process": "Treasury DTS Temporal Alignment",
        "status": "PENDING",

        "methodology": {
            "publication_date_column": DATE_COLUMN,
            "following_business_day": "US Federal Business Day",
            "availability_rule": (
                "First SPY trading session strictly after "
                "the following US federal business day."
            ),
            "alignment_direction": "Forward from publication date",
            "look_ahead_prevention": True
        },

        "input_files": {
            "treasury_features": str(INPUT_FILE),
            "trading_calendar": str(CALENDAR_FILE)
        },

        "output_file": str(OUTPUT_FILE),

        "dataset": {
            "rows": int(len(treasury)),
            "columns": int(len(treasury.columns)),
            "publication_start": date_to_string(
                treasury[DATE_COLUMN].min()
            ),
            "publication_end": date_to_string(
                treasury[DATE_COLUMN].max()
            ),
            "availability_start": date_to_string(
                treasury["Available_From_Date"].min()
            ),
            "availability_end": date_to_string(
                treasury["Available_From_Date"].max()
            )
        },

        "alignment_summary": {
            "total_records": int(len(treasury)),
            "successfully_aligned": int(valid_availability.sum()),
            "unmapped_records": int((~valid_availability).sum()),
            "duplicate_publication_dates": duplicate_publication_dates,
            "average_calendar_days_to_availability": (
                round(
                    float(
                        treasury.loc[
                            valid_availability,
                            "Calendar_Days_To_Availability"
                        ].mean()
                    ),
                    2
                )
                if valid_availability.any()
                else None
            ),
            "maximum_calendar_days_to_availability": (
                int(
                    treasury.loc[
                        valid_availability,
                        "Calendar_Days_To_Availability"
                    ].max()
                )
                if valid_availability.any()
                else None
            )
        },

        "quality_checks": {
            "publication_dates_valid": bool(publication_dates_valid),
            "availability_dates_mapped": bool(availability_dates_valid),
            "availability_after_release": bool(availability_after_release),
            "rows_preserved": bool(rows_preserved),
            "dates_sorted": bool(dates_sorted),
            "no_duplicate_publication_dates": bool(
                no_duplicate_publication_dates
            ),
            "no_duplicate_calendar_dates": bool(
                no_duplicate_calendar_dates
            )
        }
    }

    audit["status"] = (
        "PASS"
        if all(audit["quality_checks"].values())
        else "REVIEW"
    )

    # -----------------------------------------------------
    # 10. SAVE OUTPUT DATASET
    # -----------------------------------------------------

    treasury.to_csv(
        OUTPUT_FILE,
        index=False,
        date_format="%Y-%m-%d"
    )

    save_json(audit, AUDIT_FILE)

    # -----------------------------------------------------
    # 11. PRINT SUMMARY
    # -----------------------------------------------------

    print("\n" + "=" * 70)
    print("TREASURY ALIGNMENT SUMMARY")
    print("=" * 70)

    print(f"Status: {audit['status']}")
    print(f"Total records: {len(treasury):,}")

    print(
        "Successfully aligned:",
        f"{valid_availability.sum():,}"
    )

    print(
        "Unmapped records:",
        f"{(~valid_availability).sum():,}"
    )

    print(
        "Duplicate publication dates:",
        duplicate_publication_dates
    )

    print("\nQuality Checks:")

    for check, result in audit["quality_checks"].items():

        status = "PASS" if result else "FAIL"

        print(f"{check}: {status}")

    print("\nSaved Files:")
    print(OUTPUT_FILE)
    print(AUDIT_FILE)

    print("\n" + "=" * 70)
    print("TREASURY ALIGNMENT COMPLETED")
    print("=" * 70)


if __name__ == "__main__":
    main()