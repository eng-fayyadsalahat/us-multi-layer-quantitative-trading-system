# Stage 05 — Cross-Asset Exploratory Data Analysis
**Status: APPROVED — COMPLETE**

## Objective

Explore historical relationships between individual US stocks, market and sector ETFs, and economic indicators using daily returns and temporally aligned economic features.

## Dataset

- Integrated dataset: 5,798,033 rows × 315 columns.
- Trading sessions: 1,254.
- Stocks with observations: 5,437.
- Market and sector ETFs: 15.
- Economic features: 171.

## Main Analysis

1. Constructed individual stock daily simple and log returns.
2. Constructed daily returns for all 15 ETFs.
3. Built a daily economic-feature table preserving point-in-time availability.
4. Calculated 81,555 stock-ETF correlation pairs, of which 81,165 were valid.
5. Identified 24,059 daily economic-feature change events, with 24,038 eligible for subsequent analysis.
6. Evaluated associations between economic-feature changes and next-session ETF returns.
7. Compared positive versus negative economic-feature changes.
8. Evaluated directional robustness using mean, median, and trimmed mean differences.

## Key Findings

- IWM had the highest average stock-ETF Pearson correlation (0.3174) and Spearman correlation (0.3542).
- XLE had the lowest average Pearson (0.1261) and Spearman (0.1189) correlations.
- Directional comparisons produced 900 feature-ETF-direction records.
- Under the minimum-20-events-per-direction condition, 375 comparisons remained.
- All three directional measures agreed on sign in 280 of those comparisons (74.67%).

These findings are descriptive and do not establish causality, statistical significance, or reliable future predictive performance.

## Visualization

Seven visualizations were generated and validated:

- Stock-ETF Pearson and Spearman distributions.
- Economic-event Pearson and Spearman heatmaps.
- Positive-versus-negative return difference heatmap.
- Directional robustness heatmaps.
- Directional sign-consistency heatmap.

## Validation

| Review | Result |
|---|---:|
| Analytical final review | 61/61 PASS |
| Visualization inventory | 6/6 PASS |
| Expected visualizations | 7/7 |
| Source modifications | None |

## Limitations

- No causal inference or statistical significance testing.
- No multiple-comparison correction.
- Some directional groups have limited sample sizes.
- Date-level availability does not provide intraday release timestamps.
- Treasury rolling features may change daily without independent publications.
- No predictive model, backtest, or trading strategy was developed in this stage.

## Final Decision

**APPROVED — COMPLETE**

Stage 05 — Cross-Asset Exploratory Data Analysis has passed its analytical and visualization validation requirements. Its notebooks, scripts, outputs, and audit records are retained for future reproducibility.
