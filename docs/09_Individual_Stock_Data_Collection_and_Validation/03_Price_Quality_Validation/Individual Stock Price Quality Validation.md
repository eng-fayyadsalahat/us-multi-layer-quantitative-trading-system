# Individual Stock Price Quality Validation
## Stage 07.4.3 — Detailed Technical Report

### 1. Stage Overview

The Individual Stock Price Quality Validation stage evaluated the integrity, consistency, and statistical behavior of historical daily stock-price data acquired for the US stock universe.

The validation covered missing and invalid values, OHLC consistency, adjusted prices, daily returns, trading volume, symbol consistency, duplicate records, and unusual market movements.

The objective was to identify data-quality problems without automatically removing securities or modifying the original historical source files.

**Final Stage Status: APPROVED_WITH_DOCUMENTED_EXCEPTIONS**

**Independent Review Result: PASS**

All 38 final independent review checks passed, with zero failed checks. Documented exceptions were retained and explicitly reported.

### 2. Input Data

| Item | Result |
|---|---:|
| Source universe | 5,445 symbols |
| Symbols with usable historical data | 5,437 |
| Batch source files | 73 |
| Fallback source files | 22 |
| Total historical source files | 95 |
| Total source observations | 5,798,033 |
| Trading calendar sessions | 1,254 |
| Historical period | 2021-12-01 to 2026-11-30 |

The source data were obtained from Yahoo Finance through the project's historical data acquisition workflow.

The original raw files were preserved throughout the validation process.

### 3. Validation Scope

The following validation dimensions were implemented:

#### 3.1 Missing and Invalid Values

The validation examined:

- Open
- High
- Low
- Close
- Adjusted Close
- Volume

Missing, non-finite, non-positive, and negative values were evaluated according to their respective data-quality rules.

Missing adjusted prices and missing volume were treated as warnings rather than automatically invalidating an entire security. Zero volume was also treated as a warning.

#### 3.2 OHLC Consistency

The following relationships were checked:

- High >= max(Open, Close)
- Low <= min(Open, Close)
- High >= Low

One OHLC violation was identified:

- Symbol: SHEL
- Date: 2023-01-24
- Issue: LOW_ABOVE_OPEN

The original record was retained. No unsupported assumption was made about which individual price field was responsible.

#### 3.3 Adjusted Price Validation

The adjustment ratio was evaluated using:

Adjustment_Ratio = Adj Close / Close

The review identified 2,226 non-positive Adjusted Close observations across four symbols:

- AVZO: 1,249
- DEC: 502
- NFE: 273
- CBIO: 202

These observations were documented without assuming an unverified cause or deleting the affected securities.

Close and Adjusted Close were kept conceptually separate in subsequent diagnostics.

#### 3.4 Daily Return Diagnostics

Daily returns were independently reconstructed using consecutive approved SPY trading-calendar sessions.

Both Close-based and Adjusted-Close-based returns were examined.

Unusually large price movements were classified as anomalies requiring attention, not automatically as invalid observations.

The review confirmed that large opening gaps can produce extreme daily returns even when OHLC relationships remain consistent.

No automatic deletion was applied to extreme-return observations.

#### 3.5 Volume Diagnostics

Volume was evaluated for:

- Missing values
- Zero values
- Negative values
- Unusual changes relative to historical behavior
- Robust deviations in log-transformed volume

Large volume changes were retained as anomaly flags rather than treated as definitive data errors.

#### 3.6 Symbol and Duplicate Validation

The independent review confirmed:

- No duplicate Original_Symbol-Date records.
- No unexpected symbols.
- No contradictory ticker mappings.
- No missing ticker mappings.
- No overlap between primary and fallback symbol groups.
- Eight universe symbols without usable historical data.

No securities were excluded from the original universe.

### 4. Independent Robust Anomaly Detection

An independent anomaly-detection procedure was implemented using historical observations only.

Configuration:

| Parameter | Value |
|---|---:|
| Rolling historical window | 60 trading observations |
| Minimum previous valid observations | 30 |
| Robust Z-score threshold | 6 |
| Robust Z-score formula | 0.6745 × (Current - Median) / MAD |
| Look-ahead policy | Previous observations only |
| Automatic deletion | Disabled |

The procedure evaluated:

- Close returns
- Adjusted Close returns
- Log-transformed volume

Independent results:

| Feature | Eligible Observations | Anomalies | Affected Symbols |
|---|---:|---:|---:|
| Close Return | 5,370,653 | 43,556 | 4,907 |
| Adjusted Close Return | 5,368,780 | 43,470 | 4,898 |
| Log Volume | 5,396,769 | 22,614 | 4,355 |

The independent output contained 60,068 unique event records across 5,056 affected symbols.

The feature-level anomaly counts are not additive unique-event counts because a single event can be anomalous across multiple features.

### 5. Reconciliation with Original Validation Results

The independent anomaly records were reconciled against the original script outputs.

| Feature | Original Script | Independent Review | Matched | Script Only | Independent Only |
|---|---:|---:|---:|---:|---:|
| Close Return | 44,657 | 43,556 | 43,556 | 1,101 | 0 |
| Adjusted Close Return | 44,578 | 43,470 | 43,470 | 1,108 | 0 |
| Log Volume | 23,015 | 22,614 | 22,614 | 401 | 0 |
| **Total** | **112,250** | **109,640** | **109,640** | **2,610** | **0** |

All independently detected anomalies were present in the original script's results.

The 2,610 script-only records were retained as differences requiring interpretation, not automatically classified as false positives.

Differences may arise from implementation details, rolling-window construction, and valid-history selection.

### 6. Original Quality Classification

The original quality summary contained 5,437 validated symbols.

| Quality Status | Symbols |
|---|---:|
| PASS | 138 |
| PASS_WITH_WARNINGS | 5,293 |
| REVIEW_REQUIRED | 6 |
| **Total** | **5,437** |

The 112,781 records in the original invalid-price-record output include warnings as well as actual invalid conditions. They must not be interpreted as 112,781 confirmed invalid prices.

### 7. Documented Exceptions

The following exceptions were retained:

1. Eight universe symbols had no usable historical data: CRMT, DSGR, HZO, PSNL, SST, SVA, SXTP, and TGHL.
2. Six securities were classified as REVIEW_REQUIRED.
3. One OHLC inconsistency was identified for SHEL on 2023-01-24.
4. A total of 2,226 non-positive Adjusted Close observations were identified across AVZO, DEC, NFE, and CBIO.
5. Large return and volume movements were retained as anomaly flags rather than automatically invalidated.
6. Some differences remained between original and independent anomaly implementations.

These exceptions do not invalidate the successful completion of the validation stage. They are explicitly documented for downstream research and modeling decisions.

### 8. Audit Reconciliation

The automated audit reconciliation confirmed agreement between the original audit records, generated CSV outputs, and independent validation results.

Key findings:

- Source file counts reconciled.
- Source row counts reconciled.
- Universe and validated-symbol counts reconciled.
- Temporal and duplicate checks reconciled.
- Price-quality output counts reconciled.
- Quality-status distributions reconciled.
- Independent anomaly outputs reconciled.
- Symbol consistency checks reconciled.
- No failed audit checks.

The audit reconciliation completed with:

- 38 PASS checks
- 1 documented REVIEW condition
- 0 FAIL checks

The REVIEW condition concerned the eight universe symbols without usable historical data.

### 9. Source Integrity Verification

A separate source-integrity verification calculated SHA-256 hashes for all 95 historical source files.

| Integrity Check | Result |
|---|---|
| Expected source files | 95 |
| Successfully hashed files | 95 |
| Hash errors | 0 |
| Metadata changes during hashing | 0 |
| Manifest saved and reloaded | PASS |
| JSON audit saved and reloaded | PASS |
| Aggregate hash reconstruction | MATCH |

Aggregate Manifest SHA-256:

`3a5f7404a20ebefa0e7c8a5318d9a0c26fc79fadd38acf81cd5f30aea7661970`

The integrity procedure established a current per-file hash baseline. It did not claim historical equality with the original download because a comparable historical per-file manifest was not used in this verification.

### 10. Final Independent Review

The final independent review reported:

| Metric | Result |
|---|---:|
| Total final review checks | 38 |
| Passed | 38 |
| Failed | 0 |
| Universe symbols | 5,445 |
| Validated symbols | 5,437 |
| Missing symbols | 8 |
| Review-required symbols | 6 |
| OHLC violations | 1 |
| Independent robust anomaly records | 60,068 |

**Final Independent Review Result: PASS_WITH_DOCUMENTED_EXCEPTIONS**

### 11. Approval Decision

The user explicitly approved this stage following the successful final independent review.

**Final Approval Status: APPROVED_WITH_DOCUMENTED_EXCEPTIONS**

The stage passed all 38 final independent review checks, with zero failures.

The documented exceptions remain part of the research dataset's audit trail. No raw historical source files were modified, and no symbols were excluded.

### 12. Output Structure

Main validation outputs:

`data/processed/stocks/stock_data_v3/price_quality/`

Independent review outputs:

`data/processed/stocks/stock_data_v3/price_quality/independent_review/`

Audit reconciliation:

`data/processed/stocks/stock_data_v3/price_quality/independent_review/reconciliation/`

Source integrity:

`data/processed/stocks/stock_data_v3/price_quality/independent_review/source_integrity/`

Final independent review:

`data/processed/stocks/stock_data_v3/price_quality/independent_review/final_review/`

### 13. Conclusion

The Individual Stock Price Quality Validation stage was successfully completed and independently reviewed.

All 38 final review checks passed, with zero failures. The identified data-quality exceptions were documented rather than concealed through automatic filtering or deletion.

The original historical source files remained unchanged, and all 5,445 symbols remained represented in the original universe.

**The stage is officially approved as APPROVED_WITH_DOCUMENTED_EXCEPTIONS and is ready for downstream research preparation.**
