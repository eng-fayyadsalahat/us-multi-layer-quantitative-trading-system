# Individual Stock Historical Data Download
## V3 — Historical Data Acquisition

### 1. Objective

This stage establishes the V3 historical daily price dataset for the approved US individual-stock universe.

The objective is to acquire historical OHLCV data for every symbol in the approved universe over a consistent date range, preserve the original and successfully resolved ticker symbols, and maintain a traceable record of download outcomes.

The V3 acquisition was designed as a complete rebuild rather than an incremental repair of earlier datasets. This provides a consistent acquisition period and configuration across the stock universe.

### 2. Source Universe

The acquisition used the approved stock universe master file:

`data/processed/stocks/us_stock_universe_master.csv`

The source universe contains:

- 5,445 records.
- 5,445 unique original symbols.
- No missing or duplicate universe symbols.

The master universe was used directly rather than the broader classification-candidate dataset.

No symbols were removed based on liquidity, historical completeness, or listing duration before downloading.

### 3. Data Source and Acquisition Configuration

Historical price data were retrieved using Yahoo Finance through `yfinance`.

The acquisition configuration was:

| Parameter | Configuration |
|---|---|
| Start date | 2021-12-01 |
| End date | 2026-12-01 (exclusive) |
| Last included date | 2026-11-30 |
| Interval | 1 day |
| Batch size | 75 symbols |
| `auto_adjust` | False |
| `actions` | False |
| Primary ticker attempt | Original universe symbol |
| Fallback convention | Dot-to-hyphen ticker conversion |
| Closing-price usability | Positive, non-missing Close |

Using `auto_adjust=False` preserves the distinction between `Close` and `Adj Close` in the downloaded source data.

The acquisition did not apply the SPY trading calendar. Calendar alignment was deliberately handled in the subsequent temporal validation stage.

### 4. Ticker Resolution Strategy

The downloader first attempted to retrieve data using each symbol's original ticker.

If the original ticker did not produce usable historical data with a positive `Close` value, the downloader attempted a fallback ticker using the dot-to-hyphen convention where applicable.

The original universe symbol and the successfully used Yahoo Finance ticker were both preserved.

This approach allows the resulting dataset to retain the original universe identity while recording the actual provider symbol used for acquisition.

Fallback records were stored separately from primary batch records. They were not merged into the primary batch files during acquisition.

### 5. Output Structure

The V3 raw data were stored under:

`data/raw/stocks/historical_v3/`

The directory structure is:

```text
data/raw/stocks/historical_v3/
├── batches/
├── fallback/
├── logs/
└── audits/
```

The primary acquisition produced 73 batch files.

The fallback acquisition produced 22 separate historical files.

Each historical source file contains the following nine columns:

| Column | Description |
|---|---|
| `Date` | Historical observation date |
| `Open` | Opening price |
| `High` | Highest price |
| `Low` | Lowest price |
| `Close` | Unadjusted closing price |
| `Adj Close` | Adjusted closing price |
| `Volume` | Trading volume |
| `Original_Symbol` | Symbol from the approved universe |
| `YFinance_Ticker` | Ticker successfully used with Yahoo Finance |

The structure preserves both source identity and provider-level ticker resolution.

### 6. Download Execution Results

The downloader processed all 5,445 symbols.

The final execution status was:

| Download Status | Symbols |
|---|---:|
| `SUCCESS_PRIMARY` | 5,415 |
| `SUCCESS_FALLBACK` | 22 |
| `NO_USABLE_DATA` | 8 |
| **Total** | **5,445** |

The acquisition generated:

| Metric | Result |
|---|---:|
| Universe symbols | 5,445 |
| Primary batch files | 73 |
| Fallback files | 22 |
| Total historical files | 95 |
| Valid positive Close observations | 5,798,032 |
| Duplicate symbols in execution accounting | 0 |
| Missing universe symbols in execution accounting | 0 |
| Unexpected symbols in execution accounting | 0 |
| Approximate execution duration | 21.97 minutes |

All universe symbols were accounted for in the execution results.

The eight symbols with no usable data were retained in the execution log rather than silently omitted.

### 7. Execution Logs and Auditability

The downloader generated an execution log:

`data/raw/stocks/historical_v3/logs/stock_download_results.csv`

This file records the download outcome for each universe symbol, including its status and relevant acquisition information.

The execution summary is:

`data/raw/stocks/historical_v3/logs/stock_download_summary.json`

Together, these files provide a traceable record of the acquisition process and its overall results.

The subsequent independent temporal review also reconciled the historical source files with the download log and confirmed that the recorded source-file row counts matched the execution records.

### 8. Data Preservation and Versioning

V3 was created as a separate acquisition version.

Earlier historical datasets were preserved:

- `data/raw/stocks/historical/`
- `data/raw/stocks/historical_v2/`

Neither directory was overwritten or deleted.

The new dataset is stored independently under:

`data/raw/stocks/historical_v3/`

The separate Tiingo AAPL reference file:

`data/raw/tiingo/AAPL.parquet`

was not incorporated into the V3 acquisition. Its intended role remains separate pending a dedicated decision.

### 9. Scope Boundaries

This stage is an acquisition stage, not a complete data-quality approval.

The downloader does not establish:

- Price correctness or economic plausibility.
- OHLC consistency.
- Adjusted-price correctness.
- Corporate-action completeness.
- Trading-calendar completeness.
- Liquidity or tradability.
- Eligibility for future trading strategies.

No missing prices or trading sessions were artificially filled during acquisition.

Temporal integrity was assessed separately in Stage 07.4.2, while price-quality validation remains a distinct subsequent task.

### 10. Final Assessment

The V3 historical acquisition completed successfully for the full 5,445-symbol universe in terms of execution accounting.

The resulting dataset contains:

- 5,415 primary-download successes.
- 22 fallback-download successes.
- 8 symbols with no usable historical data.
- 95 separate historical source files.
- 5,798,032 valid positive closing-price observations.

The original ticker identity, provider ticker, raw historical values, and download outcomes were preserved.

**Stage Outcome: DOWNLOAD EXECUTION COMPLETED.**

This confirms successful execution and traceability of the acquisition process. It does not constitute final approval of historical price quality or strategy readiness.
