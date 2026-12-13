from pathlib import Path
import pandas as pd
import sys


# ============================================================
# 1. PROJECT ROOT DISCOVERY
# ============================================================

PROJECT_ROOT = Path.cwd().resolve()

while not (PROJECT_ROOT / "data").is_dir():
    if PROJECT_ROOT.parent == PROJECT_ROOT:
        raise FileNotFoundError("Project root could not be identified.")

    PROJECT_ROOT = PROJECT_ROOT.parent

print("=" * 70)
print("STOCK V3 INPUT INSPECTION")
print("=" * 70)
print(f"Project root: {PROJECT_ROOT}")


# ============================================================
# 2. DEFINE INPUT PATHS
# ============================================================

BATCH_DIR = (
    PROJECT_ROOT
    / "data/raw/stocks/historical_v3/batches"
)

FALLBACK_DIR = (
    PROJECT_ROOT
    / "data/raw/stocks/historical_v3/fallback"
)

CALENDAR_FILE = (
    PROJECT_ROOT
    / "data/processed/market/trading_calendar.csv"
)


# ============================================================
# 3. HELPER FUNCTION
# ============================================================

def inspect_csv(path, label, rows=5):

    print("\n" + "=" * 70)
    print(label)
    print("=" * 70)

    if not path.exists():
        print(f"ERROR: File or directory not found: {path}")
        return

    try:
        df = pd.read_csv(path, nrows=rows)

        print(f"File: {path}")
        print(f"Columns: {df.columns.tolist()}")
        print("\nSample:")
        print(df.to_string(index=False))

    except Exception as exc:
        print(f"ERROR reading {path}")
        print(f"{type(exc).__name__}: {exc}")


# ============================================================
# 4. INSPECT BATCH FILES
# ============================================================

print("\n" + "=" * 70)
print("BATCH DIRECTORY")
print("=" * 70)

if not BATCH_DIR.exists():
    print(f"ERROR: Directory not found: {BATCH_DIR}")
else:
    batch_files = sorted(BATCH_DIR.glob("*.csv.gz"))

    print(f"Directory: {BATCH_DIR}")
    print(f"Batch files found: {len(batch_files)}")

    if batch_files:
        inspect_csv(
            batch_files[0],
            "BATCH FILE SAMPLE"
        )
    else:
        print("WARNING: No .csv.gz batch files found.")


# ============================================================
# 5. INSPECT FALLBACK FILES
# ============================================================

print("\n" + "=" * 70)
print("FALLBACK DIRECTORY")
print("=" * 70)

if not FALLBACK_DIR.exists():
    print(f"ERROR: Directory not found: {FALLBACK_DIR}")
else:
    fallback_files = sorted(FALLBACK_DIR.glob("*.csv.gz"))

    print(f"Directory: {FALLBACK_DIR}")
    print(f"Fallback files found: {len(fallback_files)}")

    if fallback_files:
        inspect_csv(
            fallback_files[0],
            "FALLBACK FILE SAMPLE"
        )
    else:
        print("WARNING: No .csv.gz fallback files found.")


# ============================================================
# 6. INSPECT APPROVED TRADING CALENDAR
# ============================================================

inspect_csv(
    CALENDAR_FILE,
    "APPROVED SPY TRADING CALENDAR",
    rows=5
)

if CALENDAR_FILE.exists():

    try:
        calendar = pd.read_csv(CALENDAR_FILE)

        print("\nCalendar Summary:")
        print(f"Shape: {calendar.shape}")

        if "Date" in calendar.columns:
            dates = pd.to_datetime(
                calendar["Date"],
                errors="coerce"
            )

            print(f"First date: {dates.min()}")
            print(f"Last date: {dates.max()}")
            print(f"Unique dates: {dates.nunique()}")
            print(f"Invalid dates: {dates.isna().sum()}")

    except Exception as exc:
        print(f"ERROR inspecting calendar: {exc}")


# ============================================================
# 7. INSPECT DOWNLOAD RESULTS
# ============================================================

DOWNLOAD_LOG = (
    PROJECT_ROOT
    / "data/raw/stocks/historical_v3/logs/stock_download_results.csv"
)

inspect_csv(
    DOWNLOAD_LOG,
    "STOCK DOWNLOAD RESULTS",
    rows=5
)


# ============================================================
# 8. COMPLETION
# ============================================================

print("\n" + "=" * 70)
print("INSPECTION COMPLETED")
print("=" * 70)
print("No source files were modified.")
