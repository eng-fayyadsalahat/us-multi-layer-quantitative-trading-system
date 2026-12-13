from pathlib import Path
import json

import numpy as np
import pandas as pd


# =========================================================
# PATHS
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

RAW_DIR = PROJECT_ROOT / "data" / "raw" / "economic" / "treasury_dts"
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed" / "economic"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# =========================================================
# DATASET CONFIGURATION
# =========================================================

DATASETS = {
    "operating_cash_balance": {
        "file": RAW_DIR / "operating_cash_balance.csv",
        "date_column": "record_date",
        "required_key_columns": [
            "record_date",
            "account_type",
            "table_nbr",
            "src_line_nbr",
        ],
        "composite_key": [
            "record_date",
            "account_type",
            "table_nbr",
            "src_line_nbr",
        ],
        "numeric_columns": [
            "close_today_bal",
            "open_today_bal",
            "open_month_bal",
            "open_fiscal_year_bal",
        ],
    },

    "deposits_withdrawals_operating_cash": {
        "file": RAW_DIR / "deposits_withdrawals_operating_cash.csv",
        "date_column": "record_date",
        "required_key_columns": [
            "record_date",
            "account_type",
            "transaction_type",
            "table_nbr",
            "src_line_nbr",
        ],
        "composite_key": [
            "record_date",
            "account_type",
            "transaction_type",
            "transaction_catg",
            "table_nbr",
            "src_line_nbr",
        ],
        "numeric_columns": [
            "transaction_today_amt",
            "transaction_mtd_amt",
            "transaction_fytd_amt",
        ],
    },
}


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def load_dataset(path):
    """Load source data without modifying original values."""
    return pd.read_csv(path, dtype="string")


def get_numeric_audit(df, columns):
    """Audit missing, invalid, infinite and negative numeric values."""

    results = []

    for col in columns:
        if col not in df.columns:
            results.append({
                "Column": col,
                "Missing": None,
                "Invalid_Numeric": None,
                "Infinite": None,
                "Negative": None,
                "Status": "Column_Missing",
            })
            continue

        raw = df[col].str.strip()
        numeric = pd.to_numeric(raw, errors="coerce")

        missing_count = int(raw.isna().sum() + raw.eq("").sum())

        invalid_count = int(
            (raw.notna() & raw.ne("") & numeric.isna()).sum()
        )

        infinite_count = int(
            np.isinf(numeric.dropna()).sum()
        )

        negative_count = int((numeric < 0).sum())

        results.append({
            "Column": col,
            "Missing": missing_count,
            "Invalid_Numeric": invalid_count,
            "Infinite": infinite_count,
            "Negative": negative_count,
            "Status": "Success" if invalid_count == 0 and infinite_count == 0
                      else "Warning",
        })

    return results


def audit_dataset(name, config):
    """Run quality checks on one Treasury dataset."""

    path = config["file"]

    if not path.exists():
        return {
            "Dataset": name,
            "Status": "Failed",
            "Rows": 0,
            "Columns": 0,
            "Issues": ["File does not exist"],
        }, None, []

    df = load_dataset(path)

    date_col = config["date_column"]
    required_keys = config["required_key_columns"]
    composite_key = config["composite_key"]

    issues = []

    # -----------------------------------------------------
    # Basic structure
    # -----------------------------------------------------

    rows = len(df)
    columns = len(df.columns)

    missing_columns = [
        col for col in required_keys + config["numeric_columns"]
        if col not in df.columns
    ]

    if missing_columns:
        issues.append(f"Missing columns: {missing_columns}")

    # -----------------------------------------------------
    # Date audit
    # -----------------------------------------------------

    dates = pd.to_datetime(df[date_col], errors="coerce")

    invalid_dates = int(dates.isna().sum())

    unique_dates = int(dates.nunique())

    date_duplicates = int(rows - unique_dates)

    if invalid_dates:
        issues.append(f"Invalid dates: {invalid_dates}")

    # -----------------------------------------------------
    # Exact duplicate rows
    # -----------------------------------------------------

    exact_duplicates = int(df.duplicated().sum())

    if exact_duplicates:
        issues.append(f"Exact duplicate rows: {exact_duplicates}")

    # -----------------------------------------------------
    # Required key fields
    # -----------------------------------------------------

    missing_required_keys = {}

    for col in required_keys:
        if col not in df.columns:
            continue

        count = int(
            df[col].isna().sum() + df[col].eq("").sum()
        )

        missing_required_keys[col] = count

        if count > 0:
            issues.append(
                f"Missing required key values in {col}: {count}"
            )

    # -----------------------------------------------------
    # Composite key duplicates
    # -----------------------------------------------------

    available_key_columns = [
        col for col in composite_key if col in df.columns
    ]

    if len(available_key_columns) == len(composite_key):
        composite_duplicates = int(
            df.duplicated(subset=composite_key).sum()
        )
    else:
        composite_duplicates = None

    if composite_duplicates:
        issues.append(
            f"Duplicate composite keys: {composite_duplicates}"
        )

    # -----------------------------------------------------
    # Numeric audit
    # -----------------------------------------------------

    numeric_results = get_numeric_audit(
        df,
        config["numeric_columns"],
    )

    numeric_missing_total = sum(
        item["Missing"] or 0 for item in numeric_results
    )

    invalid_numeric_total = sum(
        item["Invalid_Numeric"] or 0 for item in numeric_results
    )

    infinite_total = sum(
        item["Infinite"] or 0 for item in numeric_results
    )

    if invalid_numeric_total:
        issues.append(
            f"Invalid numeric values: {invalid_numeric_total}"
        )

    if infinite_total:
        issues.append(
            f"Infinite numeric values: {infinite_total}"
        )

    # Missing numeric values are reported but not automatically
    # treated as errors. Some are expected due to DTS schema changes.

    status = "Warning" if issues else "Success"

    result = {
        "Dataset": name,
        "Status": status,
        "Rows": rows,
        "Columns": columns,
        "Unique_Dates": unique_dates,
        "Duplicate_Dates": date_duplicates,
        "Invalid_Dates": invalid_dates,
        "Exact_Duplicate_Rows": exact_duplicates,
        "Duplicate_Composite_Keys": composite_duplicates,
        "Missing_Numeric_Values": numeric_missing_total,
        "Invalid_Numeric_Values": invalid_numeric_total,
        "Infinite_Numeric_Values": infinite_total,
        "Missing_Required_Key_Fields": sum(
            missing_required_keys.values()
        ),
        "Date_Min": (
            dates.min().strftime("%Y-%m-%d")
            if dates.notna().any() else None
        ),
        "Date_Max": (
            dates.max().strftime("%Y-%m-%d")
            if dates.notna().any() else None
        ),
        "Issues": "; ".join(issues) if issues else "None",
    }

    # Detailed missing-key report
    key_report = []

    for col, count in missing_required_keys.items():
        key_report.append({
            "Dataset": name,
            "Column": col,
            "Missing_Values": count,
        })

    return result, df, numeric_results, key_report


# =========================================================
# TGA CLOSING BALANCE AUDIT
# =========================================================

def audit_tga_closing_balance(df):
    """
    Extract the official TGA closing balance.

    Since the April 2022 DTS structural change, the closing
    balance is stored in open_today_bal for the account type
    'Treasury General Account (TGA) Closing Balance'.
    """

    required_columns = [
        "record_date",
        "account_type",
        "open_today_bal",
    ]

    for col in required_columns:
        if col not in df.columns:
            raise ValueError(
                f"Missing required TGA column: {col}"
            )

    tga = df[
        df["account_type"].str.strip()
        == "Treasury General Account (TGA) Closing Balance"
    ].copy()

    tga["record_date"] = pd.to_datetime(
        tga["record_date"],
        errors="coerce",
    )

    tga["TGA_Closing_Balance"] = pd.to_numeric(
        tga["open_today_bal"],
        errors="coerce",
    )

    tga = tga.sort_values("record_date")

    missing_balance = int(
        tga["TGA_Closing_Balance"].isna().sum()
    )

    duplicate_dates = int(
        tga["record_date"].duplicated().sum()
    )

    report = {
        "Rows": len(tga),
        "Unique_Dates": int(tga["record_date"].nunique()),
        "Missing_TGA_Closing_Balance": missing_balance,
        "Duplicate_Dates": duplicate_dates,
        "First_Date": (
            tga["record_date"].min().strftime("%Y-%m-%d")
            if not tga.empty else None
        ),
        "Last_Date": (
            tga["record_date"].max().strftime("%Y-%m-%d")
            if not tga.empty else None
        ),
        "Balance_Source": "open_today_bal",
        "Status": (
            "Success"
            if missing_balance == 0 and duplicate_dates == 0
            else "Warning"
        ),
    }

    return report, tga


# =========================================================
# MAIN
# =========================================================

def main():

    print("=" * 70)
    print("US TREASURY DAILY TREASURY STATEMENT QUALITY AUDIT")
    print("=" * 70)

    audit_results = []
    numeric_reports = []
    key_reports = []

    loaded_datasets = {}

    for name, config in DATASETS.items():

        print(f"\nAuditing: {name}")

        output = audit_dataset(name, config)

        result = output[0]
        audit_results.append(result)

        if len(output) >= 3 and output[1] is not None:
            loaded_datasets[name] = output[1]
            numeric_results = output[2]

            for item in numeric_results:
                numeric_reports.append({
                    "Dataset": name,
                    **item,
                })

            if len(output) >= 4:
                key_reports.extend(output[3])

        print(f"Status: {result['Status']}")
        print(f"Rows: {result['Rows']:,}")
        print(f"Columns: {result['Columns']:,}")
        print(f"Unique dates: {result.get('Unique_Dates', 0):,}")
        print(
            f"Duplicate dates: "
            f"{result.get('Duplicate_Dates', 0):,}"
        )
        print(
            f"Exact duplicate rows: "
            f"{result.get('Exact_Duplicate_Rows', 0):,}"
        )
        print(
            f"Duplicate composite keys: "
            f"{result.get('Duplicate_Composite_Keys', 0) or 0:,}"
        )
        print(
            f"Missing numeric values: "
            f"{result.get('Missing_Numeric_Values', 0):,}"
        )

        if result["Issues"] != "None":
            print(f"Issues: {result['Issues']}")

    # -----------------------------------------------------
    # TGA audit
    # -----------------------------------------------------

    tga_report = None

    if "operating_cash_balance" in loaded_datasets:

        print("\n" + "=" * 70)
        print("TGA CLOSING BALANCE AUDIT")
        print("=" * 70)

        tga_report, tga_data = audit_tga_closing_balance(
            loaded_datasets["operating_cash_balance"]
        )

        for key, value in tga_report.items():
            print(f"{key}: {value}")

        tga_data.to_csv(
            OUTPUT_DIR / "treasury_tga_closing_balance_audit.csv",
            index=False,
        )

    # -----------------------------------------------------
    # Save reports
    # -----------------------------------------------------

    audit_df = pd.DataFrame(audit_results)
    audit_df.to_csv(
        OUTPUT_DIR / "treasury_dts_quality_audit.csv",
        index=False,
    )

    numeric_df = pd.DataFrame(numeric_reports)
    numeric_df.to_csv(
        OUTPUT_DIR / "treasury_dts_numeric_audit.csv",
        index=False,
    )

    key_df = pd.DataFrame(key_reports)
    key_df.to_csv(
        OUTPUT_DIR / "treasury_dts_key_audit.csv",
        index=False,
    )

    # -----------------------------------------------------
    # Overall summary
    # -----------------------------------------------------

    total_rows = sum(
        item["Rows"] for item in audit_results
    )

    successful = sum(
        item["Status"] == "Success"
        for item in audit_results
    )

    warnings = sum(
        item["Status"] == "Warning"
        for item in audit_results
    )

    failed = sum(
        item["Status"] == "Failed"
        for item in audit_results
    )

    summary = {
        "Datasets": len(audit_results),
        "Successful": successful,
        "Warnings": warnings,
        "Failed": failed,
        "Total_Rows": total_rows,
        "Exact_Duplicate_Rows": sum(
            item.get("Exact_Duplicate_Rows", 0)
            for item in audit_results
        ),
        "Duplicate_Composite_Keys": sum(
            item.get("Duplicate_Composite_Keys") or 0
            for item in audit_results
        ),
        "Missing_Numeric_Values": sum(
            item.get("Missing_Numeric_Values", 0)
            for item in audit_results
        ),
        "TGA_Closing_Balance_Audit": tga_report,
    }

    with open(
        OUTPUT_DIR / "treasury_dts_quality_summary.json",
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(summary, file, indent=4)

    print("\n" + "=" * 70)
    print("TREASURY DTS QUALITY AUDIT SUMMARY")
    print("=" * 70)

    print(f"Datasets: {summary['Datasets']}")
    print(f"Successful: {successful}")
    print(f"Warnings: {warnings}")
    print(f"Failed: {failed}")
    print(f"Total rows: {total_rows:,}")
    print(
        f"Exact duplicate rows: "
        f"{summary['Exact_Duplicate_Rows']:,}"
    )
    print(
        f"Duplicate composite keys: "
        f"{summary['Duplicate_Composite_Keys']:,}"
    )
    print(
        f"Missing numeric values: "
        f"{summary['Missing_Numeric_Values']:,}"
    )

    print("\nReports saved to:")
    print(OUTPUT_DIR)


if __name__ == "__main__":
    main()