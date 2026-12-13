# US Multi-Layer Quantitative Trading System

## 1. Project Overview

The **US Multi-Layer Quantitative Trading System** is a Python-based quantitative research and trading framework designed for the US stock market.

The project combines financial data collection, point-in-time data processing, feature engineering, machine learning, quantitative strategy development, portfolio construction, and trading simulation.

The system is organized around multiple complementary trading strategies, each addressing a different aspect of the market.

Its architecture is designed to support a reproducible research workflow, modular strategy development, and centralized execution.

## 2. Project Objectives

The main objectives are to:

- Collect financial and economic data from their original sources.
- Build reliable historical datasets with temporal consistency.
- Apply point-in-time principles to reduce look-ahead bias.
- Engineer market, sector, stock, and economic features.
- Develop machine learning models for quantitative prediction.
- Implement complementary trading strategies.
- Generate trading signals and construct portfolios.
- Evaluate strategy behavior through quantitative metrics and simulation.
- Provide a centralized pipeline for strategy execution.
- Present generated outputs through a lightweight web dashboard.

## 3. Market Scope

The system focuses on the **US equity market**.

Its stock universe is constructed using company classification and supporting financial information. The project also incorporates market benchmarks, sector ETFs, and macroeconomic indicators where appropriate.

The approved stock universe for the current strategy development workflow contains 233 stocks across 11 sectors.

## 4. Trading Strategies

### Strategy 1 — Sector Rotation

Sector Rotation is designed to identify attractive stocks by incorporating sector-level momentum and relative strength information.

The strategy combines stock-level features with sector context to estimate future stock attractiveness.

Its workflow includes:

- Stock and sector feature processing.
- Sector momentum and relative ranking.
- Machine learning predictions.
- Stock selection and ranking.
- Portfolio construction.
- Benchmark comparison and performance evaluation.

The primary prediction horizon is 21 trading days, with a 63-day horizon as a secondary signal.

### Strategy 2 — Sector-Aware Pairs Trading

Pairs Trading identifies and evaluates relationships between stocks, incorporating sector information into pair-level analysis.

The strategy uses two modeling components:

- **Stock-Level Model:** Estimates future stock price attractiveness using historical stock features.
- **Pair-Level Model:** Evaluates pair-level characteristics and estimates future pair returns.

The workflow includes:

- Pair-level data preparation.
- Stock and pair predictions.
- Pair ranking.
- Trading signal generation.
- Portfolio construction and position sizing.
- Risk management.
- Trading simulation and performance evaluation.

### Strategy 3 — Planned Extension

The project research includes a further sector-aware pairs trading development direction. Its integration into the production execution pipeline is not considered complete unless explicitly implemented and validated.

## 5. Data Architecture

The system uses multiple categories of financial and economic data.

### Data Sources

The data collection workflow uses original data providers and sources, including:

- US stock market data.
- Sector and market ETF data.
- Federal Reserve Economic Data (FRED).
- US Treasury Fiscal Data.
- SEC company information and classification data.

Data collection scripts are maintained separately from strategy execution modules.

### Data Processing

Collected data passes through several processing stages:

1. Data collection.
2. Data validation and quality checks.
3. Historical data processing.
4. Point-in-time processing.
5. Temporal alignment.
6. Economic and market data integration.
7. Feature engineering.
8. Strategy-specific dataset preparation.

### Point-in-Time Principles

The project applies point-in-time constraints to ensure that historical decisions use information available at the relevant decision date.

Economic and other time-dependent information must respect its actual availability date rather than simply its observation date.

The trading convention is based on information available at the session close, with execution modeled for the following trading session where applicable.

### Data Storage

Large datasets and generated artifacts are stored separately from the source code.

They are not expected to be included in the Git repository.

The project contains scripts for collecting data from original sources. Additional prepared strategy-runtime files may be obtained separately when required.

The Google Drive downloader is optional and is not a mandatory project setup step.

## 6. Project Structure

The main project directories are organized as follows:

```text
US Multi-Layer Quantitative Trading System/
│
├── src/
│   ├── utils/
│   │   └── download_google_drive_data.py
│   │
│   └── strategies/
│       ├── strategy_1_sector_rotation/
│       ├── strategy_2_pairs_trading/
│       ├── run_pipeline.py
│       ├── result_persistence.py
│       └── data/
│
├── scripts/
│   ├── stock_scripts/
│   ├── integration/
│   ├── fred_vintage/
│   ├── fred_temporal_alignment/
│   ├── economic_integration/
│   └── ...
│
├── notebooks/
│   ├── models/
│   ├── model_development/
│   ├── Strategies/
│   └── ...
│
├── docs/
│   ├── data_collection/
│   ├── data_processing/
│   ├── feature_engineering/
│   ├── strategy_development/
│   └── ...
│
├── dashboard/
│   ├── app.py
│   ├── templates/
│   └── static/
│
├── Dockerfile
├── docker_entrypoint.sh
├── docker_commands
├── requirements.txt
├── .gitignore
├── .dockerignore
└── .env
```

The directory names above describe the main components; the actual project contains additional scripts, notebooks, and documentation files.

## 7. Installation

### Requirements

- Python 3.13
- pip
- Git
- Docker (optional)

### Clone the Repository

```bash
git clone <repository-url>
cd "US Multi-Layer Quantitative Trading System"
```

### Create a Virtual Environment

```bash
python3.13 -m venv .venv
```

Activate it:

**Linux / macOS**

```bash
source .venv/bin/activate
```

**Windows**

```bash
.venv\Scripts\activate
```

### Install Dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## 8. Environment Configuration

The project uses environment variables for external service configuration.

Create or update the `.env` file in the project root:

```env
FRED_API_KEY=""
```

Provide a valid API key when accessing FRED endpoints that require authentication.

Never commit private API keys or credentials to a public repository.

## 9. Data Collection

Data collection is performed through the scripts maintained in the `scripts/` directory.

These scripts are responsible for retrieving data from the relevant original providers and preparing it for subsequent processing.

The general workflow is:

```text
Original Data Sources
        |
        v
Data Collection
        |
        v
Data Validation
        |
        v
Point-in-Time Processing
        |
        v
Temporal Alignment
        |
        v
Feature Engineering
        |
        v
Strategy Datasets
```

The exact collection and processing steps depend on the data source and the corresponding pipeline.

Prepared strategy-runtime data may be stored separately from the original historical datasets.

## 10. Running the Strategies

The centralized execution script is:

```text
src/strategies/run_pipeline.py
```

Run an individual strategy:

**Strategy 1 — Sector Rotation**

```bash
python src/strategies/run_pipeline.py --strategy 1
```

**Strategy 2 — Sector-Aware Pairs Trading**

```bash
python src/strategies/run_pipeline.py --strategy 2
```

**Run All Strategies**

```bash
python src/strategies/run_pipeline.py --strategy all
```

The pipeline orchestrates the selected strategy entry points. Strategy-specific processing and execution logic remain inside their respective strategy modules.

Required datasets and model artifacts must be available in their expected locations before execution.

## 11. Dashboard

The project includes a Flask-based dashboard for browsing and viewing available project outputs.

Start the dashboard:

```bash
python dashboard/app.py
```

Open the following address in a browser:

```text
http://localhost:5000
```

The dashboard provides a viewing interface for available files and results. It is separate from the strategy execution pipeline and does not perform model training or strategy execution.

## 12. Docker

Docker provides an alternative environment for running the project.

### Build the Image

```bash
docker build -t quant-trading-system .
```

### Run Strategy 1

```bash
docker run --rm quant-trading-system \
    python /app/src/strategies/run_pipeline.py --strategy 1
```

### Run Strategy 2

```bash
docker run --rm quant-trading-system \
    python /app/src/strategies/run_pipeline.py --strategy 2
```

### Run All Strategies

```bash
docker run --rm quant-trading-system \
    python /app/src/strategies/run_pipeline.py --strategy all
```

### Run the Dashboard

```bash
docker run -d \
    --name quant-dashboard \
    -p 5000:5000 \
    quant-trading-system
```

**Important:** The strategy commands use disposable containers through `--rm`. Files generated inside those containers are not automatically retained after the containers are removed. Persistent outputs require an appropriate external storage or volume configuration.

## 13. Documentation and Research

The project maintains detailed technical documentation under `docs/`.

The `notebooks/` directory contains research, exploratory analysis, feature engineering, model development, and strategy development notebooks.

The source code under `src/` contains reusable modules and the main strategy execution components.

## 14. Reproducibility

The project aims to support reproducible quantitative research through:

- Structured data processing stages.
- Point-in-time data handling.
- Explicit feature and target definitions.
- Separate training and validation workflows.
- Model persistence.
- Centralized strategy execution.
- Organized output storage.

Actual reproducibility also depends on the availability and version of the underlying datasets, dependencies, configuration, and saved model artifacts.

## 15. Disclaimer

This project is developed for quantitative research, software engineering, and educational purposes.

Backtested or simulated results do not guarantee future performance. Financial markets involve risk, and the system should not be considered a guarantee of investment returns.
