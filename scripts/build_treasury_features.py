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

OUTPUT_FILE = OUTPUT_DIR / "treasury_daily_features.csv"

AUDIT_FILE = OUTPUT_DIR / "treasury_features_audit.json"


# =========================================================
# SOURCE FILES
# =========================================================

BALANCE_FILE = RAW_DIR / "operating_cash_balance.csv"

TRANSACTIONS_FILE = RAW_DIR / "deposits_withdrawals_operating_cash.csv"


# =========================================================
# ACCOUNT TYPES
# =========================================================

TGA_CLOSING_ACCOUNT = (
    "Treasury General Account (TGA) Closing Balance"
)

TGA_DEPOSITS_ACCOUNT = (
    "Treasury General Account Total Deposits"
)

TGA_WITHDRAWALS_ACCOUNT = (
    "Treasury General Account Total Withdrawals"
)


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def load_csv(path):
    """Load CSV while preserving source values."""
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    return pd.read_csv(path)


def convert_numeric(series):
    """Convert numeric values safely."""
    return pd.to_numeric(
        series.astype("string").str.replace(",", "", regex=False),
        errors="coerce",
    )


def prepare_daily_series(df, date_column, value_column, name):
    """Prepare and validate one daily time series."""

    result = df[[date_column, value_column]].copy()

    result[date_column] = pd.to_datetime(
        result[date_column],
        errors="coerce",
    )

    result[value_column] = convert_numeric(
        result[value_column]
    )

    if result[date_column].isna().any():
        raise ValueError(f"{name}: Invalid dates found.")

    if result[value_column].isna().any():
        raise ValueError(f"{name}: Missing or invalid values found.")

    duplicates = result[date_column].duplicated().sum()

    if duplicates:
        raise ValueError(
            f"{name}: {duplicates} duplicate dates found."
        )

    result = result.sort_values(date_column)

    return result


# =========================================================
# 1. BUILD TGA CLOSING BALANCE
# =========================================================

def build_tga_balance():

    print("\nBuilding TGA closing balance...")

    df = load_csv(BALANCE_FILE)

    tga = df[
        df["account_type"].astype("string").str.strip()
        == TGA_CLOSING_ACCOUNT
    ].copy()

    if tga.empty:
        raise ValueError("No TGA closing balance records found.")

    # Official post-April-2022 source field:
    # open_today_bal contains the TGA closing balance.

    tga = tga.rename(
        columns={
            "open_today_bal": "TGA_Closing_Balance"
        }
    )

    tga = prepare_daily_series(
        tga,
        date_column="record_date",
        value_column="TGA_Closing_Balance",
        name="TGA closing balance",
    )

    tga = tga.rename(
        columns={
            "record_date": "Publication_Date"
        }
    )

    print(f"TGA records: {len(tga):,}")
    print(
        "Date range:",
        tga["Publication_Date"].min().date(),
        "to",
        tga["Publication_Date"].max().date(),
    )

    return tga


# =========================================================
# 2. BUILD DAILY DEPOSITS AND WITHDRAWALS
# =========================================================

def build_tga_flows():

    print("\nBuilding TGA deposits and withdrawals...")

    df = load_csv(TRANSACTIONS_FILE)

    df["account_type"] = (
        df["account_type"].astype("string").str.strip()
    )

    # Select only official total rows.
    # Do NOT combine these with detailed transaction rows.

    deposits = df[
        df["account_type"] == TGA_DEPOSITS_ACCOUNT
    ].copy()

    withdrawals = df[
        df["account_type"] == TGA_WITHDRAWALS_ACCOUNT
    ].copy()

    if deposits.empty:
        raise ValueError("No TGA total deposits records found.")

    if withdrawals.empty:
        raise ValueError("No TGA total withdrawals records found.")

    # Validate transaction types.

    invalid_deposits = (
        deposits["transaction_type"].astype("string") != "Deposits"
    ).sum()

    invalid_withdrawals = (
        withdrawals["transaction_type"].astype("string") != "Withdrawals"
    ).sum()

    if invalid_deposits:
        raise ValueError(
            f"Unexpected transaction types in deposits: "
            f"{invalid_deposits}"
        )

    if invalid_withdrawals:
        raise ValueError(
            f"Unexpected transaction types in withdrawals: "
            f"{invalid_withdrawals}"
        )

    # Prepare deposits.

    deposits = deposits.rename(
        columns={
            "transaction_today_amt": "Total_Deposits"
        }
    )

    deposits = prepare_daily_series(
        deposits,
        date_column="record_date",
        value_column="Total_Deposits",
        name="TGA deposits",
    )

    deposits = deposits.rename(
        columns={
            "record_date": "Publication_Date"
        }
    )

    # Prepare withdrawals.

    withdrawals = withdrawals.rename(
        columns={
            "transaction_today_amt": "Total_Withdrawals"
        }
    )

    withdrawals = prepare_daily_series(
        withdrawals,
        date_column="record_date",
        value_column="Total_Withdrawals",
        name="TGA withdrawals",
    )

    withdrawals = withdrawals.rename(
        columns={
            "record_date": "Publication_Date"
        }
    )

    # Merge daily totals.

    flows = deposits.merge(
        withdrawals,
        on="Publication_Date",
        how="outer",
        validate="one_to_one",
    )

    if flows.isna().any().any():
        raise ValueError(
            "Missing deposits or withdrawals after merging."
        )

    flows = flows.sort_values("Publication_Date")

    # Net flow: deposits minus withdrawals.

    flows["Net_TGA_Flow"] = (
        flows["Total_Deposits"]
        - flows["Total_Withdrawals"]
    )

    print(f"Deposit records: {len(deposits):,}")
    print(f"Withdrawal records: {len(withdrawals):,}")
    print(f"Combined flow records: {len(flows):,}")

    return flows


# =========================================================
# 3. MERGE TREASURY DATASETS
# =========================================================

def merge_treasury_data(balance, flows):

    print("\nMerging Treasury datasets...")

    df = balance.merge(
        flows,
        on="Publication_Date",
        how="outer",
        validate="one_to_one",
    )

    df = df.sort_values("Publication_Date").reset_index(drop=True)

    # We require both balance and flow information for
    # each date in this initial feature dataset.

    missing_report = df[
        [
            "TGA_Closing_Balance",
            "Total_Deposits",
            "Total_Withdrawals",
            "Net_TGA_Flow",
        ]
    ].isna().sum()

    if missing_report.any():
        raise ValueError(
            "Missing values detected after merging:\n"
            + missing_report.to_string()
        )

    if df["Publication_Date"].duplicated().any():
        raise ValueError("Duplicate publication dates found.")

    return df


# =========================================================
# 4. FEATURE ENGINEERING
# =========================================================

def create_features(df):

    print("\nCreating Treasury features...")

    df = df.sort_values("Publication_Date").copy()

    # -----------------------------------------------------
    # TGA balance changes
    # -----------------------------------------------------

    df["TGA_Daily_Change"] = (
        df["TGA_Closing_Balance"].diff(1)
    )

    df["TGA_Pct_Change"] = (
        df["TGA_Closing_Balance"].pct_change(fill_method=None)
        * 100
    )

    # -----------------------------------------------------
    # Multi-period balance changes
    # -----------------------------------------------------

    df["TGA_Change_5D"] = (
        df["TGA_Closing_Balance"].diff(5)
    )

    df["TGA_Change_20D"] = (
        df["TGA_Closing_Balance"].diff(20)
    )

    df["TGA_Change_5D_Pct"] = (
        df["TGA_Closing_Balance"].pct_change(
            periods=5,
            fill_method=None,
        ) * 100
    )

    df["TGA_Change_20D_Pct"] = (
        df["TGA_Closing_Balance"].pct_change(
            periods=20,
            fill_method=None,
        ) * 100
    )

    # -----------------------------------------------------
    # Net flow features
    # -----------------------------------------------------

    df["Net_TGA_Flow_5D"] = (
        df["Net_TGA_Flow"].rolling(
            window=5,
            min_periods=5,
        ).sum()
    )

    df["Net_TGA_Flow_20D"] = (
        df["Net_TGA_Flow"].rolling(
            window=20,
            min_periods=20,
        ).sum()
    )

    # -----------------------------------------------------
    # Deposit / withdrawal features
    # -----------------------------------------------------

    df["Deposits_5D"] = (
        df["Total_Deposits"].rolling(
            window=5,
            min_periods=5,
        ).sum()
    )

    df["Withdrawals_5D"] = (
        df["Total_Withdrawals"].rolling(
            window=5,
            min_periods=5,
        ).sum()
    )

    df["Deposits_20D"] = (
        df["Total_Deposits"].rolling(
            window=20,
            min_periods=20,
        ).sum()
    )

    df["Withdrawals_20D"] = (
        df["Total_Withdrawals"].rolling(
            window=20,
            min_periods=20,
        ).sum()
    )

    return df


# =========================================================
# 5. FINAL VALIDATION
# =========================================================

def validate_features(df):

    print("\nValidating final Treasury features...")

    if df.empty:
        raise ValueError("Final dataset is empty.")

    if df["Publication_Date"].duplicated().any():
        raise ValueError("Duplicate publication dates found.")

    if not df["Publication_Date"].is_monotonic_increasing:
        raise ValueError("Dates are not sorted.")

    # Check the main accounting identity.

    expected_net_flow = (
        df["Total_Deposits"] - df["Total_Withdrawals"]
    )

    net_flow_difference = (
        df["Net_TGA_Flow"] - expected_net_flow
    ).abs().max()

    if net_flow_difference != 0:
        raise ValueError("Net TGA flow calculation mismatch.")

    # Check infinite values safely.

    numeric_df = df.select_dtypes(include="number")

    numeric_array = numeric_df.to_numpy(
        dtype="float64",
        na_value=np.nan,
    )

    infinite_values = int(
        np.isinf(numeric_array).sum()
    )

    if infinite_values:
        raise ValueError(
            f"Infinite values detected: {infinite_values}"
        )
    # Missing values in rolling features are expected
    # during the initial lookback period.

    missing_features = df.isna().sum()

    print("\nMissing values by feature:")
    print(missing_features[missing_features > 0].to_string())

    return {
        "Rows": int(len(df)),
        "Columns": int(len(df.columns)),
        "Duplicate_Publication_Dates": int(
            df["Publication_Date"].duplicated().sum()
        ),
        "Infinite_Values": infinite_values,
        "Net_Flow_Max_Absolute_Difference": float(
            net_flow_difference
        ),
        "Date_Min": df["Publication_Date"].min().strftime("%Y-%m-%d"),
        "Date_Max": df["Publication_Date"].max().strftime("%Y-%m-%d"),
        "Missing_Values_By_Column": {
            col: int(count)
            for col, count in missing_features.items()
            if count > 0
        },
        "Status": "Success",
    }


# =========================================================
# MAIN
# =========================================================

def main():

    print("=" * 75)
    print("TREASURY DTS FEATURE ENGINEERING")
    print("=" * 75)

    balance = build_tga_balance()

    flows = build_tga_flows()

    df = merge_treasury_data(
        balance,
        flows,
    )

    df = create_features(df)

    audit = validate_features(df)

    # Save final dataset.

    df.to_csv(
        OUTPUT_FILE,
        index=False,
    )

    with open(
        AUDIT_FILE,
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            audit,
            file,
            indent=4,
        )

    print("\n" + "=" * 75)
    print("TREASURY FEATURE ENGINEERING SUMMARY")
    print("=" * 75)

    print(f"Status: {audit['Status']}")
    print(f"Rows: {audit['Rows']:,}")
    print(f"Columns: {audit['Columns']:,}")
    print(f"Date range: {audit['Date_Min']} to {audit['Date_Max']}")

    print("\nFinal columns:")
    print(df.columns.tolist())

    print("\nFirst 5 records:")
    print(df.head().to_string(index=False))

    print("\nSaved files:")
    print(OUTPUT_FILE)
    print(AUDIT_FILE)


if __name__ == "__main__":
    main()