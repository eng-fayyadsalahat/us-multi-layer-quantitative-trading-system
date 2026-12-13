# Stage 12.6 — Cross-Sectional Features
## Executive Summary

**Status:** APPROVED  
**Stage:** 12.6 — Feature Engineering

### Objective

Generate cross-sectional percentile ranks and z-scores to measure each stock's relative position within the market on each trading date.

### Input Features

Fourteen input features were selected from three existing feature groups:

- Stock Returns & Momentum: 6 features.
- Volatility & Risk: 2 features.
- Liquidity & Trading Activity: 6 features.

### Generated Features

Each input feature generated:

- One cross-sectional percentile rank.
- One cross-sectional z-score.

**Total generated features: 28.**

Missing values were preserved. The `1e-12` sentinel in the six return and momentum inputs was treated as missing during the calculations.

### Validation Results

| Validation | Result |
|---|---:|
| Independent mathematical comparisons | 393,036 |
| Maximum percentile-rank difference | 0.0 |
| Maximum z-score difference | 1.4210854715202004e-13 |
| Integration partitions | 16/16 PASS |
| Unmatched integration keys | 0 |
| Duplicate Date–Symbol pairs | 0 |
| Final schema validation | PASS |
| Final structural validation | PASS |

### Final Production Dataset

**Output:**

`data/processed/feature_engineering/cross_sectional_features/cross_sectional_features_integrated.parquet`

| Metric | Result |
|---|---:|
| Rows | 5,798,033 |
| Columns | 483 |
| Unique dates | 1,254 |
| Unique symbols | 5,437 |
| File size | 4.841 GB |

### Final Feature Composition

| Feature Group | Columns |
|---|---:|
| Original source columns | 315 |
| Market features | 8 |
| Sector features | 132 |
| Cross-sectional features | 28 |
| **Total** | **483** |

### Conclusion

Stage 12.6 successfully generated and integrated 28 cross-sectional features.

Independent mathematical reconciliation, partition-level integration checks, and final output integrity validation all passed.

**Final Status: APPROVED**

**Next Stage:** Stage 12.7 — Economic Features.
