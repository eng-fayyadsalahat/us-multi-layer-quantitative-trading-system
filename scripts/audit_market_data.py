from pathlib import Path
import pandas as pd
import json


# =========================================================
# PATHS
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

MARKET_DIR = PROJECT_ROOT / "data/raw/market/market_etfs"
SECTOR_DIR = PROJECT_ROOT / "data/raw/market/sector_etfs"

OUTPUT_DIR = PROJECT_ROOT / "data/processed/market"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# =========================================================
# FILES
# =========================================================

files = sorted(MARKET_DIR.glob("*.csv")) + sorted(
    SECTOR_DIR.glob("*.csv")
)


# =========================================================
# AUDIT
# =========================================================

reports = []
calendar_map = {}
column_map = {}

for file in files:

    ticker = file.stem

    df = pd.read_csv(file)

    df["Date"] = pd.to_datetime(df["Date"])

    df.sort_values("Date", inplace=True)

    dates = pd.DatetimeIndex(df["Date"])

    calendar_map[ticker] = dates
    column_map[ticker] = df.columns.tolist()

    # -----------------------------------------------------
    # Missing data
    # -----------------------------------------------------

    missing_values = df.isna().sum()

    # -----------------------------------------------------
    # Price validation
    # -----------------------------------------------------

    invalid_high = (
        (df["High"] < df["Open"]) |
        (df["High"] < df["Close"]) |
        (df["High"] < df["Low"])
    )

    invalid_low = (
        (df["Low"] > df["Open"]) |
        (df["Low"] > df["Close"]) |
        (df["Low"] > df["High"])
    )

    invalid_ohlc = invalid_high | invalid_low

    non_positive_prices = (
        (df[["Open", "High", "Low", "Close"]] <= 0)
        .any(axis=1)
    )

    negative_volume = df["Volume"] < 0

    zero_volume = df["Volume"] == 0

    # -----------------------------------------------------
    # Duplicates
    # -----------------------------------------------------

    duplicate_dates = df["Date"].duplicated().sum()
    duplicate_rows = df.duplicated().sum()

    # -----------------------------------------------------
    # Report
    # -----------------------------------------------------

    report = {
        "Ticker": ticker,
        "Rows": len(df),
        "Columns_Count": len(df.columns),
        "First_Date": df["Date"].min(),
        "Last_Date": df["Date"].max(),
        "Unique_Dates": df["Date"].nunique(),
        "Duplicate_Dates": int(duplicate_dates),
        "Duplicate_Rows": int(duplicate_rows),
        "Missing_Values_Total": int(missing_values.sum()),
        "Missing_Close": int(df["Close"].isna().sum()),
        "Missing_Adj_Close": int(df["Adj Close"].isna().sum()),
        "Missing_Volume": int(df["Volume"].isna().sum()),
        "Invalid_OHLC": int(invalid_ohlc.sum()),
        "Non_Positive_Prices": int(non_positive_prices.sum()),
        "Negative_Volume": int(negative_volume.sum()),
        "Zero_Volume_Days": int(zero_volume.sum()),
        "Zero_Volume_Pct": round(
            zero_volume.mean() * 100, 4
        ),
        "Columns": ", ".join(df.columns),
    }

    reports.append(report)

    print(f"Audited: {ticker}")


# =========================================================
# CALENDAR COMPARISON
# =========================================================

reference_ticker = "SPY"
reference_dates = calendar_map[reference_ticker]

calendar_comparison = []

for ticker, dates in calendar_map.items():

    missing_from_reference = dates.difference(reference_dates)
    missing_from_ticker = reference_dates.difference(dates)

    calendar_comparison.append({
        "Ticker": ticker,
        "Trading_Days": len(dates),
        "SPY_Trading_Days": len(reference_dates),
        "Dates_Not_In_SPY": len(missing_from_reference),
        "SPY_Dates_Missing_From_Ticker": len(missing_from_ticker),
        "Calendar_Matches_SPY": dates.equals(reference_dates),
    })


# =========================================================
# SAVE REPORTS
# =========================================================

audit_df = pd.DataFrame(reports)

calendar_df = pd.DataFrame(calendar_comparison)

audit_df.to_csv(
    OUTPUT_DIR / "market_data_quality_audit.csv",
    index=False
)

calendar_df.to_csv(
    OUTPUT_DIR / "market_trading_calendar_audit.csv",
    index=False
)


# =========================================================
# SUMMARY
# =========================================================

summary = {
    "total_files": len(files),
    "total_rows": int(audit_df["Rows"].sum()),
    "all_tickers_same_rows": bool(
        audit_df["Rows"].nunique() == 1
    ),
    "all_tickers_same_start_date": bool(
        audit_df["First_Date"].nunique() == 1
    ),
    "all_tickers_same_end_date": bool(
        audit_df["Last_Date"].nunique() == 1
    ),
    "all_calendars_match_spy": bool(
        calendar_df["Calendar_Matches_SPY"].all()
    ),
    "total_duplicate_dates": int(
        audit_df["Duplicate_Dates"].sum()
    ),
    "total_duplicate_rows": int(
        audit_df["Duplicate_Rows"].sum()
    ),
    "total_missing_values": int(
        audit_df["Missing_Values_Total"].sum()
    ),
    "total_invalid_ohlc": int(
        audit_df["Invalid_OHLC"].sum()
    ),
    "total_non_positive_prices": int(
        audit_df["Non_Positive_Prices"].sum()
    ),
    "total_negative_volume": int(
        audit_df["Negative_Volume"].sum()
    ),
    "total_zero_volume_days": int(
        audit_df["Zero_Volume_Days"].sum()
    ),
    "columns_by_ticker": column_map,
}

with open(
    OUTPUT_DIR / "market_data_quality_summary.json",
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        summary,
        f,
        indent=4,
        default=str
    )


# =========================================================
# PRINT SUMMARY
# =========================================================

print("\n" + "=" * 65)
print("MARKET DATA QUALITY AUDIT SUMMARY")
print("=" * 65)

print(f"Files: {summary['total_files']}")
print(f"Rows: {summary['total_rows']:,}")

print(
    f"Same rows: "
    f"{summary['all_tickers_same_rows']}"
)

print(
    f"Same start date: "
    f"{summary['all_tickers_same_start_date']}"
)

print(
    f"Same end date: "
    f"{summary['all_tickers_same_end_date']}"
)

print(
    f"All calendars match SPY: "
    f"{summary['all_calendars_match_spy']}"
)

print(
    f"Duplicate dates: "
    f"{summary['total_duplicate_dates']}"
)

print(
    f"Duplicate rows: "
    f"{summary['total_duplicate_rows']}"
)

print(
    f"Missing values: "
    f"{summary['total_missing_values']}"
)

print(
    f"Invalid OHLC: "
    f"{summary['total_invalid_ohlc']}"
)

print(
    f"Non-positive prices: "
    f"{summary['total_non_positive_prices']}"
)

print(
    f"Negative volume: "
    f"{summary['total_negative_volume']}"
)

print(
    f"Zero-volume days: "
    f"{summary['total_zero_volume_days']:,}"
)

print("\nAudit reports saved successfully.")