# Treasury DTS Feature Engineering – Executive Summary

Treasury Daily Treasury Statement (DTS) data were processed to extract government cash balance, deposits, and withdrawals and transform them into economic indicators for the US Multi-Layer Quantitative Trading project.

The process generated **16 features across 1,156 daily observations**, covering April 18, 2022, to November 27, 2026.

The features capture:
- Treasury General Account (TGA) balance changes.
- Daily government deposits and withdrawals.
- Net Treasury cash flows.
- Rolling 5-observation and 20-observation liquidity metrics.

Validation completed successfully. Initial missing values in change and rolling features were expected, and no infinite values were detected.

The resulting dataset is ready for the next processing stage, subject to temporal availability alignment to prevent look-ahead bias when integrating Treasury information with market data.

**Status: Completed.**
