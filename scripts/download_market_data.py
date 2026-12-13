from pathlib import Path
from datetime import datetime, timezone
import json
import time

import pandas as pd
import yfinance as yf


# =========================================================
# CONFIGURATION
# =========================================================

START_DATE = "2021-12-01"
END_DATE = "2026-12-01"

MAX_RETRIES = 3
RETRY_DELAY = 5
REQUEST_DELAY = 1

PROJECT_ROOT = Path(__file__).resolve().parent.parent

MARKET_ETFS_DIR = (
    PROJECT_ROOT / "data/raw/market/market_etfs"
)

SECTOR_ETFS_DIR = (
    PROJECT_ROOT / "data/raw/market/sector_etfs"
)

REPORTS_DIR = (
    PROJECT_ROOT / "data/processed/market"
)

MARKET_ETFS_DIR.mkdir(parents=True, exist_ok=True)
SECTOR_ETFS_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


# =========================================================
# ETF UNIVERSE
# =========================================================

MARKET_ETFS = {
    "SPY": "S&P 500",
    "QQQ": "Nasdaq-100",
    "IWM": "Russell 2000",
    "DIA": "Dow Jones Industrial Average",
}

SECTOR_ETFS = {
    "XLK": "Technology",
    "XLF": "Financials",
    "XLE": "Energy",
    "XLV": "Health Care",
    "XLI": "Industrials",
    "XLY": "Consumer Discretionary",
    "XLP": "Consumer Staples",
    "XLU": "Utilities",
    "XLB": "Materials",
    "XLRE": "Real Estate",
    "XLC": "Communication Services",
}


# =========================================================
# DOWNLOAD FUNCTION
# =========================================================

def download_etf(ticker, category, output_dir):

    print("\n" + "=" * 65)
    print(f"Downloading: {ticker}")
    print(f"Category: {category}")
    print("=" * 65)

    output_file = output_dir / f"{ticker}.csv"

    for attempt in range(1, MAX_RETRIES + 1):

        try:

            print(f"Attempt {attempt}/{MAX_RETRIES}")

            df = yf.download(
                ticker,
                start=START_DATE,
                end=END_DATE,
                interval="1d",
                auto_adjust=False,
                actions=True,
                progress=False,
                threads=False,
                timeout=30
            )

            if df is None or df.empty:
                raise ValueError("No historical data returned.")

            # Handle MultiIndex columns across yfinance versions
            if isinstance(df.columns, pd.MultiIndex):

                if ticker in df.columns.get_level_values(-1):
                    df = df.xs(
                        ticker,
                        axis=1,
                        level=-1
                    )

                elif ticker in df.columns.get_level_values(0):
                    df = df.xs(
                        ticker,
                        axis=1,
                        level=0
                    )

                else:
                    raise ValueError(
                        "Could not identify ticker in MultiIndex columns."
                    )

            # Standardize column names
            df.columns = [
                str(col).strip().replace(" ", "_")
                for col in df.columns
            ]

            # Restore conventional names
            column_mapping = {
                "Adj_Close": "Adj Close",
                "Stock_Splits": "Stock Splits",
            }

            df.rename(
                columns=column_mapping,
                inplace=True
            )

            # Convert index to Date column
            df.index = pd.to_datetime(df.index)

            if df.index.tz is not None:
                df.index = df.index.tz_localize(None)

            df.index.name = "Date"

            df.reset_index(inplace=True)

            # Ensure date is properly formatted
            df["Date"] = pd.to_datetime(
                df["Date"]
            ).dt.strftime("%Y-%m-%d")

            # Sort chronologically
            df.sort_values(
                "Date",
                inplace=True
            )

            df.reset_index(
                drop=True,
                inplace=True
            )

            # Required columns
            required_columns = [
                "Date",
                "Open",
                "High",
                "Low",
                "Close",
                "Adj Close",
                "Volume",
            ]

            missing_columns = [
                col for col in required_columns
                if col not in df.columns
            ]

            if missing_columns:
                raise ValueError(
                    f"Missing required columns: {missing_columns}"
                )

            # Save raw historical data
            df.to_csv(
                output_file,
                index=False
            )

            # Basic quality checks
            duplicate_dates = int(
                df["Date"].duplicated().sum()
            )

            missing_close = int(
                df["Close"].isna().sum()
            )

            missing_adj_close = int(
                df["Adj Close"].isna().sum()
            )

            missing_volume = int(
                df["Volume"].isna().sum()
            )

            invalid_close = int(
                (df["Close"] <= 0).sum()
            )

            negative_volume = int(
                (df["Volume"] < 0).sum()
            )

            result = {
                "Ticker": ticker,
                "Category": category,
                "Status": "Success",
                "Rows": len(df),
                "First_Date": df["Date"].min(),
                "Last_Date": df["Date"].max(),
                "Duplicate_Dates": duplicate_dates,
                "Missing_Close": missing_close,
                "Missing_Adj_Close": missing_adj_close,
                "Missing_Volume": missing_volume,
                "Invalid_Close": invalid_close,
                "Negative_Volume": negative_volume,
                "Columns": df.columns.tolist(),
                "Output_File": str(output_file.relative_to(PROJECT_ROOT)),
                "Error": None,
            }

            print(f"Successfully downloaded {ticker}")
            print(f"Rows: {len(df):,}")
            print(f"Date range: {result['First_Date']} to {result['Last_Date']}")

            return result

        except Exception as e:

            print(f"Download failed: {e}")

            if attempt < MAX_RETRIES:

                print(f"Retrying in {RETRY_DELAY} seconds...")
                time.sleep(RETRY_DELAY)

            else:

                return {
                    "Ticker": ticker,
                    "Category": category,
                    "Status": "Failed",
                    "Rows": 0,
                    "First_Date": None,
                    "Last_Date": None,
                    "Duplicate_Dates": None,
                    "Missing_Close": None,
                    "Missing_Adj_Close": None,
                    "Missing_Volume": None,
                    "Invalid_Close": None,
                    "Negative_Volume": None,
                    "Columns": [],
                    "Output_File": None,
                    "Error": str(e),
                }


# =========================================================
# MAIN DOWNLOAD PIPELINE
# =========================================================

def main():

    start_time = time.time()

    print("\n" + "#" * 65)
    print("US MARKET & SECTOR ETF DATA COLLECTION")
    print("#" * 65)

    print(f"Start date: {START_DATE}")
    print(f"End date: {END_DATE}")
    print(f"Market ETFs: {len(MARKET_ETFS)}")
    print(f"Sector ETFs: {len(SECTOR_ETFS)}")
    print(f"Total ETFs: {len(MARKET_ETFS) + len(SECTOR_ETFS)}")

    results = []

    # -----------------------------------------------------
    # Market ETFs
    # -----------------------------------------------------

    print("\n\nCOLLECTING MARKET ETFs")

    for ticker, description in MARKET_ETFS.items():

        result = download_etf(
            ticker=ticker,
            category="Market ETF",
            output_dir=MARKET_ETFS_DIR
        )

        result["Description"] = description

        results.append(result)

        time.sleep(REQUEST_DELAY)

    # -----------------------------------------------------
    # Sector ETFs
    # -----------------------------------------------------

    print("\n\nCOLLECTING SECTOR ETFs")

    for ticker, description in SECTOR_ETFS.items():

        result = download_etf(
            ticker=ticker,
            category="Sector ETF",
            output_dir=SECTOR_ETFS_DIR
        )

        result["Description"] = description

        results.append(result)

        time.sleep(REQUEST_DELAY)

    # -----------------------------------------------------
    # Build reports
    # -----------------------------------------------------

    report = pd.DataFrame(results)

    report_file = (
        REPORTS_DIR / "market_data_download_report.csv"
    )

    report.to_csv(
        report_file,
        index=False
    )

    successful = report[
        report["Status"] == "Success"
    ]

    failed = report[
        report["Status"] == "Failed"
    ]

    # -----------------------------------------------------
    # Manifest
    # -----------------------------------------------------

    manifest = {
        "project": "US Market and Sector ETF Data Collection",
        "source": "Yahoo Finance",
        "generated_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "download_configuration": {
            "start_date": START_DATE,
            "end_date_exclusive": END_DATE,
            "interval": "1d",
            "auto_adjust": False,
            "actions": True,
        },

        "universe": {
            "market_etfs": MARKET_ETFS,
            "sector_etfs": SECTOR_ETFS,
            "total_etfs": len(results),
        },

        "results": {
            "successful_downloads": len(successful),
            "failed_downloads": len(failed),
            "total_rows": int(
                successful["Rows"].sum()
            ) if not successful.empty else 0,
        },

        "files": results,
    }

    manifest_file = (
        REPORTS_DIR / "market_data_manifest.json"
    )

    with open(
        manifest_file,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            manifest,
            f,
            indent=4,
            ensure_ascii=False
        )

    # -----------------------------------------------------
    # Final summary
    # -----------------------------------------------------

    elapsed = time.time() - start_time

    print("\n\n" + "=" * 65)
    print("COLLECTION SUMMARY")
    print("=" * 65)

    print(f"Total ETFs: {len(report)}")
    print(f"Successful: {len(successful)}")
    print(f"Failed: {len(failed)}")

    print(
        f"Total historical rows: "
        f"{manifest['results']['total_rows']:,}"
    )

    print(f"Execution time: {elapsed:.2f} seconds")

    print("\nDownload report:")
    print(report_file)

    print("\nManifest:")
    print(manifest_file)

    if not failed.empty:

        print("\nFailed tickers:")

        print(
            failed[
                ["Ticker", "Error"]
            ].to_string(index=False)
        )

    print("\nCOLLECTION COMPLETED")

    if not failed.empty:
        raise SystemExit(1)


# =========================================================
# ENTRY POINT
# =========================================================

if __name__ == "__main__":
    main()