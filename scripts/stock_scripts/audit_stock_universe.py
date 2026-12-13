from pathlib import Path

import pandas as pd


# =========================================================
# PATHS
# =========================================================

INPUT_FILE = Path(
    "data/processed/us_stock_universe_validated.csv"
)

OUTPUT_DIR = Path("data/processed/")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# =========================================================
# LOAD DATA
# =========================================================

print("=" * 70)
print("US STOCK UNIVERSE - FINAL DATA AUDIT")
print("=" * 70)

df = pd.read_csv(INPUT_FILE)

print("\nDataset loaded successfully.")

print(f"Rows: {len(df):,}")
print(f"Columns: {len(df.columns):,}")


# =========================================================
# 1. COLUMN INVENTORY
# =========================================================

print("\n[1] COLUMN INVENTORY")

column_inventory = pd.DataFrame({
    "Column": df.columns,
    "Data_Type": df.dtypes.astype(str).values,
    "Non_Null_Count": df.notna().sum().values,
    "Missing_Count": df.isna().sum().values,
    "Missing_Pct": (
        df.isna().mean().values * 100
    ).round(2),
    "Unique_Values": df.nunique(dropna=True).values,
})

column_inventory.to_csv(
    OUTPUT_DIR / "stock_column_inventory.csv",
    index=False,
)

print(f"Total columns: {len(column_inventory)}")

print("\nColumns by data type:")

print(
    column_inventory["Data_Type"]
    .value_counts()
)


# =========================================================
# 2. MISSING DATA ANALYSIS
# =========================================================

print("\n[2] MISSING DATA ANALYSIS")

missing_report = column_inventory[
    column_inventory["Missing_Count"] > 0
].copy()

missing_report = missing_report.sort_values(
    "Missing_Pct",
    ascending=False,
)

missing_report.to_csv(
    OUTPUT_DIR / "stock_missing_data_report.csv",
    index=False,
)

print(
    f"Columns with missing values: "
    f"{len(missing_report)}"
)

print("\nTop 20 columns by missing percentage:")

print(
    missing_report[
        [
            "Column",
            "Missing_Count",
            "Missing_Pct",
        ]
    ]
    .head(20)
    .to_string(index=False)
)


# =========================================================
# 3. DUPLICATE CHECKS
# =========================================================

print("\n[3] DUPLICATE CHECKS")

duplicate_column_names = (
    df.columns[df.columns.duplicated()]
    .tolist()
)

duplicate_rows = int(
    df.duplicated().sum()
)

duplicate_symbols = int(
    df["Original_Symbol"].duplicated().sum()
)

duplicate_report = {
    "duplicate_column_names": duplicate_column_names,
    "duplicate_rows": duplicate_rows,
    "duplicate_symbols": duplicate_symbols,
}

print(
    f"Duplicate column names: "
    f"{len(duplicate_column_names)}"
)

print(f"Duplicate rows: {duplicate_rows}")
print(f"Duplicate symbols: {duplicate_symbols}")


# =========================================================
# 4. HISTORICAL DATA AVAILABILITY
# =========================================================

print("\n[4] HISTORICAL DATA AVAILABILITY")

status_column = "Validation_Status"

if status_column not in df.columns:

    status_column = "Validation_Status_validation"

if status_column not in df.columns:

    print("Validation status column not found.")

else:

    status_distribution = (
        df[status_column]
        .fillna("Missing Status")
        .value_counts()
        .rename_axis("Validation_Status")
        .reset_index(name="Stocks")
    )

    status_distribution["Stock_Share_Pct"] = (
        status_distribution["Stocks"]
        / len(df) * 100
    ).round(2)

    print(status_distribution.to_string(index=False))

    status_distribution.to_csv(
        OUTPUT_DIR / "stock_validation_status_distribution.csv",
        index=False,
    )


# =========================================================
# 5. LIQUIDITY DISTRIBUTION
# =========================================================

print("\n[5] LIQUIDITY DISTRIBUTION")

zero_volume_column = "Zero_Volume_Pct"

if zero_volume_column not in df.columns:

    zero_volume_column = "Zero_Volume_Pct_liquidity"

if zero_volume_column in df.columns:

    print("\nZero Volume Percentage:")

    print(
        df[zero_volume_column]
        .describe(
            percentiles=[
                0.25,
                0.50,
                0.75,
                0.90,
                0.95,
                0.99,
            ]
        )
        .round(2)
    )

else:

    print("Zero Volume Percentage column not found.")


# =========================================================
# 6. SYMBOLS WITHOUT HISTORICAL DATA
# =========================================================

print("\n[6] STOCKS WITHOUT HISTORICAL DATA")

if status_column in df.columns:

    no_data = df[
        df[status_column] == "No_Data"
    ].copy()

    limited_history = df[
        df[status_column] == "Limited_History"
    ].copy()

    no_data.to_csv(
        OUTPUT_DIR / "stocks_without_historical_data.csv",
        index=False,
    )

    limited_history.to_csv(
        OUTPUT_DIR / "stocks_with_limited_history.csv",
        index=False,
    )

    print(f"No data: {len(no_data):,}")
    print(f"Limited history: {len(limited_history):,}")


# =========================================================
# 7. FINAL SUMMARY
# =========================================================

print("\n[7] FINAL AUDIT SUMMARY")

summary = {
    "total_rows": len(df),
    "total_columns": len(df.columns),
    "unique_symbols": int(
        df["Original_Symbol"].nunique()
    ),
    "duplicate_symbols": duplicate_symbols,
    "duplicate_rows": duplicate_rows,
    "duplicate_column_names": duplicate_column_names,
    "columns_with_missing_values": len(missing_report),
    "total_missing_cells": int(
        df.isna().sum().sum()
    ),
}

print("\nDataset summary:")

for key, value in summary.items():

    print(f"{key}: {value}")


# =========================================================
# SAVE SUMMARY
# =========================================================

import json

with open(
    OUTPUT_DIR / "stock_universe_final_audit.json",
    "w",
    encoding="utf-8",
) as file:

    json.dump(
        summary,
        file,
        indent=4,
        ensure_ascii=False,
    )


print("\n" + "=" * 70)
print("FINAL AUDIT COMPLETED")
print("=" * 70)

print("\nGenerated reports:")

print("- stock_column_inventory.csv")
print("- stock_missing_data_report.csv")
print("- stock_validation_status_distribution.csv")
print("- stocks_without_historical_data.csv")
print("- stocks_with_limited_history.csv")
print("- stock_universe_final_audit.json")