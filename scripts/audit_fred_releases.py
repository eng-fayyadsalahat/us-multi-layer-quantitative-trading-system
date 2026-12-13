import json
import os
import time
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv


# =========================================================
# CONFIGURATION
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

RAW_DIR = PROJECT_ROOT / "data/raw/economic/fred"

OUTPUT_DIR = PROJECT_ROOT / "data/processed/economic"
AUDIT_DIR = OUTPUT_DIR / "audits"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
AUDIT_DIR.mkdir(parents=True, exist_ok=True)

START_DATE = "2021-12-01"
END_DATE = "2026-11-30"

FRED_API_BASE = "https://api.stlouisfed.org/fred"

REQUEST_TIMEOUT = 30
REQUEST_DELAY = 0.25

load_dotenv(PROJECT_ROOT / ".env")

API_KEY = os.getenv("FRED_API_KEY")

if not API_KEY:
    raise ValueError(
        "FRED_API_KEY not found. "
        "Check your project .env file."
    )


# =========================================================
# FRED SERIES
# =========================================================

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


# =========================================================
# OUTPUT FILES
# =========================================================

AUDIT_CSV = OUTPUT_DIR / "fred_release_vintage_audit.csv"

RELEASE_DATES_CSV = OUTPUT_DIR / "fred_release_dates.csv"

VINTAGE_DATES_CSV = OUTPUT_DIR / "fred_vintage_dates.csv"

INITIAL_RELEASE_CSV = (
    OUTPUT_DIR / "fred_initial_release_observations.csv"
)

AUDIT_JSON = AUDIT_DIR / "fred_release_vintage_audit.json"


# =========================================================
# API HELPER
# =========================================================

session = requests.Session()


def fred_request(endpoint, params=None):

    url = f"{FRED_API_BASE}/{endpoint}"

    request_params = {
        "api_key": API_KEY,
        "file_type": "json",
    }

    if params:
        request_params.update(params)

    response = session.get(
        url,
        params=request_params,
        timeout=REQUEST_TIMEOUT,
    )

    response.raise_for_status()

    result = response.json()

    if "error_message" in result:
        raise RuntimeError(result["error_message"])

    time.sleep(REQUEST_DELAY)

    return result


# =========================================================
# PAGINATION HELPER
# =========================================================

def fetch_paginated(
    endpoint,
    result_key,
    params=None,
    page_limit=1000,
):

    params = params.copy() if params else {}

    params["limit"] = page_limit
    params["offset"] = 0

    all_records = []

    while True:

        result = fred_request(
            endpoint,
            params=params,
        )

        records = result.get(result_key, [])

        all_records.extend(records)

        count = int(result.get("count", len(all_records)))

        if len(all_records) >= count:
            break

        if not records:
            break

        params["offset"] += len(records)

    return all_records


# =========================================================
# RAW FILE INSPECTION
# =========================================================

def find_raw_file(series_id):

    expected = RAW_DIR / f"{series_id}.csv"

    if expected.exists():
        return expected

    matches = [
        path
        for path in RAW_DIR.glob("*.csv")
        if path.stem.upper() == series_id.upper()
    ]

    if matches:
        return matches[0]

    return None


def inspect_raw_file(series_id):

    file_path = find_raw_file(series_id)

    result = {
        "raw_file": (
            str(file_path.relative_to(PROJECT_ROOT))
            if file_path else None
        ),
        "raw_rows": 0,
        "raw_observation_start": None,
        "raw_observation_end": None,
        "raw_missing_values": None,
    }

    if file_path is None:
        return result

    try:

        df = pd.read_csv(file_path)

        result["raw_rows"] = len(df)

        date_column = next(
            (
                col for col in [
                    "observation_date",
                    "DATE",
                    "date",
                ]
                if col in df.columns
            ),
            None,
        )

        value_column = next(
            (
                col for col in [
                    "value",
                    series_id,
                ]
                if col in df.columns
            ),
            None,
        )

        if date_column:

            dates = pd.to_datetime(
                df[date_column],
                errors="coerce",
            )

            valid_dates = dates.dropna()

            if not valid_dates.empty:

                result["raw_observation_start"] = (
                    valid_dates.min().strftime("%Y-%m-%d")
                )

                result["raw_observation_end"] = (
                    valid_dates.max().strftime("%Y-%m-%d")
                )

        if value_column:

            result["raw_missing_values"] = int(
                pd.to_numeric(
                    df[value_column],
                    errors="coerce",
                ).isna().sum()
            )

    except Exception as exc:

        result["raw_file_error"] = str(exc)

    return result


# =========================================================
# SERIES METADATA
# =========================================================

def get_series_metadata(series_id):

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
# SERIES RELEASE INFORMATION
# =========================================================

def get_series_releases(series_id):

    result = fred_request(
        "series/release",
        {
            "series_id": series_id,
        },
    )

    return result.get("releases", [])


# =========================================================
# RELEASE DATES
# =========================================================

def get_release_dates(release_id):

    return fetch_paginated(
        "release/dates",
        "release_dates",
        {
            "release_id": release_id,
            "realtime_start": START_DATE,
            "realtime_end": END_DATE,
            "include_release_dates_with_no_data": "true",
            "order_by": "release_date",
            "sort_order": "asc",
        },
        page_limit=10000,
    )


# =========================================================
# VINTAGE DATES
# =========================================================

def get_vintage_dates(series_id):

    return fetch_paginated(
        "series/vintagedates",
        "vintage_dates",
        {
            "series_id": series_id,
            "realtime_start": START_DATE,
            "realtime_end": END_DATE,
            "order_by": "vintage_date",
            "sort_order": "asc",
        },
        page_limit=10000,
    )


# =========================================================
# INITIAL RELEASE OBSERVATIONS
# =========================================================

def get_initial_release_observations(series_id):

    return fetch_paginated(
        "series/observations",
        "observations",
        {
            "series_id": series_id,
            "observation_start": START_DATE,
            "observation_end": END_DATE,
            "realtime_start": START_DATE,
            "realtime_end": END_DATE,
            "output_type": 4,
            "sort_order": "asc",
        },
        page_limit=100000,
    )


# =========================================================
# MAIN AUDIT
# =========================================================

def main():

    print("=" * 75)
    print("FRED RELEASE & VINTAGE AUDIT")
    print("=" * 75)

    print(f"Series count: {len(FRED_SERIES)}")
    print(f"Date range: {START_DATE} to {END_DATE}")
    print(f"Raw directory: {RAW_DIR}")
    print(f"Output directory: {OUTPUT_DIR}")

    audit_records = []

    all_release_dates = []
    all_vintage_dates = []
    all_initial_observations = []

    successful = 0
    failed = 0

    for index, (series_id, description) in enumerate(
        FRED_SERIES.items(),
        start=1,
    ):

        print("\n" + "-" * 75)
        print(f"[{index}/{len(FRED_SERIES)}] {series_id}")
        print(description)

        record = {
            "series_id": series_id,
            "description": description,
            "status": "FAILED",
            "errors": [],
            "notes": [],
        }

        try:

            # ---------------------------------------------
            # 1. SERIES METADATA
            # ---------------------------------------------

            metadata = get_series_metadata(series_id)

            record.update({
                "title": metadata.get("title"),
                "frequency": metadata.get("frequency"),
                "frequency_short": metadata.get("frequency_short"),
                "units": metadata.get("units"),
                "seasonal_adjustment": metadata.get(
                    "seasonal_adjustment"
                ),
                "observation_start": metadata.get(
                    "observation_start"
                ),
                "observation_end": metadata.get(
                    "observation_end"
                ),
                "last_updated": metadata.get("last_updated"),
                "popularity": metadata.get("popularity"),
            })

            print("Metadata: Success")

            # ---------------------------------------------
            # 2. RELEASE INFORMATION
            # ---------------------------------------------

            releases = get_series_releases(series_id)

            release_ids = []
            release_names = []
            release_links = []

            for release in releases:

                release_id = int(release["id"])

                release_ids.append(release_id)

                release_names.append(
                    release.get("name")
                )

                release_links.append(
                    release.get("link")
                )

                release_dates = get_release_dates(
                    release_id
                )

                for item in release_dates:

                    all_release_dates.append({
                        "series_id": series_id,
                        "release_id": release_id,
                        "release_name": release.get("name"),
                        "release_date": item.get("date"),
                        "release_last_updated": item.get(
                            "release_last_updated"
                        ),
                    })

            record["release_ids"] = ";".join(
                map(str, release_ids)
            )

            record["release_names"] = "; ".join(
                str(x) for x in release_names if x
            )

            record["release_links"] = "; ".join(
                str(x) for x in release_links if x
            )

            record["release_count"] = len(releases)

            record["release_date_count"] = sum(
                1
                for item in all_release_dates
                if item["series_id"] == series_id
            )

            print(
                f"Releases: {len(releases)} | "
                f"Release dates: {record['release_date_count']}"
            )

            # ---------------------------------------------
            # 3. VINTAGE DATES
            # ---------------------------------------------

            vintages = get_vintage_dates(series_id)

            for vintage in vintages:

                vintage_date = (
                    vintage.get("date")
                    if isinstance(vintage, dict)
                    else vintage
                )

                all_vintage_dates.append({
                    "series_id": series_id,
                    "vintage_date": vintage_date,
                })

            record["vintage_date_count"] = len(vintages)

            record["vintage_support"] = (
                "AVAILABLE" if vintages else "NO VINTAGES"
            )

            print(
                f"Vintage dates: {len(vintages)}"
            )

            # ---------------------------------------------
            # 4. INITIAL RELEASE OBSERVATIONS
            # ---------------------------------------------

            initial_observations = (
                get_initial_release_observations(series_id)
            )

            valid_initial_values = 0

            for observation in initial_observations:

                value = observation.get("value")

                if value not in [None, "", "."]:
                    valid_initial_values += 1

                all_initial_observations.append({
                    "series_id": series_id,
                    "observation_date": observation.get(
                        "date"
                    ),
                    "value": value,
                    "realtime_start": observation.get(
                        "realtime_start"
                    ),
                    "realtime_end": observation.get(
                        "realtime_end"
                    ),
                })

            record["initial_release_observation_count"] = (
                len(initial_observations)
            )

            record["initial_release_valid_values"] = (
                valid_initial_values
            )

            record["initial_release_support"] = (
                "AVAILABLE"
                if valid_initial_values > 0
                else "NO VALID VALUES"
            )

            print(
                f"Initial release observations: "
                f"{len(initial_observations)}"
            )

            # ---------------------------------------------
            # 5. RAW FILE INSPECTION
            # ---------------------------------------------

            raw_info = inspect_raw_file(series_id)

            record.update(raw_info)

            if raw_info["raw_file"] is None:

                record["notes"].append(
                    "Raw FRED file not found."
                )

            print(
                f"Raw rows: {record['raw_rows']}"
            )

            # ---------------------------------------------
            # 6. SPECIAL SERIES NOTES
            # ---------------------------------------------

            if series_id == "USREC":

                record["notes"].append(
                    "Special review required: recession "
                    "dates may be determined retrospectively. "
                    "Historical observation dates must not "
                    "be treated as announcement dates."
                )

            if not vintages:

                record["notes"].append(
                    "No vintage dates returned within "
                    "the requested date range."
                )

            if not initial_observations:

                record["notes"].append(
                    "No initial release observations returned."
                )

            if releases and not record["release_date_count"]:

                record["notes"].append(
                    "Release metadata exists, but no release "
                    "dates were returned for the selected period."
                )

            record["status"] = "SUCCESS"

            successful += 1

            print("Status: SUCCESS")

        except Exception as exc:

            record["errors"].append(str(exc))

            record["status"] = "FAILED"

            failed += 1

            print(f"Status: FAILED")
            print(f"Error: {exc}")

        audit_records.append(record)

    # =====================================================
    # SAVE OUTPUTS
    # =====================================================

    audit_df = pd.DataFrame(audit_records)

    release_df = pd.DataFrame(all_release_dates)

    vintage_df = pd.DataFrame(all_vintage_dates)

    initial_df = pd.DataFrame(all_initial_observations)

    audit_df.to_csv(
        AUDIT_CSV,
        index=False,
    )

    release_df.to_csv(
        RELEASE_DATES_CSV,
        index=False,
    )

    vintage_df.to_csv(
        VINTAGE_DATES_CSV,
        index=False,
    )

    initial_df.to_csv(
        INITIAL_RELEASE_CSV,
        index=False,
    )

    # =====================================================
    # SUMMARY
    # =====================================================

    summary = {
        "audit_name": "FRED Release and Vintage Audit",
        "date_range": {
            "start": START_DATE,
            "end": END_DATE,
        },
        "total_series": len(FRED_SERIES),
        "successful_series": successful,
        "failed_series": failed,
        "total_release_records": len(release_df),
        "total_vintage_records": len(vintage_df),
        "total_initial_release_observations": len(initial_df),
        "series": {},
        "output_files": {
            "series_audit": str(
                AUDIT_CSV.relative_to(PROJECT_ROOT)
            ),
            "release_dates": str(
                RELEASE_DATES_CSV.relative_to(PROJECT_ROOT)
            ),
            "vintage_dates": str(
                VINTAGE_DATES_CSV.relative_to(PROJECT_ROOT)
            ),
            "initial_release_observations": str(
                INITIAL_RELEASE_CSV.relative_to(PROJECT_ROOT)
            ),
        },
        "important_notes": [
            "Release dates published by data sources do not "
            "necessarily represent actual FRED availability dates.",
            "Vintage dates identify dates when series values "
            "were released or revised.",
            "Initial release observations do not provide "
            "intraday publication timestamps.",
            "Observation dates must not be treated as "
            "publication or availability dates.",
            "USREC requires special historical announcement review.",
            "No temporal alignment or imputation was performed.",
        ],
    }

    for record in audit_records:

        series_id = record["series_id"]

        summary["series"][series_id] = {
            "status": record["status"],
            "frequency": record.get("frequency"),
            "release_count": record.get("release_count", 0),
            "release_date_count": record.get(
                "release_date_count", 0
            ),
            "vintage_date_count": record.get(
                "vintage_date_count", 0
            ),
            "initial_release_observation_count": record.get(
                "initial_release_observation_count", 0
            ),
            "errors": record.get("errors", []),
            "notes": record.get("notes", []),
        }

    # Overall audit status
    if failed == 0:
        overall_status = "SUCCESS"
    elif successful > 0:
        overall_status = "REVIEW"
    else:
        overall_status = "FAILED"

    summary["overall_status"] = overall_status

    with open(AUDIT_JSON, "w", encoding="utf-8") as file:

        json.dump(
            summary,
            file,
            indent=4,
            ensure_ascii=False,
            default=str,
        )

    # =====================================================
    # FINAL REPORT
    # =====================================================

    print("\n" + "=" * 75)
    print("FRED RELEASE & VINTAGE AUDIT SUMMARY")
    print("=" * 75)

    print(f"Total series: {len(FRED_SERIES)}")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")

    print(
        f"Release date records: {len(release_df)}"
    )

    print(
        f"Vintage date records: {len(vintage_df)}"
    )

    print(
        f"Initial release observations: {len(initial_df)}"
    )

    print(f"Overall status: {overall_status}")

    print("\nOutput files:")

    print(f"  {AUDIT_CSV}")
    print(f"  {RELEASE_DATES_CSV}")
    print(f"  {VINTAGE_DATES_CSV}")
    print(f"  {INITIAL_RELEASE_CSV}")
    print(f"  {AUDIT_JSON}")

    print("\n" + "=" * 75)
    print("AUDIT COMPLETED")
    print("=" * 75)


# =========================================================
# ENTRY POINT
# =========================================================

if __name__ == "__main__":
    main()