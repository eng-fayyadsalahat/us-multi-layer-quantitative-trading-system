# US Multi-Layer Quantitative Trading System

### An End-to-End Machine Learning and Quantitative Trading Research Project

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![Status](https://img.shields.io/badge/Status-In%20Progress-orange.svg)]()
[![Market](https://img.shields.io/badge/Market-US%20Equities-green.svg)]()
[![Focus](https://img.shields.io/badge/Focus-Quantitative%20Trading-purple.svg)]()

---

## 1. Project Overview

The **US Multi-Layer Quantitative Trading System** is an end-to-end quantitative research project focused on developing, evaluating, and comparing systematic trading strategies in the US equity market.

The project combines machine learning, statistical analysis, market regime identification, sector rotation, and statistical arbitrage to investigate how different sources of market information can improve trading decisions.

Rather than relying on a single trading signal, the system explores multiple layers of market analysis and evaluates their individual and combined contributions to portfolio performance and risk management.

The ultimate goal is to build a reproducible research pipeline that transforms raw financial and economic data into actionable trading signals and evaluates them through realistic historical simulations.

## 2. Research Objective

The central research question is:

**Can combining sector rotation and market timing with pairs trading improve risk-adjusted performance compared with an independent pairs trading strategy?**

To investigate this question, the project develops and compares three strategy configurations:

### Strategy 1 — Sector Rotation & Market Timing

Identifies relatively attractive market sectors and uses market conditions to determine when exposure should be increased, reduced, or avoided.

Key components include:

- Sector and industry performance analysis.
- Relative strength and momentum indicators.
- Market trend identification.
- Market regime classification.
- Dynamic allocation based on market conditions.

### Strategy 2 — Pairs Trading & Statistical Arbitrage

Identifies potentially related stocks and investigates temporary deviations in their price relationships.

Key components include:

- Candidate stock-pair selection.
- Correlation and statistical relationship analysis.
- Cointegration testing.
- Spread construction and normalization.
- Entry and exit signal generation.
- Mean-reversion strategy evaluation.

### Strategy 3 — Sector-Aware Pairs Trading

Combines the previous approaches by incorporating sector information and market conditions into pairs selection and trading decisions.

The objective is to investigate whether market context can improve pair selection, reduce unfavorable trading conditions, and enhance overall risk-adjusted returns.

## 3. Data Sources

The project uses multiple financial and economic data sources to build a unified analytical dataset.

| Source | Data | Purpose |
|---|---|---|
| Yahoo Finance | Historical stock prices, volume, ETFs, and market indices | Primary market data |
| FRED | Macroeconomic indicators and financial conditions | Economic analysis and market context |
| Nasdaq Trader | Nasdaq and other US-listed securities | Stock universe construction |
| SEC | Company identifiers, CIKs, company names, and exchange information | Company metadata and enrichment |
| Tiingo | Historical equity market data | Independent data validation and additional market data |
| US Treasury Fiscal Data | Treasury-related financial indicators, where applicable | Additional macro-financial context |

Sources will be integrated according to data availability, coverage, and relevance to the research objectives.

### Stock Universe Construction

The initial stock universe is constructed using:

- `nasdaqlisted.txt`
- `otherlisted.txt`
- `company_tickers_exchange.json`

The initial combined dataset contains **13,309 records**, representing **13,308 unique symbols**, before security classification and eligibility filtering.

The universe construction process preserves the original source information and distinguishes between common stocks, ETFs, ADRs, preferred securities, warrants, units, rights, and other instrument types.

Final stock eligibility will be determined using security classification, historical data availability, and liquidity requirements.

## 4. Data Engineering Pipeline

The project follows a structured data workflow:

```text
Raw Data Sources
       |
       v
Data Collection
       |
       v
Data Validation & Cleaning
       |
       v
Stock Universe Construction
       |
       v
Market & Economic Data Integration
       |
       v
Feature Engineering
       |
       v
Exploratory Data Analysis
       |
       v
Machine Learning & Statistical Analysis
       |
       v
Trading Signal Generation
       |
       v
Portfolio Construction
       |
       v
Backtesting & Risk Evaluation
       |
       v
Strategy Comparison
```

### Data Preparation

The data preparation stage includes:

- Standardizing stock symbols and company identifiers.
- Removing invalid or ineligible securities.
- Handling missing values and duplicate records.
- Aligning market and economic observations by date.
- Integrating stock-level, sector-level, and market-level information.
- Preparing a unified dataset for subsequent analysis.

### Feature Engineering

Potential feature groups include:

| Feature Group | Examples |
|---|---|
| Price Features | Returns, log returns, price changes |
| Technical Indicators | RSI, MACD, moving averages, volatility |
| Volume Features | Volume changes, relative volume |
| Sector Features | Sector returns, relative strength, momentum |
| Market Features | Index returns, market volatility, market trends |
| Economic Features | Interest rates, inflation, employment, Treasury indicators |
| Statistical Features | Correlation, cointegration, spread z-scores |
| Calendar Features | Day of week, month, trading calendar effects |

The final feature sets will be selected according to each strategy's requirements.

## 5. Machine Learning & Statistical Modeling

The modeling stage combines supervised machine learning with statistical methods.

Models and methods will be selected based on the specific prediction or classification task.

Planned approaches include:

- Decision Tree.
- Random Forest.
- Additional machine learning models where appropriate.
- Market regime classification.
- Statistical correlation analysis.
- Cointegration testing.
- Custom rule-based trading signals.

Machine learning models will be trained using chronological data splits to preserve the temporal structure of financial observations.

The project will also evaluate whether model-generated predictions provide useful information beyond traditional quantitative trading signals.

## 6. Trading Simulation & Backtesting

Each strategy will be evaluated using historical market data.

The simulation framework will consider:

- Entry and exit rules.
- Position sizing.
- Portfolio allocation.
- Transaction costs.
- Slippage assumptions.
- Short-selling constraints and borrowing costs where applicable.
- Exposure limits.
- Stop-loss and other risk management rules.

### Performance Evaluation

Strategies will be compared using financial performance and risk metrics, including:

| Metric | Purpose |
|---|---|
| Total Return | Overall portfolio performance |
| CAGR | Annualized compound growth |
| Sharpe Ratio | Risk-adjusted return |
| Sortino Ratio | Downside risk-adjusted return |
| Maximum Drawdown | Largest peak-to-trough decline |
| Win Rate | Percentage of profitable trades |
| Profit Factor | Gross profits relative to gross losses |
| Number of Trades | Trading activity |
| Portfolio Exposure | Capital allocation and market exposure |

Where appropriate, results will be compared against relevant market benchmarks.

The evaluation will prioritize realistic assumptions and robust out-of-sample performance rather than relying solely on historical profitability.

## 7. Research Methodology & Validation

Financial backtesting is particularly vulnerable to data leakage and biased assumptions.

The project will address these issues through:

- Chronological training, validation, and testing.
- Avoiding look-ahead bias.
- Considering survivorship bias in stock universe construction.
- Selecting trading pairs using information available at the time.
- Applying transaction costs and realistic execution assumptions.
- Avoiding the use of future information in feature engineering.
- Evaluating strategies across different market conditions.

Rolling or walk-forward validation will be considered where computationally and practically feasible.

## 8. Project Structure

The repository is organized to separate raw data, processed datasets, research notebooks, and reusable Python modules.

```text
US-Multi-Layer-Quantitative-Trading/
│
├── data/
│   ├── raw/
│   │   ├── stocks/
│   │   ├── market/
│   │   └── economic/
│   │
│   └── processed/
│
├── notebooks/
│   ├── 01_stock_universe/
│   ├── 02_data_collection/
│   ├── 03_data_integration/
│   ├── 04_feature_engineering/
│   ├── 05_eda/
│   ├── 06_market_analysis/
│   ├── 07_pairs_trading/
│   ├── 08_sector_rotation/
│   ├── 09_machine_learning/
│   └── 10_backtesting/
│
├── src/
│   ├── data/
│   ├── features/
│   ├── models/
│   ├── strategies/
│   ├── backtesting/
│   └── evaluation/
│
├── reports/
│
├── config/
│
├── scripts/
│
├── requirements.txt
├── run_pipeline.py
└── README.md
```

The structure may evolve as the project progresses.

## 9. Reproducibility & Automation

The project aims to provide a reproducible workflow covering data collection, preparation, modeling, and strategy evaluation.

Planned automation components include:

- Python scripts for reusable data processing tasks.
- Exporting research notebooks into executable scripts.
- A central pipeline orchestrator.
- Dependency management through `requirements.txt`.
- Scheduled execution using Cron.
- Data retrieval and update procedures.
- Optional Docker-based execution.

Raw and processed datasets will be stored outside the Git repository when appropriate due to file size and licensing considerations.

Instructions for retrieving or regenerating the required datasets will be provided as the pipeline develops.

## 10. Technologies

The project primarily uses the Python ecosystem.

| Category | Technologies |
|---|---|
| Programming | Python |
| Data Processing | Pandas, NumPy |
| Data Visualization | Matplotlib, Seaborn |
| Machine Learning | Scikit-learn |
| Financial Data | yfinance, Tiingo API |
| Statistical Analysis | Statsmodels, SciPy |
| Notebooks | Jupyter |
| Automation | Python Scripts, Cron |
| Version Control | Git, GitHub |
| Deployment | Docker (planned) |

## 11. Project Status

**Current stage: Data Collection & Stock Universe Construction**

| Component | Status |
|---|---|
| Initial stock universe collection | Completed |
| Nasdaq and Other Listed integration | Completed |
| SEC metadata integration | Completed |
| Initial data quality assessment | Completed |
| Security classification | In Progress |
| Historical market data collection | Planned |
| Economic data integration | Planned |
| Feature engineering and EDA | Planned |
| Statistical and ML modeling | Planned |
| Trading strategy implementation | Planned |
| Backtesting and risk evaluation | Planned |
| Pipeline automation | Planned |

## 12. Expected Outcomes

The project aims to deliver:

1. A structured and reusable US equity universe.
2. An integrated financial and economic dataset.
3. A collection of engineered features for quantitative analysis.
4. Multiple machine learning and statistical models.
5. Three comparable quantitative trading strategy configurations.
6. A historical backtesting framework with realistic trading assumptions.
7. A reproducible and automated end-to-end workflow.

The final analysis will focus on understanding the strengths, limitations, and risk characteristics of each strategy rather than assuming that combining more signals necessarily produces better performance.

## 13. Disclaimer

This project is developed for educational and research purposes only.

Historical backtesting results do not guarantee future performance. Financial markets involve substantial risks, and the strategies explored in this repository should not be interpreted as investment recommendations.

---

**Project Category:** Machine Learning / Quantitative Finance / Algorithmic Trading

**Market:** United States Equities

**Development:** Individual Course Project
