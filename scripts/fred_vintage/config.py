from pathlib import Path
import os

from dotenv import load_dotenv


# ============================================================
# PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path.cwd().resolve()

while not (PROJECT_ROOT / "data").is_dir():
    if PROJECT_ROOT.parent == PROJECT_ROOT:
        raise FileNotFoundError("Project root not found.")
    PROJECT_ROOT = PROJECT_ROOT.parent


# ============================================================
# FRED API CONFIGURATION
# ============================================================

load_dotenv(PROJECT_ROOT / ".env")

FRED_API_KEY = os.getenv("FRED_API_KEY")

if not FRED_API_KEY:
    raise EnvironmentError(
        "FRED_API_KEY not found. Check your .env file."
    )


# ============================================================
# TARGET SERIES
# ============================================================

TARGET_SERIES = {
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
    "USREC": "NBER Recession Indicator",
    "NFCI": "National Financial Conditions Index",
    "BAMLH0A0HYM2": "ICE BofA US High Yield Index Option-Adjusted Spread"
}

# Used only when RUN_ALL_SERIES = False

SELECTED_SERIES = []


# ============================================================
# DATE CONFIGURATION
# ============================================================

OBSERVATION_START = "2021-12-01"
OBSERVATION_END = "2026-11-30"

REALTIME_START = "2021-12-01"
REALTIME_END = "2026-11-30"


# ============================================================
# FRED API OUTPUT CONFIGURATION
# ============================================================

OUTPUT_TYPE = 2


# ============================================================
# OUTPUT DIRECTORIES
# ============================================================

FRED_VINTAGE_DIR = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "economic"
    / "fred_vintage"
)

INDIVIDUAL_DIR = FRED_VINTAGE_DIR / "individual"

SUMMARY_DIR = FRED_VINTAGE_DIR / "summaries"

AUDIT_DIR = FRED_VINTAGE_DIR / "audits"


# ============================================================
# OUTPUT FILES
# ============================================================

HISTORICAL_VINTAGE_FILE = (
    FRED_VINTAGE_DIR
    / "fred_historical_vintage_long.csv"
)

INITIAL_RELEASE_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "economic"
    / "fred_initial_release_observations.csv"
)


# ============================================================
# PIPELINE SETTINGS
# ============================================================

EXPORT_INDIVIDUAL_FILES = True

EXPORT_WIDE_FILES = False

RUN_ALL_SERIES = True
