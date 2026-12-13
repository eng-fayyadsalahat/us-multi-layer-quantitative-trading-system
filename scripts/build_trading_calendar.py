from pathlib import Path
import json

import numpy as np
import pandas as pd


# =========================================================
# PATHS & CONFIGURATION
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

MARKET_DIR = PROJECT_ROOT / "data" / "raw" / "market"

MARKET_ETF_DIR = MARKET_DIR / "market_etfs"
SECTOR_ETF_DIR = MARKET_DIR / "sector_etfs"

OUTPUT_DIR = PROJECT_ROOT / "data" / "processed" / "market"
AUDIT_DIR = OUTPUT_DIR / "audits"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
AUDIT_DIR.mkdir(parents=True, exist_ok=True)

CALENDAR_FILE = OUTPUT_DIR / "trading_calendar.csv"
AUDIT_FILE = AUDIT_DIR / "trading_calendar_audit.json"

REFERENCE_TICKER = "SPY"


# =========================================================
# HELPERS
# =========================================================

def find_date_column(df):
    """Identify the date column in a market CSV."""

    candidates = [
        "Date",
        "date",
        "Datetime",
        "datetime",
        "Timestamp",
        "timestamp",
    ]

    for col in df.columns:
        if str(col).strip() in candidates:
            return col

    # Fallback: inspect the first column
    first_col = df.columns[0]

    parsed = pd.to_datetime(
        df[first_col],
        errors="coerce"
    )

    if parsed.notna().mean() >= 0.95:
        return first_col

    raise ValueError("Could not identify date column.")


def load_market_dates(file_path):
    """Load, parse, and validate dates from a market file."""

    df = pd.read_csv(file_path, low_memory=False)

    date_col = find_date_column(df)

    dates = pd.to_datetime(
        df[date_col],
        errors="coerce"
    )

    invalid_dates = int(dates.isna().sum())

    dates = dates.dropna()

    # Normalize to date only
    dates = dates.dt.normalize()

    duplicate_dates = int(dates.duplicated().sum())

    unique_dates = (
        dates.drop_duplicates()
        .sort_values()
        .reset_index(drop=True)
    )

    return {
        "dates": unique_dates,
        "rows": len(df),
        "invalid_dates": invalid_dates,
        "duplicate_dates": duplicate_dates,
        "date_column": str(date_col),
    }


def get_ticker_from_file(file_path):
    """Extract ticker from filename."""

    return file_path.stem.upper()


def discover_market_files():
    """Discover ETF CSV files."""

    files = []

    for directory in [MARKET_ETF_DIR, SECTOR_ETF_DIR]:

        if directory.exists():
            files.extend(directory.glob("*.csv"))

    return sorted(files)


# =========================================================
# MAIN
# =========================================================

def main():

    print("=" * 70)
    print("BUILDING US TRADING CALENDAR")
    print("=" * 70)

    files = discover_market_files()

    if not files:
        raise FileNotFoundError(
            f"No market CSV files found under: {MARKET_DIR}"
        )

    print(f"Market files discovered: {len(files)}")

    market_data = {}
    file_errors = {}

    # -----------------------------------------------------
    # LOAD ALL MARKET CALENDARS
    # -----------------------------------------------------

    for file_path in files:

        ticker = get_ticker_from_file(file_path)

        try:

            result = load_market_dates(file_path)

            market_data[ticker] = result

            print(
                f"Loaded {ticker}: "
                f"{len(result['dates'])} sessions"
            )

        except Exception as exc:

            file_errors[ticker] = str(exc)

            print(f"FAILED: {ticker} - {exc}")

    if REFERENCE_TICKER not in market_data:

        raise ValueError(
            f"Reference ticker {REFERENCE_TICKER} "
            "was not loaded successfully."
        )

    # -----------------------------------------------------
    # REFERENCE CALENDAR
    # -----------------------------------------------------

    spy_dates = market_data[REFERENCE_TICKER]["dates"]

    calendar = pd.DataFrame({
        "Date": spy_dates
    })

    calendar["Year"] = calendar["Date"].dt.year
    calendar["Month"] = calendar["Date"].dt.month
    calendar["Day"] = calendar["Date"].dt.day
    calendar["DayOfWeek"] = calendar["Date"].dt.dayofweek

    calendar["Is_Monday"] = (
        calendar["DayOfWeek"] == 0
    )

    calendar["Is_Friday"] = (
        calendar["DayOfWeek"] == 4
    )

    calendar["Previous_Trading_Date"] = (
        calendar["Date"].shift(1)
    )

    calendar["Next_Trading_Date"] = (
        calendar["Date"].shift(-1)
    )

    calendar["Calendar_Days_Since_Previous"] = (
        calendar["Date"]
        - calendar["Previous_Trading_Date"]
    ).dt.days

    calendar["Trading_Session_Index"] = (
        np.arange(len(calendar))
    )

    # -----------------------------------------------------
    # CROSS-ETF CALENDAR VALIDATION
    # -----------------------------------------------------

    reference_set = set(spy_dates)

    calendar_comparison = {}

    for ticker, data in market_data.items():

        dates = data["dates"]
        ticker_set = set(dates)

        missing_vs_spy = sorted(
            reference_set - ticker_set
        )

        extra_vs_spy = sorted(
            ticker_set - reference_set
        )

        calendar_comparison[ticker] = {
            "rows": data["rows"],
            "unique_sessions": len(dates),
            "duplicate_dates": data["duplicate_dates"],
            "invalid_dates": data["invalid_dates"],
            "date_column": data["date_column"],
            "missing_vs_spy_count": len(missing_vs_spy),
            "extra_vs_spy_count": len(extra_vs_spy),
            "missing_vs_spy": [
                d.strftime("%Y-%m-%d")
                for d in missing_vs_spy
            ],
            "extra_vs_spy": [
                d.strftime("%Y-%m-%d")
                for d in extra_vs_spy
            ],
            "calendar_match": (
                len(missing_vs_spy) == 0
                and len(extra_vs_spy) == 0
            ),
        }

    # -----------------------------------------------------
    # WEEKEND CHECK
    # -----------------------------------------------------

    weekend_sessions = calendar[
        calendar["DayOfWeek"] >= 5
    ]

    # -----------------------------------------------------
    # DATE GAP ANALYSIS
    # -----------------------------------------------------

    gap_counts = (
        calendar["Calendar_Days_Since_Previous"]
        .dropna()
        .value_counts()
        .sort_index()
    )

    gap_distribution = {
        str(int(days)): int(count)
        for days, count in gap_counts.items()
    }

    # -----------------------------------------------------
    # CALENDAR SUMMARY
    # -----------------------------------------------------

    reference_data = market_data[REFERENCE_TICKER]

    all_calendars_match = all(
        result["calendar_match"]
        for result in calendar_comparison.values()
    )

    total_duplicate_dates = sum(
        data["duplicate_dates"]
        for data in market_data.values()
    )

    total_invalid_dates = sum(
        data["invalid_dates"]
        for data in market_data.values()
    )

    checks = {
        "reference_calendar_loaded": True,

        "no_duplicate_dates": (
            total_duplicate_dates == 0
        ),

        "no_invalid_dates": (
            total_invalid_dates == 0
        ),

        "no_weekend_sessions": (
            len(weekend_sessions) == 0
        ),

        "all_market_calendars_match_spy": (
            all_calendars_match
        ),

        "all_files_loaded": (
            len(file_errors) == 0
        ),
    }

    overall_status = (
        "PASS"
        if all(checks.values())
        else "REVIEW"
    )

    # -----------------------------------------------------
    # SAVE CALENDAR
    # -----------------------------------------------------

    calendar.to_csv(
        CALENDAR_FILE,
        index=False
    )

    # -----------------------------------------------------
    # JSON AUDIT
    # -----------------------------------------------------

    audit = {

        "process": "US Trading Calendar Construction",

        "status": overall_status,

        "reference_ticker": REFERENCE_TICKER,

        "dataset": {
            "rows": len(calendar),
            "columns": len(calendar.columns),
            "start_date": (
                calendar["Date"].min().strftime("%Y-%m-%d")
            ),
            "end_date": (
                calendar["Date"].max().strftime("%Y-%m-%d")
            ),
        },

        "market_files": {
            "discovered": len(files),
            "loaded": len(market_data),
            "failed": len(file_errors),
        },

        "quality_checks": checks,

        "reference_calendar_quality": {
            "rows": reference_data["rows"],
            "unique_sessions": len(spy_dates),
            "duplicate_dates": (
                reference_data["duplicate_dates"]
            ),
            "invalid_dates": (
                reference_data["invalid_dates"]
            ),
            "weekend_sessions": len(weekend_sessions),
            "total_duplicate_dates_across_files": (
                total_duplicate_dates
            ),
            "total_invalid_dates_across_files": (
                total_invalid_dates
            ),
        },

        "calendar_gap_distribution": gap_distribution,

        "calendar_comparison": calendar_comparison,

        "file_errors": file_errors,

        "outputs": {
            "calendar_file": str(CALENDAR_FILE),
            "audit_file": str(AUDIT_FILE),
        },
    }

    with open(
        AUDIT_FILE,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            audit,
            f,
            indent=4,
            ensure_ascii=False
        )

    # -----------------------------------------------------
    # CONSOLE SUMMARY
    # -----------------------------------------------------

    print("\n" + "=" * 70)
    print("TRADING CALENDAR SUMMARY")
    print("=" * 70)

    print(f"Status: {overall_status}")
    print(f"Reference: {REFERENCE_TICKER}")
    print(f"Sessions: {len(calendar)}")
    print(f"Start: {calendar['Date'].min().date()}")
    print(f"End: {calendar['Date'].max().date()}")

    print("\nQuality Checks:")

    for check, result in checks.items():

        print(
            f"{check}: "
            f"{'PASS' if result else 'FAIL'}"
        )

    print("\nCalendar Gap Distribution:")

    for days, count in gap_distribution.items():

        print(
            f"{days} calendar days: {count}"
        )

    print("\nCalendar Comparison:")

    for ticker, result in calendar_comparison.items():

        print(
            f"{ticker}: "
            f"{'MATCH' if result['calendar_match'] else 'MISMATCH'} | "
            f"Missing: {result['missing_vs_spy_count']} | "
            f"Extra: {result['extra_vs_spy_count']}"
        )

    print("\nSaved Files:")

    print(CALENDAR_FILE)
    print(AUDIT_FILE)

    print("\n" + "=" * 70)
    print("TRADING CALENDAR BUILD COMPLETED")
    print("=" * 70)


if __name__ == "__main__":
    main()