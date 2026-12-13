# Individual Stock Historical Data Download
## V3 — Summary

### Objective

Acquire a consistent five-year daily historical dataset for the approved US individual-stock universe, preserving original ticker identities, provider ticker mappings, and download outcomes.

### Source and Configuration

- Source universe: `data/processed/stocks/us_stock_universe_master.csv`
- Data provider: Yahoo Finance (`yfinance`)
- Start date: December 1, 2021
- End date: December 1, 2026 (exclusive)
- Last included date: November 30, 2026
- Interval: Daily
- Batch size: 75 symbols
- `auto_adjust=False`
- `actions=False`

The downloader attempted each original ticker first and used dot-to-hyphen fallback resolution when the original ticker did not produce a usable positive closing price.

### Execution Results

| Metric | Result |
|---|---:|
| Universe symbols | 5,445 |
| Primary successes | 5,415 |
| Fallback successes | 22 |
| Symbols without usable data | 8 |
| Primary batch files | 73 |
| Fallback files | 22 |
| Total historical files | 95 |
| Valid positive Close observations | 5,798,032 |
| Execution duration | Approximately 21.97 minutes |

All universe symbols were accounted for in the execution log, with no duplicate, missing, or unexpected symbols in the execution accounting.

### Output Locations

Raw historical data:

`data/raw/stocks/historical_v3/`

Execution log:

`data/raw/stocks/historical_v3/logs/stock_download_results.csv`

Execution summary:

`data/raw/stocks/historical_v3/logs/stock_download_summary.json`

Each source file preserves nine fields, including OHLCV values, `Original_Symbol`, and `YFinance_Ticker`.

### Data Preservation

V3 was created separately without overwriting or deleting the earlier `historical/` and `historical_v2/` datasets.

Primary and fallback files remain separate. The Tiingo AAPL parquet file was not merged into this dataset.

### Scope and Limitations

This stage covers historical data acquisition and execution traceability only. It does not establish price quality, trading-calendar completeness, liquidity, or strategy eligibility.

Temporal validation was performed separately in Stage 07.4.2. Price-quality validation remains a separate subsequent stage.

### Final Outcome

**DOWNLOAD EXECUTION COMPLETED**

The V3 acquisition produced 95 historical files covering the full 5,445-symbol universe in its execution accounting, with 5,798,032 valid positive closing-price observations and all download outcomes documented.
