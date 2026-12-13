from pathlib import Path
from datetime import date, datetime, timezone
import json
import os
import re
import time

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from dotenv import load_dotenv

# =========================================================
# PROJECT PATHS
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_DIR = PROJECT_ROOT / "data/raw/economic/fred"
OUTPUT_DIR = PROJECT_ROOT / "data/processed/economic"

RAW_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# =========================================================
# CONFIGURATION
# =========================================================

FRED_API_BASE = "https://api.stlouisfed.org/fred"

# =========================================================
# LOAD ENVIRONMENT VARIABLES
# =========================================================

load_dotenv(PROJECT_ROOT / ".env")

FRED_API_KEY = os.getenv("FRED_API_KEY")

if not FRED_API_KEY:
    raise EnvironmentError(
        "FRED_API_KEY not found in .env file."
    )

START_DATE = "2021-12-01"
END_DATE = date.today().isoformat()

REQUEST_TIMEOUT = 30
REQUEST_DELAY = 0.5


# =========================================================
# FRED SERIES CONFIGURATION
# =========================================================

FRED_SERIES = {
    "DFF": {
        "name": "Federal Funds Effective Rate",
        "category": "Monetary Policy",
    },
    "CPIAUCSL": {
        "name": "Consumer Price Index",
        "category": "Inflation",
    },
    "CPILFESL": {
        "name": "Consumer Price Index for All Urban Consumers: All Items Less Food and Energy",
        "category": "Inflation",
    },
    "UNRATE": {
        "name": "Unemployment Rate",
        "category": "Employment",
    },
    "PAYEMS": {
        "name": "All Employees, Total Nonfarm",
        "category": "Employment",
    },
    "DGS10": {
        "name": "Market Yield on U.S. Treasury Securities at 10-Year Constant Maturity",
        "category": "Interest Rates",
    },
    "DGS2": {
        "name": "Market Yield on U.S. Treasury Securities at 2-Year Constant Maturity",
        "category": "Interest Rates",
    },
    "DGS3MO": {
        "name": "Market Yield on U.S. Treasury Securities at 3-Month Constant Maturity",
        "category": "Interest Rates",
    },
    "VIXCLS": {
        "name": "CBOE Volatility Index",
        "category": "Market Volatility",
    },
    "INDPRO": {
        "name": "Industrial Production: Total Index",
        "category": "Economic Activity",
    },
    "UMCSENT": {
        "name": "University of Michigan: Consumer Sentiment",
        "category": "Consumer Confidence",
    },
    "M2SL": {
        "name": "M2 Money Stock",
        "category": "Money Supply",
    },
    "USREC": {
        "name": "NBER based Recession Indicators for the United States",
        "category": "Business Cycle",
    },
    "NFCI": {
        "name": "Chicago Fed National Financial Conditions Index",
        "category": "Financial Conditions",
    },
    "BAMLH0A0HYM2": {
        "name": "ICE BofA US High Yield Index Option-Adjusted Spread",
        "category": "Credit Risk",
    },
}


# =========================================================
# VALIDATE API KEY
# =========================================================

if not FRED_API_KEY:
    raise EnvironmentError(
        "FRED_API_KEY is not set. "
        "Please export your FRED API key before running this script."
    )


# =========================================================
# HTTP SESSION WITH RETRIES
# =========================================================

session = requests.Session()

retry_strategy = Retry(
    total=3,
    backoff_factor=1,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET"],
)

adapter = HTTPAdapter(max_retries=retry_strategy)

session.mount("https://", adapter)
session.mount("http://", adapter)


# =========================================================
# API REQUEST HELPER
# =========================================================

def fred_request(endpoint, params):
    """
    Send a request to the FRED API and return JSON response.
    """

    url = f"{FRED_API_BASE}/{endpoint}"

    request_params = {
        **params,
        "api_key": FRED_API_KEY,
        "file_type": "json",
    }

    response = session.get(
        url,
        params=request_params,
        timeout=REQUEST_TIMEOUT,
    )

    response.raise_for_status()

    result = response.json()

    if "error_code" in result:
        raise RuntimeError(
            f"FRED API Error: {result.get('error_message')}"
        )

    return result


# =========================================================
# DOWNLOAD SERIES METADATA
# =========================================================

def download_series_metadata(series_id):
    """
    Download metadata for one FRED series.
    """

    result = fred_request(
        "series",
        {
            "series_id": series_id,
        },
    )

    series_list = result.get("seriess", [])

    if not series_list:
        raise ValueError(
            f"No metadata returned for {series_id}"
        )

    return series_list[0]


# =========================================================
# DOWNLOAD SERIES OBSERVATIONS
# =========================================================

def download_series_observations(series_id):
    """
    Download historical observations for one series.
    """

    result = fred_request(
        "series/observations",
        {
            "series_id": series_id,
            "observation_start": START_DATE,
            "observation_end": END_DATE,
            "sort_order": "asc",
            "limit": 100000,
        },
    )

    observations = result.get("observations", [])

    if not observations:
        raise ValueError(
            f"No observations returned for {series_id}"
        )

    df = pd.DataFrame(observations)

    required_columns = [
        "date",
        "value",
        "realtime_start",
        "realtime_end",
    ]

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"{series_id}: Missing columns {missing_columns}"
        )

    df = df[required_columns].copy()

    df.rename(
        columns={
            "date": "observation_date",
        },
        inplace=True,
    )

    df["observation_date"] = pd.to_datetime(
        df["observation_date"],
        errors="coerce",
    )

    # FRED uses "." to represent missing observations.
    df["value"] = pd.to_numeric(
        df["value"].replace(".", pd.NA),
        errors="coerce",
    )

    df["realtime_start"] = pd.to_datetime(
        df["realtime_start"],
        errors="coerce",
    )

    df["realtime_end"] = pd.to_datetime(
        df["realtime_end"],
        errors="coerce",
    )

    df.sort_values(
        "observation_date",
        inplace=True,
    )

    df.reset_index(drop=True, inplace=True)

    return df


# =========================================================
# MAIN DOWNLOAD PROCESS
# =========================================================

download_reports = []
manifest = {
    "source": "Federal Reserve Economic Data (FRED)",
    "api": FRED_API_BASE,
    "download_timestamp_utc": datetime.now(
        timezone.utc
    ).isoformat(),
    "observation_start": START_DATE,
    "observation_end": END_DATE,
    "series_count": len(FRED_SERIES),
    "series": {},
}


print("\n" + "=" * 70)
print("FRED ECONOMIC DATA COLLECTION")
print("=" * 70)

print(f"Series count: {len(FRED_SERIES)}")
print(f"Start date: {START_DATE}")
print(f"End date: {END_DATE}")
print(f"Output directory: {RAW_DIR}")


for index, (series_id, config) in enumerate(
    FRED_SERIES.items(),
    start=1,
):

    print("\n" + "-" * 60)
    print(
        f"[{index}/{len(FRED_SERIES)}] "
        f"Downloading {series_id}"
    )

    report = {
        "Series_ID": series_id,
        "Series_Name": config["name"],
        "Category": config["category"],
        "Status": "Failed",
    }

    try:

        # Download observations
        df = download_series_observations(series_id)

        # Download metadata
        metadata = download_series_metadata(series_id)

        # Save raw observations
        output_file = RAW_DIR / f"{series_id}.csv"

        df.to_csv(
            output_file,
            index=False,
            date_format="%Y-%m-%d",
        )

        # Calculate quality statistics
        missing_values = int(df["value"].isna().sum())

        duplicate_dates = int(
            df["observation_date"].duplicated().sum()
        )

        valid_values = df["value"].dropna()

        report.update({
            "Status": "Success",
            "Rows": len(df),
            "Valid_Observations": len(valid_values),
            "Missing_Values": missing_values,
            "Duplicate_Dates": duplicate_dates,
            "First_Date": (
                df["observation_date"].min()
                if len(df) else None
            ),
            "Last_Date": (
                df["observation_date"].max()
                if len(df) else None
            ),
            "Frequency": metadata.get("frequency"),
            "Units": metadata.get("units"),
            "Seasonal_Adjustment": metadata.get(
                "seasonal_adjustment"
            ),
            "Last_Updated": metadata.get("last_updated"),
            "File": str(output_file.relative_to(PROJECT_ROOT)),
        })

        manifest["series"][series_id] = {
            "name": config["name"],
            "category": config["category"],
            "metadata": metadata,
            "rows": len(df),
            "valid_observations": len(valid_values),
            "missing_values": missing_values,
            "duplicate_dates": duplicate_dates,
            "first_date": (
                str(df["observation_date"].min().date())
                if len(df) else None
            ),
            "last_date": (
                str(df["observation_date"].max().date())
                if len(df) else None
            ),
            "file": str(output_file.relative_to(PROJECT_ROOT)),
        }

        print(f"Status: Success")
        print(f"Rows: {len(df):,}")
        print(f"Valid observations: {len(valid_values):,}")
        print(f"Missing values: {missing_values}")
        print(f"Duplicate dates: {duplicate_dates}")
        print(f"Frequency: {metadata.get('frequency')}")

    except Exception as error:

        report["Error"] = str(error)

        manifest["series"][series_id] = {
            "name": config["name"],
            "category": config["category"],
            "status": "Failed",
            "error": str(error),
        }

        print(f"Status: Failed")
        print(f"Error: {error}")

    download_reports.append(report)

    time.sleep(REQUEST_DELAY)


# =========================================================
# SAVE DOWNLOAD REPORT
# =========================================================

report_df = pd.DataFrame(download_reports)

report_file = OUTPUT_DIR / "fred_download_report.csv"

report_df.to_csv(
    report_file,
    index=False,
)


# =========================================================
# SAVE MANIFEST
# =========================================================

manifest["successful_series"] = int(
    (report_df["Status"] == "Success").sum()
)

manifest["failed_series"] = int(
    (report_df["Status"] == "Failed").sum()
)

manifest["total_observations"] = int(
    report_df["Rows"].fillna(0).sum()
)

manifest_file = OUTPUT_DIR / "fred_data_manifest.json"

with open(
    manifest_file,
    "w",
    encoding="utf-8",
) as file:

    json.dump(
        manifest,
        file,
        indent=4,
        default=str,
    )


# =========================================================
# FINAL SUMMARY
# =========================================================

print("\n" + "=" * 70)
print("FRED DOWNLOAD SUMMARY")
print("=" * 70)

print(f"Total series: {len(report_df)}")

print(
    f"Successful series: "
    f"{manifest['successful_series']}"
)

print(
    f"Failed series: "
    f"{manifest['failed_series']}"
)

print(
    f"Total observations: "
    f"{manifest['total_observations']:,}"
)

print("\nDownload report:")
print(report_file)

print("\nManifest:")
print(manifest_file)

print("\nRaw data directory:")
print(RAW_DIR)

print("\n" + "=" * 70)

if manifest["failed_series"] > 0:
    print("WARNING: Some FRED series failed to download.")
else:
    print("SUCCESS: All FRED series downloaded successfully.")

print("=" * 70)