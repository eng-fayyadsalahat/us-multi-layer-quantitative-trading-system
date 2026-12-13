# Stage 13 — SEC Evidence Review and Strategy Eligibility

**Status:** COMPLETED & APPROVED

## Objective

Establish an operational eligibility classification for the 235-company SEC evidence candidate universe, identifying companies whose available SEC evidence does not indicate a common-share issue and setting aside companies whose eligibility cannot be resolved.

## Key Results

The original 400-company universe was narrowed to a 235-company SEC evidence candidate universe.

A total of 165 companies had no SEC event candidate evidence identified within the collected scope. These companies were excluded from the working strategy universe by the user's decision.

The final classification of the 235 candidate companies was:

| Eligibility Status | Companies |
|---|---:|
| APPROVED | 233 |
| UNRESOLVED | 2 |
| EXCLUDED | 0 |
| **Total** | **235** |

The unresolved companies were `CLS` and `STM`. Both were excluded from Sector Rotation and Pairs Trading eligibility.

## Evidence Review

- Recovered 1,327 candidate filing records across 235 companies.
- Used 53,936 historical SEC metadata records.
- Reviewed a local pilot collection of 16 SEC text documents.
- The pilot document register contained 12 APPROVED and 4 UNRESOLVED documents.
- No confirmed common-stock delisting was established among the reviewed pilot documents.

SEC filing-form presence was treated as candidate evidence, not proof of an actual common-share event.

## Final Outputs

**Classification dataset:**

`data/processed/pit_strategy_universe/final_classified_235/sec_evidence_candidate_universe_235_classified.parquet`

**Eligibility outputs:**

`data/final_datasets/strategy_eligibility/`

The output folder contains the master eligibility dataset, separate eligibility lists for both strategies, unresolved and excluded company files, and the classification audit.

## Validation

- Final classification rows: 235.
- Approved companies: 233.
- Unresolved companies: 2.
- Excluded companies within the 235-company candidate universe: 0.
- Final classification audit: PASS.
- Strategy eligibility audit: PASS.

## Scope Limitations

This stage classifies companies using the available SEC evidence within the collected scope. It does not establish historical listing eligibility, reconstruct IPO or delisting timelines, or prove that every candidate filing represents an actual listing event.

The 165 companies without candidate evidence were excluded by an operational project decision, not on the basis of a proven delisting event.

## Final Outcome

The approved working strategy universe contains **233 companies**.

- `CLS` and `STM` are set aside as UNRESOLVED.
- The 165 companies without identified candidate evidence are excluded from the working strategy universe.
- The original 400-company dataset remains separate from the derived eligibility outputs.

**Stage 13 — COMPLETED & APPROVED**
