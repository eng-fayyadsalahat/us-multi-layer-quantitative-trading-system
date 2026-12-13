from pathlib import Path
from datetime import datetime, timezone
import json
import time

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


# =========================================================
# CONFIGURATION
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_DIR = PROJECT_ROOT / "data" / "raw" / "economic" / "treasury_dts"
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed" / "economic"

RAW_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

START_DATE = "2021-12-01"
END_DATE_EXCLUSIVE = "2026-12-01"

BASE_URL = (
    "https://api.fiscaldata.treasury.gov/services/api/"
    "fiscal_service/v1/accounting/dts/"
)

PAGE_SIZE = 10000
REQUEST_TIMEOUT = 60
REQUEST_DELAY = 0.3

DATASETS = {
    "operating_cash_balance": {
        "description": "Operating Cash Balance",
        "endpoint": "operating_cash_balance",
    },
    "deposits_withdrawals_operating_cash": {
        "description": "Deposits and Withdrawals of Operating Cash",
        "endpoint": "deposits_withdrawals_operating_cash",
    },
}


# =========================================================
# HTTP SESSION
# =========================================================

def create_session():

    session = requests.Session()

    retry_strategy = Retry(
        total=5,
        connect=5,
        read=5,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
    )

    adapter = HTTPAdapter(max_retries=retry_strategy)

    session.mount("https://", adapter)
    session.mount("http://", adapter)

    session.headers.update({
        "User-Agent": "US-Quantitative-Trading-Research/1.0"
    })

    return session


# =========================================================
# DOWNLOAD FUNCTION
# =========================================================

def download_dataset(session, dataset_id, config):

    endpoint = config["endpoint"]

    url = BASE_URL + endpoint

    params = {
        "filter": (
            f"record_date:gte:{START_DATE},"
            f"record_date:lt:{END_DATE_EXCLUSIVE}"
        ),
        "sort": "record_date",
        "page[size]": PAGE_SIZE,
        "page[number]": 1,
    }

    all_records = []
    total_pages = None
    total_count = None

    print("\n" + "=" * 65)
    print(f"Downloading: {config['description']}")
    print(f"Endpoint: {endpoint}")
    print("=" * 65)

    while True:

        response = session.get(
            url,
            params=params,
            timeout=REQUEST_TIMEOUT,
        )

        response.raise_for_status()

        payload = response.json()

        if "data" not in payload or "meta" not in payload:
            raise ValueError(
                f"Unexpected API response for {dataset_id}"
            )

        records = payload["data"]
        meta = payload["meta"]

        if total_pages is None:

            total_pages = int(meta.get("total-pages", 1))
            total_count = int(meta.get("total-count", 0))

            print(f"Expected records: {total_count:,}")
            print(f"Expected pages: {total_pages:,}")

        all_records.extend(records)

        current_page = params["page[number]"]

        print(
            f"Page {current_page}/{total_pages} | "
            f"Downloaded rows: {len(all_records):,}"
        )

        if current_page >= total_pages:
            break

        params["page[number]"] += 1

        time.sleep(REQUEST_DELAY)

    if total_count is not None and len(all_records) != total_count:
        raise ValueError(
            f"Record count mismatch for {dataset_id}: "
            f"expected {total_count}, got {len(all_records)}"
        )

    df = pd.DataFrame(all_records)

    if df.empty:
        raise ValueError(
            f"No records returned for {dataset_id}"
        )

    if "record_date" not in df.columns:
        raise ValueError(
            f"record_date column missing in {dataset_id}"
        )

    df["record_date"] = pd.to_datetime(
        df["record_date"],
        errors="coerce"
    )

    df = df.sort_values(
        "record_date"
    ).reset_index(drop=True)

    # -----------------------------------------------------
    # Save raw dataset
    # -----------------------------------------------------

    output_path = RAW_DIR / f"{dataset_id}.csv"

    df.to_csv(output_path, index=False)

    # -----------------------------------------------------
    # Basic metadata
    # -----------------------------------------------------

    report = {
        "dataset_id": dataset_id,
        "description": config["description"],
        "endpoint": endpoint,
        "status": "Success",
        "rows": int(len(df)),
        "columns": int(len(df.columns)),
        "column_names": list(df.columns),
        "start_date": (
            df["record_date"].min().strftime("%Y-%m-%d")
            if df["record_date"].notna().any()
            else None
        ),
        "end_date": (
            df["record_date"].max().strftime("%Y-%m-%d")
            if df["record_date"].notna().any()
            else None
        ),
        "unique_dates": int(
            df["record_date"].nunique()
        ),
        "duplicate_dates": int(
            df["record_date"].duplicated().sum()
        ),
        "missing_values": int(
            df.isna().sum().sum()
        ),
        "missing_by_column": {
            col: int(count)
            for col, count in df.isna().sum().items()
            if count > 0
        },
        "file_path": str(output_path),
        "downloaded_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),
    }

    # Include categorical information where available
    for column in [
        "account_type",
        "transaction_type",
        "transaction_catg",
        "transaction_category",
    ]:

        if column in df.columns:

            report[f"{column}_values"] = (
                df[column]
                .dropna()
                .astype(str)
                .unique()
                .tolist()
            )

    print("\nDownload completed.")
    print(f"Rows: {len(df):,}")
    print(f"Columns: {len(df.columns)}")
    print(f"Unique dates: {report['unique_dates']:,}")
    print(f"Duplicate dates: {report['duplicate_dates']:,}")
    print(f"Missing values: {report['missing_values']:,}")
    print(f"Saved: {output_path}")

    return report


# =========================================================
# MAIN
# =========================================================

def main():

    print("=" * 70)
    print("US TREASURY DAILY TREASURY STATEMENT COLLECTION")
    print("=" * 70)

    print(f"Start date: {START_DATE}")
    print(f"End date (exclusive): {END_DATE_EXCLUSIVE}")
    print(f"Datasets: {len(DATASETS)}")
    print(f"Raw directory: {RAW_DIR}")

    session = create_session()

    reports = []

    for dataset_id, config in DATASETS.items():

        try:

            report = download_dataset(
                session,
                dataset_id,
                config,
            )

            reports.append(report)

        except Exception as exc:

            print(f"\nERROR downloading {dataset_id}:")
            print(str(exc))

            reports.append({
                "dataset_id": dataset_id,
                "description": config["description"],
                "endpoint": config["endpoint"],
                "status": "Failed",
                "error": str(exc),
            })

    session.close()

    # -----------------------------------------------------
    # Save download report
    # -----------------------------------------------------

    report_df = pd.DataFrame(reports)

    report_path = (
        OUTPUT_DIR / "treasury_dts_download_report.csv"
    )

    report_df.to_csv(report_path, index=False)

    # -----------------------------------------------------
    # Save manifest
    # -----------------------------------------------------

    manifest = {
        "source": "US Treasury Fiscal Data",
        "dataset": "Daily Treasury Statement",
        "start_date": START_DATE,
        "end_date_exclusive": END_DATE_EXCLUSIVE,
        "downloaded_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "datasets": reports,
    }

    manifest_path = (
        OUTPUT_DIR / "treasury_dts_manifest.json"
    )

    with open(
        manifest_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            manifest,
            file,
            indent=4,
            ensure_ascii=False,
            default=str,
        )

    # -----------------------------------------------------
    # Final summary
    # -----------------------------------------------------

    successful = sum(
        report["status"] == "Success"
        for report in reports
    )

    failed = len(reports) - successful

    total_rows = sum(
        report.get("rows", 0)
        for report in reports
    )

    print("\n" + "=" * 70)
    print("TREASURY DTS DOWNLOAD SUMMARY")
    print("=" * 70)

    print(f"Total datasets: {len(DATASETS)}")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")
    print(f"Total rows: {total_rows:,}")

    print(f"\nDownload report:\n{report_path}")
    print(f"\nManifest:\n{manifest_path}")
    print(f"\nRaw directory:\n{RAW_DIR}")

    print("\n" + "=" * 70)

    if failed == 0:
        print("SUCCESS: All Treasury datasets downloaded.")
    else:
        print("ATTENTION: Some Treasury datasets failed.")

    print("=" * 70)


if __name__ == "__main__":
    main()
