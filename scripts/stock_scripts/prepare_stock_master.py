from pathlib import Path

import pandas as pd


# =========================================================
# PATHS
# =========================================================

INPUT_FILE = Path(
    "data/processed/us_stock_universe_validated.csv"
)

OUTPUT_FILE = Path(
    "data/processed/us_stock_universe_master.csv"
)


# =========================================================
# LOAD DATA
# =========================================================

df = pd.read_csv(INPUT_FILE)

initial_rows = len(df)
initial_columns = len(df.columns)

print("=" * 65)
print("PREPARING US STOCK MASTER DATASET")
print("=" * 65)

print(f"Initial rows: {initial_rows:,}")
print(f"Initial columns: {initial_columns:,}")


# =========================================================
# 1. REMOVE CONFIRMED DUPLICATE COLUMNS
# =========================================================

duplicate_columns = [
    "Average_Daily_Dollar_Volume_liquidity",
    "Median_Daily_Dollar_Volume_liquidity",
]

for column in duplicate_columns:

    if column in df.columns:

        df = df.drop(columns=column)

        print(f"Removed confirmed duplicate: {column}")


# =========================================================
# 2. REMOVE COMPLETELY EMPTY COLUMN
# =========================================================

empty_columns = [
    column
    for column in df.columns
    if df[column].isna().all()
]

for column in empty_columns:

    df = df.drop(columns=column)

    print(f"Removed completely empty column: {column}")


# =========================================================
# 3. CREATE CANONICAL EXCHANGE
# =========================================================

# Standardize SEC exchange names first.

sec_exchange = (
    df["SEC_Exchange"]
    .astype("string")
    .str.strip()
    .str.upper()
)

listing_exchange = (
    df["Listing_Exchange"]
    .astype("string")
    .str.strip()
    .str.upper()
)

exchange_mapping = {
    "NASDAQ": "NASDAQ",
    "NYSE": "NYSE",
    "NYSE AMERICAN": "NYSE American",
    "TXSE": "Texas Exchange",
    "CBOE": "CBOE",
}

listing_mapping = {
    "NASDAQ": "NASDAQ",
    "N": "NYSE",
    "A": "NYSE American",
    "F": "Texas Exchange",
    "Z": "BATS Z Exchange",
}

sec_standardized = sec_exchange.map(exchange_mapping)
listing_standardized = listing_exchange.map(listing_mapping)

df["Canonical_Exchange"] = (
    sec_standardized.fillna(listing_standardized)
)

print("\nCanonical exchange distribution:")

print(
    df["Canonical_Exchange"]
    .value_counts(dropna=False)
)


# =========================================================
# 4. FINAL VALIDATION
# =========================================================

assert len(df) == initial_rows

assert not df["Original_Symbol"].duplicated().any()

print("\nFinal dataset checks:")

print(f"Rows: {len(df):,}")
print(f"Columns: {len(df.columns):,}")

print(
    "Unique symbols:",
    df["Original_Symbol"].nunique()
)

print(
    "Missing canonical exchange:",
    df["Canonical_Exchange"].isna().sum()
)


# =========================================================
# 5. SAVE
# =========================================================

df.to_csv(
    OUTPUT_FILE,
    index=False,
)

print("\nSaved:", OUTPUT_FILE)

print("=" * 65)
print("MASTER DATASET PREPARATION COMPLETED")
print("=" * 65)