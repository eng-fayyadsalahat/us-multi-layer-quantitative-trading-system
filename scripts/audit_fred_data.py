from pathlib import Path
import json

import numpy as np
import pandas as pd


# =========================================================
# PATHS AND CONFIGURATION
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_DIR = PROJECT_ROOT / "data" / "raw" / "economic" / "fred"
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed" / "economic"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

START_DATE = pd.Timestamp("2021-12-01")
END_DATE = pd.Timestamp("2026-12-01")  # Exclusive

FRED_SERIES = {
    "DFF": "Federal Funds Effective Rate",
    "CPIAUCSL": "Consumer Price Index",
    "CPILFESL": "Core CPI",
    "UNRATE": "Unemployment Rate",
    "PAYEMS": "Nonfarm Payrolls",
    "DGS10": "10-Year Treasury Yield",
    "DGS2": "2-Year Treasury Yield",
    "DGS3MO": "3-Month Treasury Yield",
    "VIXCLS": "CBOE Volatility Index",
    "INDPRO": "Industrial Production",
    "UMCSENT": "Consumer Sentiment",
    "M2SL": "M2 Money Stock",
    "USREC": "Recession Indicator",
    "NFCI": "Financial Conditions Index",
    "BAMLH0A0HYM2": "High Yield Credit Spread",
}

REQUIRED_COLUMNS = [
    "observation_date",
    "value",
    "realtime_start",
    "realtime_end",
]


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def calculate_frequency(date_series):
    """Estimate observation frequency from date intervals."""

    dates = date_series.dropna().sort_values().drop_duplicates()

    if len(dates) < 2:
        return "Insufficient data"

    median_gap = dates.diff().dt.days.dropna().median()

    if median_gap <= 1.5:
        return "Daily"

    if median_gap <= 8:
        return "Weekly"

    if median_gap <= 35:
        return "Monthly"

    if median_gap <= 100:
        return "Quarterly"

    return "Irregular"


def safe_date_conversion(series):
    """Convert a date column without stopping the audit."""

    return pd.to_datetime(series, errors="coerce")


def check_file(series_id, description):
    """Audit one FRED series and return a detailed result."""

    file_path = RAW_DIR / f"{series_id}.csv"

    result = {
        "Series_ID": series_id,
        "Description": description,
        "File_Exists": file_path.exists(),
        "Status": "Failed",
        "Rows": 0,
        "Valid_Observations": 0,
        "Missing_Values": 0,
        "Missing_Value_Pct": None,
        "Duplicate_Dates": 0,
        "Invalid_Observation_Dates": 0,
        "Invalid_Realtime_Start": 0,
        "Invalid_Realtime_End": 0,
        "Invalid_Realtime_Ranges": 0,
        "Non_Numeric_Values": 0,
        "Infinite_Values": 0,
        "Out_Of_Range_Dates": 0,
        "Start_Date": None,
        "End_Date": None,
        "Frequency": None,
        "Required_Columns_OK": False,
        "Issues": "",
    }

    issues = []

    if not file_path.exists():
        result["Issues"] = "CSV file not found"
        return result

    try:
        df = pd.read_csv(file_path)

        result["Rows"] = len(df)

        # -------------------------------------------------
        # Required columns
        # -------------------------------------------------

        missing_columns = [
            col for col in REQUIRED_COLUMNS
            if col not in df.columns
        ]

        if missing_columns:
            issues.append(
                "Missing columns: " + ", ".join(missing_columns)
            )
            result["Issues"] = " | ".join(issues)
            return result

        result["Required_Columns_OK"] = True

        # -------------------------------------------------
        # Observation dates
        # -------------------------------------------------

        df["observation_date"] = safe_date_conversion(
            df["observation_date"]
        )

        invalid_dates = df["observation_date"].isna()

        result["Invalid_Observation_Dates"] = int(
            invalid_dates.sum()
        )

        valid_dates = df["observation_date"].dropna()

        if not valid_dates.empty:
            result["Start_Date"] = valid_dates.min().strftime("%Y-%m-%d")
            result["End_Date"] = valid_dates.max().strftime("%Y-%m-%d")

        # Duplicate dates
        result["Duplicate_Dates"] = int(
            df.loc[~invalid_dates, "observation_date"]
            .duplicated()
            .sum()
        )

        # Expected date range
        result["Out_Of_Range_Dates"] = int(
            (
                (df["observation_date"] < START_DATE)
                | (df["observation_date"] >= END_DATE)
            ).fillna(False).sum()
        )

        # Frequency
        result["Frequency"] = calculate_frequency(
            df["observation_date"]
        )

        # -------------------------------------------------
        # Values
        # -------------------------------------------------

        original_values = df["value"]

        numeric_values = pd.to_numeric(
            original_values,
            errors="coerce"
        )

        # "." and empty values are legitimate missing values
        missing_values = original_values.isna() | (
            original_values.astype(str).str.strip().isin(["", "."])
        )

        non_numeric = (
            numeric_values.isna() & ~missing_values
        )

        result["Missing_Values"] = int(missing_values.sum())
        result["Non_Numeric_Values"] = int(non_numeric.sum())

        infinite_values = np.isinf(
            numeric_values.dropna().to_numpy(dtype=float)
        )

        result["Infinite_Values"] = int(infinite_values.sum())

        result["Valid_Observations"] = int(
            numeric_values.notna().sum()
        )

        if result["Rows"] > 0:
            result["Missing_Value_Pct"] = round(
                result["Missing_Values"] / result["Rows"] * 100,
                4
            )

        # -------------------------------------------------
        # ALFRED / REALTIME DATE FIELDS
        # -------------------------------------------------

        realtime_start_raw = df["realtime_start"].astype("string").str.strip()
        realtime_end_raw = df["realtime_end"].astype("string").str.strip()

        # 9999-12-31 is a valid FRED open-ended date marker.
        OPEN_ENDED_DATE = "9999-12-31"

        df["realtime_start"] = pd.to_datetime(
            realtime_start_raw,
            errors="coerce"
        )

        realtime_end_is_open = realtime_end_raw.eq(OPEN_ENDED_DATE)

        df["realtime_end"] = pd.to_datetime(
            realtime_end_raw.where(~realtime_end_is_open),
            errors="coerce"
        )

        result["Invalid_Realtime_Start"] = int(
            df["realtime_start"].isna().sum()
        )

        result["Invalid_Realtime_End"] = int(
            (df["realtime_end"].isna() & ~realtime_end_is_open).sum()
        )

        invalid_ranges = (
            df["realtime_start"].notna()
            & df["realtime_end"].notna()
            & (df["realtime_start"] > df["realtime_end"])
        )

        result["Invalid_Realtime_Ranges"] = int(
            invalid_ranges.sum()
        )

        df["realtime_start"] = safe_date_conversion(
            df["realtime_start"]
        )

        df["realtime_end"] = safe_date_conversion(
            df["realtime_end"]
        )

        result["Invalid_Realtime_Start"] = int(
            df["realtime_start"].isna().sum()
        )

        result["Invalid_Realtime_End"] = int(
            df["realtime_end"].isna().sum()
        )

        invalid_ranges = (
            df["realtime_start"].notna()
            & df["realtime_end"].notna()
            & (df["realtime_start"] > df["realtime_end"])
        )

        result["Invalid_Realtime_Ranges"] = int(
            invalid_ranges.sum()
        )

        # -------------------------------------------------
        # Chronological order
        # -------------------------------------------------

        valid_date_order = df["observation_date"].dropna()

        if not valid_date_order.is_monotonic_increasing:
            issues.append("Observation dates are not chronological")

        # -------------------------------------------------
        # Issues summary
        # -------------------------------------------------

        if result["Invalid_Observation_Dates"] > 0:
            issues.append("Invalid observation dates")

        if result["Duplicate_Dates"] > 0:
            issues.append("Duplicate observation dates")

        if result["Out_Of_Range_Dates"] > 0:
            issues.append("Dates outside expected range")

        if result["Non_Numeric_Values"] > 0:
            issues.append("Non-numeric values")

        if result["Infinite_Values"] > 0:
            issues.append("Infinite values")

        if result["Invalid_Realtime_Start"] > 0:
            issues.append("Invalid realtime_start dates")

        if result["Invalid_Realtime_End"] > 0:
            issues.append("Invalid realtime_end dates")

        if result["Invalid_Realtime_Ranges"] > 0:
            issues.append("Invalid realtime date ranges")

        result["Issues"] = " | ".join(issues) if issues else "None"

        result["Status"] = (
            "Success" if not issues else "Warning"
        )

        return result

    except Exception as exc:
        result["Issues"] = f"Audit error: {str(exc)}"
        return result


# =========================================================
# MAIN AUDIT
# =========================================================

def main():

    print("=" * 70)
    print("FRED ECONOMIC DATA QUALITY AUDIT")
    print("=" * 70)

    print(f"Series count: {len(FRED_SERIES)}")
    print(f"Raw directory: {RAW_DIR}")
    print(f"Output directory: {OUTPUT_DIR}")

    if not RAW_DIR.exists():
        raise FileNotFoundError(
            f"FRED data directory not found: {RAW_DIR}"
        )

    results = []

    for index, (series_id, description) in enumerate(
        FRED_SERIES.items(), start=1
    ):

        print("\n" + "-" * 60)
        print(f"[{index}/{len(FRED_SERIES)}] Auditing {series_id}")

        result = check_file(series_id, description)
        results.append(result)

        print(f"Status: {result['Status']}")
        print(f"Rows: {result['Rows']:,}")
        print(
            f"Valid observations: "
            f"{result['Valid_Observations']:,}"
        )
        print(f"Missing values: {result['Missing_Values']:,}")
        print(f"Duplicate dates: {result['Duplicate_Dates']:,}")
        print(f"Frequency: {result['Frequency']}")

        if result["Issues"] != "None":
            print(f"Issues: {result['Issues']}")

    # -----------------------------------------------------
    # Detailed report
    # -----------------------------------------------------

    audit_df = pd.DataFrame(results)

    audit_path = (
        OUTPUT_DIR / "fred_data_quality_audit.csv"
    )

    audit_df.to_csv(audit_path, index=False)

    # -----------------------------------------------------
    # Summary
    # -----------------------------------------------------

    total_series = len(audit_df)

    successful = int(
        (audit_df["Status"] == "Success").sum()
    )

    warnings = int(
        (audit_df["Status"] == "Warning").sum()
    )

    failed = int(
        (audit_df["Status"] == "Failed").sum()
    )

    summary = {
        "audit_name": "FRED Economic Data Quality Audit",
        "audit_date": pd.Timestamp.now().isoformat(),
        "expected_series": total_series,
        "successful_series": successful,
        "warning_series": warnings,
        "failed_series": failed,
        "total_rows": int(audit_df["Rows"].sum()),
        "total_valid_observations": int(
            audit_df["Valid_Observations"].sum()
        ),
        "total_missing_values": int(
            audit_df["Missing_Values"].sum()
        ),
        "total_duplicate_dates": int(
            audit_df["Duplicate_Dates"].sum()
        ),
        "total_invalid_observation_dates": int(
            audit_df["Invalid_Observation_Dates"].sum()
        ),
        "total_non_numeric_values": int(
            audit_df["Non_Numeric_Values"].sum()
        ),
        "total_infinite_values": int(
            audit_df["Infinite_Values"].sum()
        ),
        "all_series_files_exist": bool(
            audit_df["File_Exists"].all()
        ),
        "all_required_columns_present": bool(
            audit_df["Required_Columns_OK"].all()
        ),
        "series_results": results,
    }

    summary_path = (
        OUTPUT_DIR / "fred_data_quality_summary.json"
    )

    with open(summary_path, "w", encoding="utf-8") as file:
        json.dump(
            summary,
            file,
            indent=4,
            ensure_ascii=False
        )

    # -----------------------------------------------------
    # Final output
    # -----------------------------------------------------

    print("\n" + "=" * 70)
    print("FRED DATA QUALITY AUDIT SUMMARY")
    print("=" * 70)

    print(f"Total series: {total_series}")
    print(f"Successful: {successful}")
    print(f"Warnings: {warnings}")
    print(f"Failed: {failed}")

    print(f"Total rows: {summary['total_rows']:,}")
    print(
        "Valid observations: "
        f"{summary['total_valid_observations']:,}"
    )
    print(
        "Missing values: "
        f"{summary['total_missing_values']:,}"
    )
    print(
        "Duplicate dates: "
        f"{summary['total_duplicate_dates']:,}"
    )

    print("\nReports saved:")
    print(audit_path)
    print(summary_path)

    print("\n" + "=" * 70)

    if failed == 0 and warnings == 0:
        print("SUCCESS: All FRED series passed the audit.")
    elif failed == 0:
        print("COMPLETED: Audit finished with warnings.")
    else:
        print("ATTENTION: Some FRED series failed the audit.")

    print("=" * 70)


if __name__ == "__main__":
    main()