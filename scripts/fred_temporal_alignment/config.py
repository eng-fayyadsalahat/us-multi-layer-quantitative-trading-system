from pathlib import Path


# ============================================================
# PROJECT ROOT
# ============================================================

PROJECT_ROOT = Path(__file__).resolve()

while not (PROJECT_ROOT / "data").is_dir():

    if PROJECT_ROOT.parent == PROJECT_ROOT:
        raise FileNotFoundError(
            "Project root could not be identified."
        )

    PROJECT_ROOT = PROJECT_ROOT.parent


# ============================================================
# TARGET FRED SERIES
# ============================================================

TARGET_SERIES = [
    "DFF",
    "CPIAUCSL",
    "CPILFESL",
    "UNRATE",
    "PAYEMS",
    "DGS10",
    "DGS2",
    "DGS3MO",
    "VIXCLS",
    "INDPRO",
    "UMCSENT",
    "M2SL",
    "USREC",
    "NFCI",
    "BAMLH0A0HYM2",
]


# ============================================================
# INPUT PATHS
# ============================================================

FRED_VINTAGE_DIR = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "economic"
    / "fred_vintage"
)

INDIVIDUAL_VINTAGE_DIR = (
    FRED_VINTAGE_DIR
    / "individual"
)

TRADING_CALENDAR_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "market"
    / "trading_calendar.csv"
)


# ============================================================
# OUTPUT PATHS
# ============================================================

FRED_ALIGNMENT_DIR = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "economic"
    / "fred_alignment"
)

SUMMARY_DIR = (
    FRED_ALIGNMENT_DIR
    / "summaries"
)

AUDIT_DIR = (
    FRED_ALIGNMENT_DIR
    / "audits"
)

ALIGNED_DATA_FILE = (
    FRED_ALIGNMENT_DIR
    / "fred_historical_vintage_aligned.csv"
)

CALENDAR_MAPPING_FILE = (
    FRED_ALIGNMENT_DIR
    / "fred_vintage_calendar_mapping.csv"
)

SUMMARY_FILE = (
    SUMMARY_DIR
    / "fred_alignment_summary.csv"
)

AUDIT_FILE = (
    AUDIT_DIR
    / "fred_alignment_audit.json"
)


# ============================================================
# EXECUTION SETTINGS
# ============================================================

RUN_ALL_SERIES = True

SELECTED_SERIES = []

CHUNK_SIZE = 200_000

CSV_ENCODING = "utf-8"

CSV_DATE_FORMAT = "%Y-%m-%d"


# ============================================================
# ALIGNMENT SETTINGS
# ============================================================

# A vintage becomes usable only on the first SPY session
# strictly AFTER its vintage date.

STRICTLY_AFTER_VINTAGE_DATE = True

# Preserve missing values.
PRESERVE_MISSING_VALUES = True

# Preserve records outside the available trading calendar.
PRESERVE_UNMAPPED_RECORDS = True

# Use SPY trading calendar.
TRADING_CALENDAR_COLUMN = "Date"


# ============================================================
# CONFIGURATION VALIDATION
# ============================================================

def validate_config():

    errors = []

    if not INDIVIDUAL_VINTAGE_DIR.exists():
        errors.append(
            f"Vintage directory not found: {INDIVIDUAL_VINTAGE_DIR}"
        )

    if not TRADING_CALENDAR_FILE.exists():
        errors.append(
            f"Trading calendar not found: {TRADING_CALENDAR_FILE}"
        )

    if not RUN_ALL_SERIES:

        if not SELECTED_SERIES:
            errors.append(
                "SELECTED_SERIES must not be empty when "
                "RUN_ALL_SERIES=False."
            )

        unknown = set(SELECTED_SERIES) - set(TARGET_SERIES)

        if unknown:
            errors.append(
                f"Unknown FRED series: {sorted(unknown)}"
            )

    if CHUNK_SIZE <= 0:
        errors.append("CHUNK_SIZE must be positive.")

    if not STRICTLY_AFTER_VINTAGE_DATE:
        errors.append(
            "Strictly-after alignment must remain enabled."
        )

    if errors:

        raise ValueError(
            "\n".join(errors)
        )

    return True


if __name__ == "__main__":

    validate_config()

    print("=" * 70)
    print("FRED TEMPORAL ALIGNMENT CONFIGURATION")
    print("=" * 70)

    print("Project root:", PROJECT_ROOT)
    print("Target series:", len(TARGET_SERIES))

    print("Vintage directory:", INDIVIDUAL_VINTAGE_DIR)
    print("Trading calendar:", TRADING_CALENDAR_FILE)

    print("Output directory:", FRED_ALIGNMENT_DIR)

    print("Run all series:", RUN_ALL_SERIES)
    print("Chunk size:", CHUNK_SIZE)

    print("\nConfiguration validation: PASS")