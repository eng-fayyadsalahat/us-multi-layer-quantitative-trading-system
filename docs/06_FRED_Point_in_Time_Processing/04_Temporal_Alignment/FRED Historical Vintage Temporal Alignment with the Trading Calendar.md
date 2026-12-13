## FRED Historical Vintage Temporal Alignment with the Trading Calendar

### 1. Objective

The objective of this stage was to align historical FRED vintage information with the US equity market trading calendar.

Historical economic observations cannot safely be used in a trading simulation merely because their observation dates fall before a trading session.

The information must first have become available to market participants.

This stage therefore established a conservative point-in-time availability framework to reduce look-ahead bias in the quantitative trading research.

### 2. Data Sources

The stage used two principal inputs.

**FRED Historical Vintage Data**

- Official source: https://fred.stlouisfed.org/
- API documentation: https://fred.stlouisfed.org/docs/api/fred/series_observations.html
- Input directory: `data/processed/economic/fred_vintage/individual/`

**US Equity Trading Calendar**

- Reference instrument: SPY
- Calendar file: `data/processed/market/trading_calendar.csv`
- Sessions: 1,254
- First Session: 2021-12-01
- Last Session: 2026-11-30

The SPY trading calendar was used as the reference calendar for the project's US equity market sessions.

### 3. Temporal Data Definitions

Three dates must be distinguished.

| Date | Meaning |
|---|---|
| `observation_date` | The economic period represented by the observation |
| `vintage_date` | The FRED real-time date associated with a particular historical version |
| `Available_From_Date` | The first eligible SPY trading session after the vintage date |

The observation date was never used to infer information availability.

FRED real-time vintage dates provide date-level information, not exact intraday publication timestamps.

Consequently, a conservative next-session rule was adopted.

### 4. Availability Mapping Methodology

The mapping process followed a strict temporal rule:

**Available_From_Date = First SPY Trading Session Strictly After vintage_date**

The implementation used NumPy's `searchsorted` with:

`side="right"`

This ensures that when a vintage date falls on an existing trading session, the same session is excluded.

The next available SPY trading session is selected instead.

The procedure was applied to every unique `(series_id, vintage_date)` combination.

This approach avoids assuming that a vintage was available before or during the trading session on its recorded date.

### 5. Missing Values and Unmapped Records

All original vintage records and their missing values were preserved.

Records that could not be mapped because the calendar did not contain a future trading session were assigned:

`PENDING_CALENDAR_BOUNDARY`

They were not deleted, assigned an artificial date, or treated as successful alignments.

This distinction preserves data integrity while making calendar limitations explicit.

### 6. Pipeline Outputs

The alignment pipeline generated four primary deliverables.

| File | Description |
|---|---|
| `fred_historical_vintage_aligned.csv` | Full historical vintage dataset with trading availability fields |
| `fred_vintage_calendar_mapping.csv` | Unique vintage-date to trading-session mapping |
| `summaries/fred_alignment_summary.csv` | Per-series alignment statistics |
| `audits/fred_alignment_audit.json` | Pipeline and validation audit |

The aligned dataset preserves the original vintage fields and adds temporal mapping information.

### 7. Processing Results

All 15 series were processed successfully.

| Metric | Result |
|---|---:|
| Total Series | 15 |
| Successful Series | 15 |
| Failed Series | 0 |
| Total Input Rows | 9,447,116 |
| Total Output Rows | 9,447,116 |
| Aligned Rows | 9,438,556 |
| Pending Rows | 8,560 |
| Missing Values Preserved | 4,840,573 |
| Global Alignment Rate | 99.9094% |

No input records were lost during temporal alignment.

### 8. Independent Validation

A dedicated Jupyter Notebook was developed to independently review the alignment pipeline.

The review consisted of ten validation cells covering the following areas:

1. Required files and directory structure.
2. Pipeline audit consistency.
3. Per-series summary reconciliation.
4. Dataset and mapping structure.
5. Independent calendar mapping reconstruction.
6. Full aligned dataset verification.
7. Original source structure inspection.
8. Original-versus-aligned data integrity.
9. Independent vintage-level aggregation validation.
10. Summary-versus-audit reconciliation.

All ten validation cells passed.

### 9. Independent Mapping Validation

The notebook independently recalculated the expected trading session using the SPY calendar and the strict-after-vintage rule.

The mapping contained:

| Metric | Result |
|---|---:|
| Unique Vintage Mapping Records | 7,733 |
| Duplicate Mapping Keys | 0 |
| Aligned Mapping Records | 7,718 |
| Pending Mapping Records | 15 |
| Unexpected Mapping Records | 0 |

All 15 pending mapping keys corresponded to the final vintage date:

`2026-11-30`

The pending mapping keys represent 8,560 rows in the full aligned dataset because each vintage date can correspond to multiple economic observation records.

### 10. Source Data Integrity

The original individual vintage files were independently compared against the corresponding fields in the aligned dataset.

A chunk-based SHA256 row-hash comparison was performed for each series.

Results:

- All 15 individual series matched.
- Original and aligned row counts were identical.
- Missing-value counts were preserved.
- No records were lost.
- No records were added.
- No source records were reordered or modified.

The full dataset comparison found zero unmatched mapping keys and zero temporal alignment mismatches.

### 11. Vintage-Level Aggregation Validation

An independent aggregation was reconstructed directly from the original individual vintage files.

The results were compared against the mapping dataset's:

- `Record_Count`
- `Missing_Value_Count`

All 7,733 vintage mapping keys matched the independently calculated source aggregates.

There were zero record-count mismatches and zero missing-value-count mismatches.

### 12. Summary and Audit Reconciliation

The final review compared the per-series summary CSV against the JSON audit.

All 15 series passed all nine checks.

The global totals also matched:

| Metric | Actual | Validation |
|---|---:|---|
| Total Rows | 9,447,116 | PASS |
| Aligned Rows | 9,438,556 | PASS |
| Pending Rows | 8,560 | PASS |
| Missing Values | 4,840,573 | PASS |
| Alignment Percentage | 99.9094% | PASS |

No metric mismatches or duplicate series were identified.

### 13. Calendar Boundary Limitation

The current trading calendar ends on November 30, 2026.

Therefore, vintage records dated November 30, 2026 cannot be mapped to a strictly later SPY session within the available calendar.

The 8,560 pending records are a documented calendar-boundary limitation, not an alignment failure.

Once the trading calendar is extended to include the December 1, 2026 session, the alignment pipeline should be rerun.

The final vintage date can then be mapped to the first available SPY session strictly after November 30, 2026.

### 14. Methodological Significance

This stage establishes a conservative historical information-availability framework.

It prevents the project from treating an economic observation as available merely because its reference period has already occurred.

By using vintage dates and a strict next-trading-session mapping rule, the resulting dataset is better suited for point-in-time economic feature construction and historical trading simulations.

However, date-level vintage metadata does not establish exact intraday publication times. The adopted rule is a conservative approximation rather than proof of the precise moment information entered the market.

### 15. Final Assessment

**Status: APPROVED — INDEPENDENTLY VALIDATED, WITH DOCUMENTED CALENDAR-BOUNDARY PENDING RECORDS**

All 15 economic series were processed successfully.

The full dataset retained all 9,447,116 original records, and independent validation confirmed the integrity of the source data, mapping results, vintage-level aggregates, and summary statistics.

The remaining 8,560 pending records are attributable exclusively to the current trading calendar boundary.

The resulting dataset provides a validated foundation for subsequent economic feature integration and point-in-time quantitative research.
