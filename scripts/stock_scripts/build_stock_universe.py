from pathlib import Path

import json

import pandas as pd


# =========================================================
# 1. Paths
# =========================================================

BASE_DIR = Path(__file__).resolve().parent

RAW_DIR = BASE_DIR / "data" / "raw" / "stocks"
PROCESSED_DIR = BASE_DIR / "data" / "processed"/ "stocks"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


# =========================================================
# 2. Read Nasdaq Trader files
# =========================================================

def read_nasdaq_file(filename):
    """Read Nasdaq Trader TXT file and return a DataFrame."""

    file_path = RAW_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    df = pd.read_csv(
        file_path,
        sep="|",
        skipfooter=1,
        engine="python",
        dtype=str
    )

    df.columns = df.columns.str.strip()

    return df


# =========================================================
# 3. Read SEC file
# =========================================================



def read_sec_file(filename):
    """Read SEC company_tickers_exchange.json."""

    file_path = RAW_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    with open(file_path, "r", encoding="utf-8") as f:
        sec_data = json.load(f)

    df = pd.DataFrame(
        sec_data["data"],
        columns=sec_data["fields"]
    )

    df.columns = df.columns.str.strip()

    return df


# =========================================================
# 4. Standardize Nasdaq data
# =========================================================

def standardize_nasdaq(df):

    df = df.copy()

    df = df.rename(columns={
        "Symbol": "Original_Symbol",
        "Security Name": "Company_Name"
    })

    df["Symbol"] = (
        df["Original_Symbol"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    df["Listing_Exchange"] = "NASDAQ"

    df["Source"] = "Nasdaq"

    return df


# =========================================================
# 5. Standardize Other Listed data
# =========================================================

def standardize_other(df):

    df = df.copy()

    df = df.rename(columns={
        "ACT Symbol": "Original_Symbol",
        "Security Name": "Company_Name"
    })

    df["Symbol"] = (
        df["Original_Symbol"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    # Keep the original exchange code.
    # We will map it after verifying the official definitions.

    df["Listing_Exchange"] = df["Exchange"]

    df["Source"] = "Other Listed"

    return df


# =========================================================
# 6. Standardize SEC data
# =========================================================

def standardize_sec(df):

    df = df.copy()

    df = df.rename(columns={
        "cik": "CIK",
        "name": "SEC_Company_Name",
        "ticker": "SEC_Ticker",
        "exchange": "SEC_Exchange"
    })

    df["SEC_Ticker"] = (
        df["SEC_Ticker"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    df["CIK"] = (
        pd.to_numeric(df["CIK"], errors="coerce")
        .astype("Int64")
    )

    return df


# =========================================================
# 7. Build preliminary stock universe
# =========================================================

def build_universe():

    print("\nReading source files...")

    nasdaq = read_nasdaq_file("nasdaqlisted.txt")
    other = read_nasdaq_file("otherlisted.txt")
    sec = read_sec_file("company_tickers_exchange.json")

    print(f"Nasdaq records: {len(nasdaq):,}")
    print(f"Other Listed records: {len(other):,}")
    print(f"SEC records: {len(sec):,}")

    # Standardize sources
    nasdaq = standardize_nasdaq(nasdaq)
    other = standardize_other(other)
    sec = standardize_sec(sec)

    # Save standardized source files
    nasdaq.to_csv(
        PROCESSED_DIR / "nasdaqlisted.csv",
        index=False
    )

    other.to_csv(
        PROCESSED_DIR / "otherlisted.csv",
        index=False
    )

    sec.to_csv(
        PROCESSED_DIR / "sec_companies.csv",
        index=False
    )

    # Combine Nasdaq and Other Listed
    universe = pd.concat(
        [nasdaq, other],
        ignore_index=True,
        sort=False
    )

    # Detect missing symbols
    universe["Missing_Symbol"] = universe["Symbol"].isna()

    # Detect duplicate symbols across the combined sources
    universe["Cross_Source_Duplicate"] = (
        universe["Symbol"].notna()
        & universe["Symbol"].duplicated(keep=False)
    )

    # Merge SEC information
    universe = universe.merge(
        sec[
            [
                "SEC_Ticker",
                "CIK",
                "SEC_Company_Name",
                "SEC_Exchange"
            ]
        ],
        left_on="Symbol",
        right_on="SEC_Ticker",
        how="left"
    )

    universe["SEC_Match"] = universe["CIK"].notna()

    # Keep original ticker unchanged.
    # YFinance ticker conversion will be handled separately.
    universe["YFinance_Ticker"] = universe["Symbol"]

    # Save preliminary universe
    output_file = PROCESSED_DIR / "us_stock_universe_raw.csv"

    universe.to_csv(
        output_file,
        index=False
    )

    return universe


# =========================================================
# 8. Data quality report
# =========================================================

def generate_report(universe):

    print("\n" + "=" * 55)
    print("STOCK UNIVERSE - INITIAL DATA REPORT")
    print("=" * 55)

    print(f"\nTotal records: {len(universe):,}")

    print(
        f"Unique symbols: "
        f"{universe['Symbol'].nunique():,}"
    )

    print(
        f"Missing symbols: "
        f"{universe['Missing_Symbol'].sum():,}"
    )

    print(
        f"Cross-source duplicate records: "
        f"{universe['Cross_Source_Duplicate'].sum():,}"
    )

    print(
        f"SEC matched records: "
        f"{universe['SEC_Match'].sum():,}"
    )

    print(
        f"SEC unmatched records: "
        f"{(~universe['SEC_Match']).sum():,}"
    )

    print("\nRecords by source:")

    print(
        universe["Source"]
        .value_counts()
        .to_string()
    )

    print("\nETF distribution:")

    if "ETF" in universe.columns:
        print(
            universe["ETF"]
            .value_counts(dropna=False)
            .to_string()
        )

    print("\nTest Issue distribution:")

    if "Test Issue" in universe.columns:
        print(
            universe["Test Issue"]
            .value_counts(dropna=False)
            .to_string()
        )

    print("\nSEC Exchange distribution:")

    print(
        universe["SEC_Exchange"]
        .value_counts(dropna=False)
        .head(15)
        .to_string()
    )

    print("\n" + "=" * 55)

    print(
        f"\nOutput saved to:\n"
        f"{PROCESSED_DIR / 'us_stock_universe_raw.csv'}"
    )
    print("\nETF vs Test Issue:")
    
    print(
        pd.crosstab(
            universe["ETF"],
            universe["Test Issue"],
            margins=True,
            dropna=False
        )
    )

    print("\nMissing symbol records:")
    print(
        universe.loc[
            universe["Symbol"].isna(),
            ["Company_Name", "Source", "Listing_Exchange"]
        ].to_string(index=False)
    )

    print("\nSEC matched but exchange missing:")
    print(
        universe.loc[
            universe["SEC_Match"] & universe["SEC_Exchange"].isna(),
            ["Symbol", "Company_Name", "CIK"]
        ].to_string(index=False)
    )

    print("\nSample unmatched SEC records:")
    print(
        universe.loc[
            ~universe["SEC_Match"],
            ["Symbol", "Company_Name", "Source"]
        ].head(15).to_string(index=False)
    )

# =========================================================
# 9. Main
# =========================================================

if __name__ == "__main__":

    universe = build_universe()

    generate_report(universe)

    print("\nProcess completed successfully!")