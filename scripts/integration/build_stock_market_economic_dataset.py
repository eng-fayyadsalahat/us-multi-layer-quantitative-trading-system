from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq


# ============================================================
# 1. PROJECT ROOT
# ============================================================

PROJECT_ROOT = Path.cwd().resolve()

while not (PROJECT_ROOT / "data").is_dir():
    if PROJECT_ROOT.parent == PROJECT_ROOT:
        raise FileNotFoundError("Project root could not be identified.")
    PROJECT_ROOT = PROJECT_ROOT.parent


# ============================================================
# 2. PATHS
# ============================================================

RAW_STOCK_DIR = PROJECT_ROOT / "data/raw/stocks/historical_v3"
MARKET_DIR = PROJECT_ROOT / "data/raw/market"
ECONOMIC_FILE = (
    PROJECT_ROOT
    / "data/processed/economic/integration/daily_integration/"
    / "economic_integrated_daily.csv"
)
CALENDAR_FILE = PROJECT_ROOT / "data/processed/market/trading_calendar.csv"
UNIVERSE_FILE = PROJECT_ROOT / "data/processed/stocks/us_stock_universe_master.csv"

OUTPUT_DIR = (
    PROJECT_ROOT / "data/processed/integration/stock_market_economic"
)
AUDIT_DIR = OUTPUT_DIR / "audits"
MANIFEST_DIR = OUTPUT_DIR / "manifests"

PARQUET_FILE = OUTPUT_DIR / "stock_market_economic_daily.parquet"
AUDIT_FILE = AUDIT_DIR / "stock_market_economic_integration_audit.json"
MANIFEST_FILE = MANIFEST_DIR / "integration_source_manifest.json"


# ============================================================
# 3. CONFIGURATION
# ============================================================

STOCK_REQUIRED_COLUMNS = [
    "Date", "Open", "High", "Low", "Close",
    "Adj Close", "Volume", "Original_Symbol", "YFinance_Ticker",
]

ETF_TICKERS = [
    "DIA", "IWM", "QQQ", "SPY",
    "XLB", "XLC", "XLE", "XLF", "XLI",
    "XLK", "XLP", "XLRE", "XLU", "XLV", "XLY",
]

ETF_COLUMNS = [
    "Adj Close", "Capital_Gains", "Close", "Dividends",
    "High", "Low", "Open", "Stock Splits", "Volume",
]

EXPECTED_STOCK_ROWS = 5_798_033
EXPECTED_STOCK_SYMBOLS = 5_437
EXPECTED_ETF_COUNT = 15
EXPECTED_ECONOMIC_COLUMNS = 172
EXPECTED_OUTPUT_COLUMNS = 315

DATE_COLUMNS = {"Date"}


# ============================================================
# 4. UTILITIES
# ============================================================

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def parse_date_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Convert the main Date and all date metadata columns."""

    for column in df.columns:
        if (
            column == "Date"
            or column.endswith("_Date")
            or column.endswith("_Business_Day")
        ):
            df[column] = pd.to_datetime(df[column], errors="coerce")

    return df


def load_etf_file(ticker: str, approved_dates: pd.DatetimeIndex) -> pd.DataFrame:
    folder = "market_etfs" if ticker in {"DIA", "IWM", "QQQ", "SPY"} else "sector_etfs"
    path = MARKET_DIR / folder / f"{ticker}.csv"

    if not path.is_file():
        raise FileNotFoundError(f"ETF source file not found: {path}")

    df = pd.read_csv(path)
    df = parse_date_columns(df)

    required = ["Date", *ETF_COLUMNS]
    missing = sorted(set(required) - set(df.columns))

    if missing:
        raise ValueError(f"{ticker}: missing ETF columns: {missing}")

    if df["Date"].isna().any():
        raise ValueError(f"{ticker}: invalid ETF dates found.")

    if df["Date"].duplicated().any():
        raise ValueError(f"{ticker}: duplicate ETF dates found.")

    if len(df) != len(approved_dates):
        raise ValueError(f"{ticker}: unexpected ETF row count.")

    if not df["Date"].sort_values().reset_index(drop=True).equals(
        pd.Series(approved_dates, name="Date")
    ):
        raise ValueError(f"{ticker}: ETF dates do not match approved calendar.")

    df = df[["Date", *ETF_COLUMNS]].copy()

    rename_map = {
        column: f"{ticker}_{column.replace(' ', '_')}"
        for column in ETF_COLUMNS
    }

    df.rename(columns=rename_map, inplace=True)

    for column in df.columns:
        if column != "Date":
            df[column] = pd.to_numeric(df[column], errors="coerce").astype("float64")

    return df


# ============================================================
# 5. OUTPUT DIRECTORY SAFETY
# ============================================================

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
AUDIT_DIR.mkdir(parents=True, exist_ok=True)
MANIFEST_DIR.mkdir(parents=True, exist_ok=True)

if PARQUET_FILE.exists():
    raise FileExistsError(
        f"Output already exists; refusing to overwrite:\n{PARQUET_FILE}"
    )


# ============================================================
# 6. DISCOVER SOURCE FILES
# ============================================================

stock_files = sorted(
    list((RAW_STOCK_DIR / "batches").glob("*.csv.gz"))
    + list((RAW_STOCK_DIR / "fallback").glob("*.csv.gz"))
)

if len(stock_files) != 95:
    raise AssertionError(
        f"Expected 95 stock source files; discovered {len(stock_files)}."
    )

calendar = pd.read_csv(CALENDAR_FILE)
calendar = parse_date_columns(calendar)

if calendar["Date"].isna().any() or calendar["Date"].duplicated().any():
    raise ValueError("Approved trading calendar contains invalid or duplicate dates.")

approved_dates = pd.DatetimeIndex(calendar["Date"].sort_values())

if len(approved_dates) != 1254:
    raise AssertionError("Expected 1,254 approved trading sessions.")

universe = pd.read_csv(UNIVERSE_FILE)

if "Original_Symbol" not in universe.columns:
    raise KeyError("Universe master has no Original_Symbol column.")

universe_symbols = set(universe["Original_Symbol"].dropna().astype(str))

economic = pd.read_csv(ECONOMIC_FILE)
economic = parse_date_columns(economic)

if economic.shape != (1254, EXPECTED_ECONOMIC_COLUMNS):
    raise AssertionError(
        f"Unexpected economic dataset shape: {economic.shape}"
    )

if economic["Date"].isna().any() or economic["Date"].duplicated().any():
    raise ValueError("Economic dataset contains invalid or duplicate dates.")

if not economic["Date"].sort_values().reset_index(drop=True).equals(
    pd.Series(approved_dates, name="Date")
):
    raise ValueError("Economic dates do not match the approved trading calendar.")

# Prefix all non-Date economic columns to make their origin explicit.
economic_columns = {
    column: f"ECON_{column}"
    for column in economic.columns
    if column != "Date"
}
economic.rename(columns=economic_columns, inplace=True)


# ============================================================
# 7. VERIFY ECONOMIC AVAILABILITY DATES
# ============================================================

availability_columns = [
    column for column in economic.columns
    if column.endswith("_Available_From_Date")
]

future_availability_violations = {}

for column in availability_columns:
    available = economic[column].notna()
    violations = (
        available
        & (economic[column] > economic["Date"])
    )

    count = int(violations.sum())

    if count:
        future_availability_violations[column] = count

if future_availability_violations:
    raise ValueError(
        "Future economic availability dates detected: "
        f"{future_availability_violations}"
    )


# ============================================================
# 8. LOAD AND VALIDATE ALL ETF DATA
# ============================================================

etf_frames = {
    ticker: load_etf_file(ticker, approved_dates)
    for ticker in ETF_TICKERS
}

if len(etf_frames) != EXPECTED_ETF_COUNT:
    raise AssertionError("ETF count mismatch.")

market = etf_frames[ETF_TICKERS[0]].copy()

for ticker in ETF_TICKERS[1:]:
    market = market.merge(
        etf_frames[ticker],
        on="Date",
        how="inner",
        validate="one_to_one",
    )

if len(market) != 1254:
    raise AssertionError("Merged ETF dataset does not contain 1,254 dates.")


# ============================================================
# 9. PREPARE DAILY REFERENCE DATA
# ============================================================

daily_reference = market.merge(
    economic,
    on="Date",
    how="inner",
    validate="one_to_one",
)

if len(daily_reference) != 1254:
    raise AssertionError("Daily reference merge changed the calendar row count.")

if daily_reference["Date"].duplicated().any():
    raise AssertionError("Daily reference dates are not unique.")


# ============================================================
# 10. BUILD SOURCE MANIFEST
# ============================================================

source_files = (
    stock_files
    + [
        MARKET_DIR / (
            "market_etfs" if ticker in {"DIA", "IWM", "QQQ", "SPY"}
            else "sector_etfs"
        ) / f"{ticker}.csv"
        for ticker in ETF_TICKERS
    ]
    + [ECONOMIC_FILE, CALENDAR_FILE, UNIVERSE_FILE]
)

manifest_entries = []

for index, path in enumerate(source_files, start=1):
    if not path.is_file():
        raise FileNotFoundError(f"Source file missing: {path}")

    manifest_entries.append({
        "relative_path": str(path.relative_to(PROJECT_ROOT)),
        "size_bytes": path.stat().st_size,
        "sha256": sha256_file(path),
    })

    if index % 10 == 0:
        print(f"Hashed {index}/{len(source_files)} source files")


manifest = {
    "stage": "07.5",
    "stage_name": "Stock, Market & Economic Data Integration",
    "source_file_count": len(manifest_entries),
    "stock_source_file_count": len(stock_files),
    "etf_source_file_count": len(ETF_TICKERS),
    "source_files": manifest_entries,
}

MANIFEST_FILE.write_text(
    json.dumps(manifest, indent=2),
    encoding="utf-8",
)


# ============================================================
# 11. STREAM STOCK FILES INTO PARQUET
# ============================================================

writer = None
total_rows = 0
symbols_seen = set()
unexpected_symbols = set()
invalid_stock_dates = 0
out_of_calendar_dates = 0
date_min = None
date_max = None
started = time.time()

calendar_set = set(approved_dates)

try:
    for file_index, path in enumerate(stock_files, start=1):

        stock = pd.read_csv(path, compression="infer")

        missing_columns = sorted(
            set(STOCK_REQUIRED_COLUMNS) - set(stock.columns)
        )

        if missing_columns:
            raise ValueError(
                f"{path.name}: missing stock columns {missing_columns}"
            )

        stock = stock[STOCK_REQUIRED_COLUMNS].copy()
        stock = parse_date_columns(stock)

        invalid_dates = stock["Date"].isna()
        invalid_stock_dates += int(invalid_dates.sum())

        if invalid_dates.any():
            raise ValueError(f"{path.name}: invalid stock dates found.")

        if not stock["Date"].isin(calendar_set).all():
            bad_dates = stock.loc[
                ~stock["Date"].isin(calendar_set), "Date"
            ].head().tolist()

            out_of_calendar_dates += len(
                stock.loc[~stock["Date"].isin(calendar_set)]
            )

            raise ValueError(
                f"{path.name}: stock dates outside approved calendar: {bad_dates}"
            )

        stock["Original_Symbol"] = stock["Original_Symbol"].astype(str)
        stock["YFinance_Ticker"] = stock["YFinance_Ticker"].astype(str)

        current_symbols = set(stock["Original_Symbol"].unique())
        symbols_seen.update(current_symbols)
        unexpected_symbols.update(current_symbols - universe_symbols)

        for column in [
            "Open", "High", "Low", "Close", "Adj Close", "Volume"
        ]:
            stock[column] = pd.to_numeric(
                stock[column], errors="coerce"
            ).astype("float64")

        enriched = stock.merge(
            daily_reference,
            on="Date",
            how="left",
            validate="many_to_one",
            indicator=True,
        )

        unmatched = int((enriched["_merge"] != "both").sum())

        if unmatched:
            raise AssertionError(
                f"{path.name}: {unmatched} stock rows failed daily enrichment."
            )

        enriched.drop(columns="_merge", inplace=True)

        # Stable output order: stock fields, ETFs, economic fields.
        enriched = enriched[
            STOCK_REQUIRED_COLUMNS
            + [
                column for column in daily_reference.columns
                if column != "Date"
            ]
        ]

        if len(enriched.columns) != EXPECTED_OUTPUT_COLUMNS:
            raise AssertionError(
                f"Unexpected output column count: {len(enriched.columns)}"
            )

        table = pa.Table.from_pandas(
            enriched,
            preserve_index=False,
        )

        if writer is None:
            writer = pq.ParquetWriter(
                PARQUET_FILE,
                table.schema,
                compression="zstd",
            )
        else:
            table = table.cast(writer.schema)

        writer.write_table(table)

        total_rows += len(enriched)

        current_min = enriched["Date"].min()
        current_max = enriched["Date"].max()

        date_min = current_min if date_min is None else min(date_min, current_min)
        date_max = current_max if date_max is None else max(date_max, current_max)

        print(
            f"[{file_index:02d}/{len(stock_files)}] "
            f"{path.name}: {len(enriched):,} rows | "
            f"Total: {total_rows:,}"
        )

finally:
    if writer is not None:
        writer.close()


# ============================================================
# 12. FINAL BUILD ASSERTIONS
# ============================================================

if total_rows != EXPECTED_STOCK_ROWS:
    raise AssertionError(
        f"Expected {EXPECTED_STOCK_ROWS:,} rows; produced {total_rows:,}."
    )

if len(symbols_seen) != EXPECTED_STOCK_SYMBOLS:
    raise AssertionError(
        f"Expected {EXPECTED_STOCK_SYMBOLS:,} symbols; "
        f"found {len(symbols_seen):,}."
    )

if unexpected_symbols:
    raise AssertionError(
        f"Unexpected stock symbols detected: {sorted(unexpected_symbols)}"
    )

if invalid_stock_dates != 0 or out_of_calendar_dates != 0:
    raise AssertionError("Stock date validation failed.")

if not PARQUET_FILE.exists() or PARQUET_FILE.stat().st_size == 0:
    raise AssertionError("Parquet output is missing or empty.")


# ============================================================
# 13. PARQUET STRUCTURAL VERIFICATION
# ============================================================

parquet_file = pq.ParquetFile(PARQUET_FILE)

parquet_rows = parquet_file.metadata.num_rows
parquet_columns = len(parquet_file.schema.names)

if parquet_rows != EXPECTED_STOCK_ROWS:
    raise AssertionError("Parquet metadata row count mismatch.")

if parquet_columns != EXPECTED_OUTPUT_COLUMNS:
    raise AssertionError("Parquet metadata column count mismatch.")


# ============================================================
# 14. AUDIT
# ============================================================

elapsed_seconds = round(time.time() - started, 2)

audit = {
    "stage": "07.5",
    "stage_name": "Stock, Market & Economic Data Integration",
    "status": "BUILD_PASS",
    "output": str(PARQUET_FILE.relative_to(PROJECT_ROOT)),
    "output_format": "Parquet",
    "compression": "zstd",
    "stock_source_files": len(stock_files),
    "etf_source_files": len(ETF_TICKERS),
    "economic_source": str(ECONOMIC_FILE.relative_to(PROJECT_ROOT)),
    "trading_calendar_sessions": len(approved_dates),
    "universe_symbols": len(universe_symbols),
    "symbols_with_stock_records": len(symbols_seen),
    "stock_rows_written": total_rows,
    "output_rows": parquet_rows,
    "output_columns": parquet_columns,
    "expected_output_columns": EXPECTED_OUTPUT_COLUMNS,
    "date_min": str(date_min.date()),
    "date_max": str(date_max.date()),
    "invalid_stock_dates": invalid_stock_dates,
    "out_of_calendar_dates": out_of_calendar_dates,
    "unexpected_symbols": sorted(unexpected_symbols),
    "future_economic_availability_violations": (
        future_availability_violations
    ),
    "source_manifest": str(MANIFEST_FILE.relative_to(PROJECT_ROOT)),
    "output_size_bytes": PARQUET_FILE.stat().st_size,
    "elapsed_seconds": elapsed_seconds,
    "raw_sources_modified": False,
    "notes": [
        "Stock rows were preserved; no Cartesian stock-date grid was created.",
        "Market ETF and economic data were joined using Date.",
        "FRED and Treasury availability metadata were preserved.",
        "USREC remains a reference-only economic series.",
        "Close-based daily market data must be treated as available after session close.",
        "Downstream strategy execution should account for close-to-next-session timing.",
        "This build audit is not an independent review or final stage approval.",
    ],
}

AUDIT_FILE.write_text(
    json.dumps(audit, indent=2),
    encoding="utf-8",
)

print("\n" + "=" * 75)
print("STOCK, MARKET & ECONOMIC INTEGRATION BUILD")
print("=" * 75)
print(f"Status:             {audit['status']}")
print(f"Rows:               {parquet_rows:,}")
print(f"Columns:            {parquet_columns}")
print(f"Symbols:            {len(symbols_seen):,}")
print(f"Date range:         {date_min.date()} → {date_max.date()}")
print(f"Parquet size:       {PARQUET_FILE.stat().st_size / (1024**3):.3f} GB")
print(f"Execution time:     {elapsed_seconds:,.2f} seconds")
print(f"Audit:              {AUDIT_FILE}")
print(f"Manifest:           {MANIFEST_FILE}")
print("=" * 75)