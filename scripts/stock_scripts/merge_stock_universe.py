import json
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd


# =========================================================
# PATHS
# =========================================================

PROCESSED_DIR = Path("data/processed")

INPUT_FILES = {
    "candidates": PROCESSED_DIR / "us_common_stock_candidates.csv",
    "validation": PROCESSED_DIR / "stock_validation_results.csv",
    "quality": PROCESSED_DIR / "stock_data_quality_report.csv",
    "liquidity": PROCESSED_DIR / "stock_liquidity_report.csv",
}

OUTPUT_FILE = (
    PROCESSED_DIR / "us_stock_universe_validated.csv"
)

AUDIT_FILE = (
    PROCESSED_DIR / "stock_universe_merge_audit.json"
)

MERGE_KEY = "Original_Symbol"


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def load_file(path):
    """Load a CSV file while preserving stock symbols."""

    if not path.exists():
        raise FileNotFoundError(
            f"Required input file not found: {path}"
        )

    df = pd.read_csv(path)

    if MERGE_KEY not in df.columns:
        raise ValueError(
            f"{MERGE_KEY} is missing from {path.name}"
        )

    df[MERGE_KEY] = (
        df[MERGE_KEY]
        .astype("string")
        .str.strip()
    )

    return df


def make_unique_column_name(column, source, existing_columns):
    """Create a unique source-specific column name."""

    base_name = f"{column}_{source}"
    new_name = base_name
    counter = 2

    while new_name in existing_columns:
        new_name = f"{base_name}_{counter}"
        counter += 1

    return new_name


def validate_source(df, source_name):
    """Check keys and duplicate records."""

    missing_keys = df[MERGE_KEY].isna().sum()

    if missing_keys > 0:
        raise ValueError(
            f"{source_name}: {missing_keys} missing merge keys."
        )

    duplicates = df[
        df.duplicated(subset=[MERGE_KEY], keep=False)
    ]

    if not duplicates.empty:
        duplicate_symbols = (
            duplicates[MERGE_KEY]
            .drop_duplicates()
            .tolist()
        )

        raise ValueError(
            f"{source_name}: Duplicate symbols detected. "
            f"Examples: {duplicate_symbols[:10]}"
        )


# =========================================================
# LOAD BASE UNIVERSE
# =========================================================

print("=" * 65)
print("US STOCK UNIVERSE MERGING")
print("=" * 65)

print("\nLoading candidate universe...")

master = load_file(INPUT_FILES["candidates"])

validate_source(master, "Candidates")

initial_rows = len(master)

print(f"Initial candidates: {initial_rows:,}")


# Preserve original row order.

master["_original_row_order"] = range(len(master))


# =========================================================
# MERGE VALIDATION, QUALITY AND LIQUIDITY
# =========================================================

audit = {
    "project": "US Stock Universe Validation",
    "generated_at_utc": datetime.now(
        timezone.utc
    ).isoformat(),
    "merge_key": MERGE_KEY,
    "base_file": str(INPUT_FILES["candidates"]),
    "initial_candidates": initial_rows,
    "sources": {},
}


for source_name in ["validation", "quality", "liquidity"]:

    file_path = INPUT_FILES[source_name]

    print(f"\nLoading {source_name} report...")

    report = load_file(file_path)

    validate_source(report, source_name)

    report_rows = len(report)

    # Find symbols available in both files.

    master_symbols = set(
        master[MERGE_KEY].dropna()
    )

    report_symbols = set(
        report[MERGE_KEY].dropna()
    )

    matched_symbols = master_symbols.intersection(
        report_symbols
    )

    unmatched_symbols = master_symbols.difference(
        report_symbols
    )

    # Rename overlapping columns to preserve
    # all source-specific information.

    rename_map = {}

    for column in report.columns:

        if column == MERGE_KEY:
            continue

        if column in master.columns:

            new_name = make_unique_column_name(
                column,
                source_name,
                master.columns,
            )

            rename_map[column] = new_name

    report = report.rename(columns=rename_map)

    # Left join: preserve every original candidate.

    master = master.merge(
        report,
        on=MERGE_KEY,
        how="left",
        validate="one_to_one",
    )

    audit["sources"][source_name] = {
        "file": str(file_path),
        "source_rows": report_rows,
        "matched_symbols": len(matched_symbols),
        "unmatched_symbols": len(unmatched_symbols),
        "unmatched_symbol_examples": sorted(
            unmatched_symbols
        )[:20],
        "renamed_overlapping_columns": rename_map,
    }

    print(f"Report rows: {report_rows:,}")
    print(f"Matched symbols: {len(matched_symbols):,}")
    print(f"Unmatched symbols: {len(unmatched_symbols):,}")
    print(f"Total columns after merge: {len(master.columns):,}")


# =========================================================
# RESTORE ORIGINAL ORDER
# =========================================================

master = (
    master
    .sort_values("_original_row_order")
    .drop(columns="_original_row_order")
    .reset_index(drop=True)
)


# =========================================================
# FINAL CHECKS
# =========================================================

print("\nRunning final checks...")

final_rows = len(master)

if final_rows != initial_rows:
    raise RuntimeError(
        "Row count changed during merging. "
        f"Initial: {initial_rows}, Final: {final_rows}"
    )

if master[MERGE_KEY].duplicated().any():
    raise RuntimeError(
        "Duplicate stock symbols detected in final dataset."
    )

# Add a derived liquidity indicator only if it is not
# already available in the unified dataset.

if (
    "Zero_Volume_Pct" not in master.columns
    and "Zero_Volume_Days" in master.columns
    and "Trading_Days" in master.columns
):

    denominator = master["Trading_Days"].replace(0, pd.NA)

    master["Zero_Volume_Pct"] = (
        master["Zero_Volume_Days"] / denominator
    ) * 100


# =========================================================
# SAVE OUTPUT
# =========================================================

master.to_csv(
    OUTPUT_FILE,
    index=False,
)

audit["final_results"] = {
    "initial_candidates": initial_rows,
    "final_rows": final_rows,
    "total_columns": len(master.columns),
    "rows_preserved": final_rows == initial_rows,
    "unique_symbols": int(
        master[MERGE_KEY].nunique()
    ),
    "output_file": str(OUTPUT_FILE),
}


with open(AUDIT_FILE, "w", encoding="utf-8") as file:
    json.dump(
        audit,
        file,
        indent=4,
        ensure_ascii=False,
    )


# =========================================================
# SUMMARY
# =========================================================

print("\n" + "=" * 65)
print("MERGING COMPLETED")
print("=" * 65)

print(f"Initial candidates : {initial_rows:,}")
print(f"Final rows         : {final_rows:,}")
print(f"Total columns      : {len(master.columns):,}")
print(
    f"Unique symbols     : "
    f"{master[MERGE_KEY].nunique():,}"
)

print("\nOutput files:")
print(f"1. {OUTPUT_FILE}")
print(f"2. {AUDIT_FILE}")

print("\nAll original candidate rows were preserved.")
print("No stocks were removed.")
print("No source features were intentionally discarded.")

print("=" * 65)