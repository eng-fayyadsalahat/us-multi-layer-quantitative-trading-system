# Stage 13 — SEC Evidence Review and Strategy Eligibility

**Status:** COMPLETED & APPROVED  
**Project:** US Quantitative Trading Project  
**Stage:** 13  
**Scope:** SEC Evidence Review and Strategy Eligibility Classification

---

## 1. Executive Overview

Stage 13 established an operational strategy-eligibility classification for the 235-company SEC evidence candidate universe derived from the project's original 400-company universe.

The objective was to identify whether the available SEC evidence indicated a potential issue specifically affecting a company's current common shares.

The classification resulted in:

- **233 APPROVED companies**
- **2 UNRESOLVED companies**
- **0 EXCLUDED companies within the 235-company candidate universe**

The two unresolved companies, `CLS` and `STM`, were excluded from both strategy-specific datasets.

Separately, 165 companies from the original 400-company universe had no SEC event candidate evidence identified within the collected scope. In accordance with the user's decision, these companies were excluded from the working strategy universe.

Stage 13 was completed, validated, and formally approved.

## 2. Objectives

The stage had the following objectives:

1. Recover and inspect the available SEC filing metadata.
2. Identify the SEC event candidate universe.
3. Review the available SEC document evidence.
4. Distinguish common-share issues from filings concerning other security classes or unrelated historical issuers.
5. Classify companies according to the approved eligibility policy.
6. Produce separate eligibility outputs for Sector Rotation and Pairs Trading.
7. Generate and validate an audit record for the classification.

## 3. Input Data and Evidence Recovery

The stage used the existing project data and locally available SEC documents.

### 3.1 Company and SEC Metadata

The recovered metadata included:

| Dataset | Records |
|---|---:|
| SEC company metadata | 400 |
| SEC historical filing metadata | 53,936 |
| SEC filing records | 53,566 |
| Former-name records | 370 |

The historical filing metadata was used to recover candidate filing information because the expected `sec_candidate_filings.parquet` file was not available.

The recovery identified:

- 1,327 candidate filing records.
- 235 distinct company symbols.
- All recovered candidate symbols belonged to the classified 235-company universe.
- No company in the classified 235-company universe was missing candidate records.

The missing candidate parquet file was not recreated as a prerequisite for classification. The existing historical filing metadata provided the required recovery source.

### 3.2 Candidate Filing Distribution

The recovered candidate records included the following filing forms:

| SEC Form | Records |
|---|---:|
| 8-A12B | 464 |
| 25-NSE | 396 |
| S-1/A | 138 |
| S-3 | 85 |
| S-1 | 84 |
| S-3/A | 64 |
| 25 | 46 |
| 15-12B | 24 |
| 15-12G | 19 |
| 8-A12G | 7 |
| **Total** | **1,327** |

Filing-form presence was treated as candidate evidence, not as proof of an adverse common-share event.

## 4. SEC Document Review

A local pilot collection containing 16 SEC text documents was examined using focused evidence extraction.

The review register confirmed that all 16 documents in the pilot folder were represented.

### 4.1 Document-Level Results

| Classification | Documents |
|---|---:|
| APPROVED | 12 |
| UNRESOLVED | 4 |
| **Total** | **16** |

At the company level, the pilot review produced:

| Classification | Companies |
|---|---:|
| APPROVED | 8 |
| UNRESOLVED | 2 |

The unresolved pilot companies were `CLS` and `STM`.

### 4.2 Important Evidence Interpretations

The review identified several cases where filing titles or form types could not be interpreted as evidence of a current common-share problem.

Examples included:

- **AEM:** The reviewed Form 25-NSE concerned warrants, not common shares.
- **APLD:** Certain candidate documents referred to historical issuers or ticker reuse rather than the current Applied Digital company.
- **AXTI:** The reviewed 8-A12G concerned Preferred Stock Purchase Rights, not common shares.
- **B:** The reviewed Form 15-12G records concerned a savings plan / 401(k) plan rather than the current company's common shares.
- **CLS:** The reviewed deregistration-related documents did not establish the relevant security class or event sufficiently to resolve eligibility.
- **STM:** The reviewed Form 15-12B did not identify the title of class, and the available Form 25 document did not provide sufficient event details.

The reviewed documents did not establish a confirmed common-stock delisting among the pilot cases.

The review also identified the risk of assigning historical issuer documents to a current company solely because a ticker symbol was reused.

## 5. Eligibility Classification Policy

The classification followed the user's approved decision rules.

### 5.1 APPROVED

A company was classified as `APPROVED` when the available evidence did not identify a common-share problem affecting the current company.

Evidence concerning only the following was not treated as an adverse common-share issue by itself:

- Warrants.
- Preferred stock or preferred rights.
- Debt securities.
- Units.
- Employee savings plans or retirement plans.
- Other non-common security classes.
- Historical issuers unrelated to the current company.

### 5.2 UNRESOLVED

A company was classified as `UNRESOLVED` when the available evidence could indicate a common-share issue, but the available information was insufficient to resolve the matter.

Unresolved companies were set aside and excluded from both strategies.

### 5.3 EXCLUDED

A company would be classified as `EXCLUDED` if the available evidence clearly established an adverse issue affecting the current company's common shares.

No company in the final 235-company classification was assigned this status.

### 5.4 Important Interpretation Rules

The following distinctions were preserved:

- A Form 25 or Form 15 filing alone does not prove a common-share delisting or problem.
- Candidate evidence does not prove that a listing or delisting event actually occurred.
- Current ticker and CIK associations do not automatically establish historical issuer identity.
- Former-name records are not equivalent to historical ticker mappings.
- Evidence concerning a different historical issuer must not automatically be attributed to the current company.

## 6. Final 235-Company Classification

The final classification output contained 235 companies.

| Eligibility Status | Companies |
|---|---:|
| APPROVED | 233 |
| UNRESOLVED | 2 |
| EXCLUDED | 0 |
| **Total** | **235** |

The unresolved companies were:

- `CLS`
- `STM`

The 233 approved companies were eligible for inclusion in both strategy-specific working universes.

## 7. Treatment of the 165 Companies Without Candidate Evidence

The original universe contained 400 companies.

A total of 165 companies had no SEC event candidate evidence identified within the collected scope.

The user decided that these 165 companies would be excluded from the working strategy universe, while the 235 companies with candidate evidence would be retained for the eligibility classification process.

This decision is an operational universe-scope decision. It does not establish that the 165 companies were delisted or that they had a confirmed adverse event.

The distinction between the two groups was preserved throughout the stage:

- 165 companies: no candidate evidence identified within the collected scope; excluded from the working strategy universe by decision.
- 235 companies: candidate evidence identified; subjected to the strategy-eligibility classification.
- 233 companies: APPROVED.
- 2 companies: UNRESOLVED and set aside.

## 8. Final Classification Output

The final classified universe was saved as:

`data/processed/pit_strategy_universe/final_classified_235/sec_evidence_candidate_universe_235_classified.parquet`

Audit file:

`data/processed/pit_strategy_universe/audit/stage_13_44_final_235_classification.json`

### 8.1 Classification Dataset

- Rows: 235
- Columns: 13
- SHA256:

`0bcb1651090202cea829f985baa9f877d2f196c1750ffe60ec9717c75beaec60`

The output included company identifiers, SEC candidate evidence information, classification fields, and universe-decision fields.

The final classification audit reported PASS, with all checks passed.

## 9. Strategy Eligibility Outputs

The final eligibility outputs were saved under:

`data/final_datasets/strategy_eligibility/`

| Output | Purpose |
|---|---|
| `company_eligibility_master.parquet` | Master eligibility classification for all 235 companies |
| `sector_rotation_eligibility.parquet` | Eligible company list for Sector Rotation |
| `pairs_trading_eligibility.parquet` | Eligible company list for Pairs Trading |
| `unresolved_companies.parquet` | Companies set aside due to unresolved evidence |
| `excluded_companies.parquet` | Companies classified as EXCLUDED within the 235-company candidate universe |
| `audit/strategy_eligibility_audit.json` | Classification audit |

Final eligibility results:

- Master companies: 235
- Sector Rotation eligible companies: 233
- Pairs Trading eligible companies: 233
- Unresolved companies: 2
- Excluded companies within the 235-company candidate universe: 0

Both strategies received the same approved company list at this stage.

## 10. Scope Limitations

The following limitations are important when interpreting the results:

1. The classification reflects the SEC evidence available within the collected project scope.
2. The 16-document pilot review does not mean that every SEC document associated with all 235 companies was individually reviewed.
3. Candidate filing metadata is not equivalent to confirmation of an actual listing or delisting event.
4. The classification does not reconstruct historical point-in-time strategy eligibility.
5. IPO dates, first-trade dates, historical listing membership, and delisting dates were not used to determine historical eligibility.
6. Current company, ticker, and CIK associations must not be assumed to establish the identity of every historical issuer.
7. The 165 companies without candidate evidence were excluded by the user's operational decision, not because a delisting event was proven.
8. Current sector and industry classifications are not historical point-in-time classifications.

These limitations do not invalidate the approved operational classification. They define what the classification does and does not establish.

## 11. Final Stage Outcome

Stage 13 successfully established the approved operational eligibility classification for the working strategy universe.

The resulting strategy-eligible universe contains 233 companies.

`CLS` and `STM` were set aside because their available evidence remained unresolved.

The 165 companies without identified candidate evidence were excluded from the working strategy universe in accordance with the user's decision.

The classification outputs and audit were generated and validated successfully.

### Final Status

**Stage 13 — SEC Evidence Review and Strategy Eligibility**

**COMPLETED & APPROVED**

The stage is formally approved by the user.
