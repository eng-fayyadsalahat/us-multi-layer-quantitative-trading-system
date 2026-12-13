from pathlib import Path
import json
import pandas as pd
import numpy as np


# ============================================================
# 1. PROJECT ROOT DISCOVERY
# ============================================================

PROJECT_ROOT = Path.cwd().resolve()

while not (PROJECT_ROOT / "data").is_dir():
    if PROJECT_ROOT.parent == PROJECT_ROOT:
        raise FileNotFoundError("Project root could not be identified.")

    PROJECT_ROOT = PROJECT_ROOT.parent


# ============================================================
# 2. PATHS
# ============================================================

BASE_DIR = (
    PROJECT_ROOT
    / "data/processed/stocks/stock_data_v3"
)

SUMMARY_FILE = (
    BASE_DIR
    / "temporal_validation/stock_trading_date_validation.csv"
)

MISSING_FILE = (
    BASE_DIR
    / "temporal_validation/stock_missing_trading_sessions.csv"
)

AUDIT_FILE = (
    BASE_DIR
    / "audits/stock_trading_date_validation_audit.json"
)

DOWNLOAD_LOG = (
    PROJECT_ROOT
    / "data/raw/stocks/historical_v3/logs/stock_download_results.csv"
)


# ============================================================
# 3. LOAD OUTPUTS
# ============================================================

print("=" * 75)
print("STOCK TEMPORAL VALIDATION RESULTS INSPECTION")
print("=" * 75)

summary = pd.read_csv(SUMMARY_FILE)
missing = pd.read_csv(MISSING_FILE)
audit = json.loads(AUDIT_FILE.read_text(encoding="utf-8"))
download = pd.read_csv(DOWNLOAD_LOG)


# ============================================================
# 4. COMPLETENESS ANALYSIS
# ============================================================

print("\n[1] COMPLETENESS ANALYSIS")

valid_completeness = summary["Completeness_Pct"].dropna()

print("Symbols with completeness values:", len(valid_completeness))
print("100% complete:", (valid_completeness == 100).sum())
print("Below 100%:", (valid_completeness < 100).sum())
print("Minimum completeness:", valid_completeness.min())
print("Maximum completeness:", valid_completeness.max())

print("\nCompleteness distribution:")
print(
    summary["Completeness_Pct"]
    .round(4)
    .value_counts()
    .sort_index()
    .to_string()
)

print("\nSymbols below 100% completeness:")

below = summary[
    summary["Completeness_Pct"] < 100
][[
    "Original_Symbol",
    "First_Valid_Date",
    "Last_Valid_Date",
    "Active_SPY_Sessions",
    "Observed_SPY_Sessions",
    "Missing_SPY_Sessions",
    "Completeness_Pct",
]]

print(below.to_string(index=False))


# ============================================================
# 5. MISSING SESSION ANALYSIS
# ============================================================

print("\n[2] MISSING SESSION ANALYSIS")

print("Missing-session records:", len(missing))

if len(missing):
    print("\nMissing sessions by symbol:")
    print(
        missing.groupby("Original_Symbol")
        .size()
        .sort_values(ascending=False)
        .to_string()
    )

    print("\nMissing-session details:")
    print(missing.to_string(index=False))


# ============================================================
# 6. SOURCE ROW RECONCILIATION
# ============================================================

print("\n[3] DOWNLOAD LOG RECONCILIATION")

print(
    "Row-count mismatches:",
    int((~summary["Row_Count_Matches_Log"]).sum())
)

print("\nMismatched symbols:")

mismatch = summary[
    ~summary["Row_Count_Matches_Log"]
][[
    "Original_Symbol",
    "Source_Rows",
    "Download_Log_Rows",
    "Download_Status",
]]

print(mismatch.to_string(index=False))


# ============================================================
# 7. INVALID CLOSE INSPECTION
# ============================================================

print("\n[4] INVALID CLOSE SUMMARY")

invalid_close = summary[
    summary["Invalid_Close_Rows"] > 0
][[
    "Original_Symbol",
    "Source_Rows",
    "Valid_Close_Count",
    "Invalid_Close_Rows",
    "First_Valid_Date",
    "Last_Valid_Date",
    "Completeness_Pct",
]]

print(invalid_close.to_string(index=False))

print(
    "\nTotal invalid Close rows:",
    int(summary["Invalid_Close_Rows"].sum())
)


# ============================================================
# 8. DOWNLOAD STATUS RECONCILIATION
# ============================================================

print("\n[5] DOWNLOAD STATUS DISTRIBUTION")

print(
    download["Download_Status"]
    .value_counts(dropna=False)
    .to_string()
)

print("\nNo-data symbols:")

print(
    download.loc[
        download["Download_Status"] == "NO_USABLE_DATA",
        [
            "Original_Symbol",
            "Primary_Ticker",
            "Successful_Ticker",
            "Download_Status",
            "Returned_Rows",
            "Valid_Close_Count",
        ],
    ].to_string(index=False)
)


# ============================================================
# 9. AUDIT SUMMARY
# ============================================================

print("\n[6] AUDIT SUMMARY")

print(json.dumps(
    audit["results"],
    indent=4,
    ensure_ascii=False
))


# ============================================================
# 10. FINAL CHECK
# ============================================================

print("\n" + "=" * 75)
print("INSPECTION COMPLETED")
print("=" * 75)