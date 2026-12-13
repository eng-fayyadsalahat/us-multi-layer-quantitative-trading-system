# US Multi-Layer Quantitative Trading System
# Technical Documentation

## 1. Introduction

### 1.1 System Overview

The US Multi-Layer Quantitative Trading System is a modular quantitative research and trading framework designed for the US equity market.

The system integrates financial data engineering, point-in-time processing, feature engineering, machine learning, quantitative strategy development, portfolio construction, risk management, and trading simulation.

Its architecture separates data infrastructure from strategy-specific logic, allowing individual components to be developed, evaluated, and maintained independently.

The system currently contains two principal strategy implementations:

1. **Strategy 1 — Sector Rotation**
2. **Strategy 2 — Sector-Aware Pairs Trading**

The architecture also supports future extensions through reusable data-processing, modeling, and execution components.

### 1.2 Architectural Principles

The system follows several core engineering principles:

- **Modularity:** Each major component has a defined responsibility.
- **Separation of Concerns:** Data collection, feature engineering, modeling, strategy logic, and presentation are maintained separately.
- **Point-in-Time Integrity:** Historical decisions must use information available at the relevant decision date.
- **Reusability:** Common functionality is implemented in reusable modules.
- **Reproducibility:** Data, model artifacts, configurations, and outputs are organized to support repeatable workflows.
- **Scalability:** Large datasets and computationally intensive processing tasks are handled through dedicated data-processing stages.
- **Strategy Independence:** Each strategy maintains its own execution logic while sharing the project's infrastructure where appropriate.

## 2. System Architecture

### 2.1 High-Level Architecture

The system can be divided into the following layers:

```text
+------------------------------------------------------+
|                  Original Data Sources               |
|                                                      |
|  Stock Market | FRED | Treasury | SEC | Sector ETFs |
+-----------------------------+------------------------+
                              |
                              v
+------------------------------------------------------+
|                  Data Collection                     |
|                                                      |
|  Source-Specific Scripts and Data Retrieval          |
+-----------------------------+------------------------+
                              |
                              v
+------------------------------------------------------+
|             Data Validation and Processing           |
|                                                      |
|  Cleaning | Quality Checks | Historical Processing  |
+-----------------------------+------------------------+
                              |
                              v
+------------------------------------------------------+
|             Point-in-Time and Alignment              |
|                                                      |
|  Availability Dates | Vintage Data | Trading Calendar|
+-----------------------------+------------------------+
                              |
                              v
+------------------------------------------------------+
|                 Feature Engineering                  |
|                                                      |
| Stock Features | Sector Features | Pair Features     |
| Economic Features                                     |
+-----------------------------+------------------------+
                              |
                              v
+------------------------------------------------------+
|               Strategy-Specific Datasets             |
+-----------------------------+------------------------+
                              |
                              v
+------------------------------------------------------+
|                 Machine Learning                     |
|                                                      |
| Stock Models | Pair Models | Predictions             |
+-----------------------------+------------------------+
                              |
                              v
+------------------------------------------------------+
|                Strategy Execution                    |
|                                                      |
| Selection | Ranking | Signals | Portfolio            |
+-----------------------------+------------------------+
                              |
                              v
+------------------------------------------------------+
|              Risk and Performance Evaluation         |
|                                                      |
| Simulation | Position Valuation | Metrics             |
+-----------------------------+------------------------+
                              |
                              v
+------------------------------------------------------+
|                 Result Persistence                   |
|                                                      |
| Predictions | Signals | Portfolio | Results          |
+-----------------------------+------------------------+
                              |
                              v
+------------------------------------------------------+
|                    Presentation                      |
|                                                      |
|                  Flask Dashboard                     |
+------------------------------------------------------+
```

### 2.2 Main System Components

| Component | Responsibility |
|---|---|
| `scripts/` | Data collection, validation, integration, and processing workflows. |
| `notebooks/` | Exploratory analysis, feature engineering, model development, and research. |
| `src/utils/` | Shared utility scripts. |
| `src/strategies/` | Strategy implementations and execution orchestration. |
| `docs/` | Detailed stage-level project documentation. |
| `dashboard/` | Web-based interface for browsing project outputs. |
| `requirements.txt` | Python dependency definitions. |
| `Dockerfile` | Container image configuration. |

## 3. Data Infrastructure

### 3.1 Data Sources

The project integrates several categories of financial information.

#### Stock Market Data

Historical US equity market data is used for stock-level analysis, technical indicators, return calculations, and predictive modeling.

Relevant market fields include:

- Open
- High
- Low
- Close
- Adjusted Close
- Volume

#### Sector and Market ETF Data

Sector ETFs provide information about sector-level market behavior.

Market benchmark data is maintained for comparative evaluation where appropriate.

Benchmark information is kept separate from Strategy 1 predictive feature construction and target generation.

#### Federal Reserve Economic Data

FRED provides macroeconomic and financial time series used in economic analysis and feature engineering.

The project incorporates point-in-time considerations when processing revised economic observations.

#### US Treasury Fiscal Data

Treasury data is used to construct fiscal and liquidity-related indicators.

The processing workflow includes historical collection, validation, feature engineering, and temporal alignment.

#### SEC Company Information

SEC-related information supports company identification, classification, and stock-universe construction.

### 3.2 Data Collection Architecture

Data collection scripts are organized under `scripts/`.

Different data providers and processing stages have dedicated scripts rather than being combined into a single large collection module.

This organization supports:

- Independent data retrieval.
- Source-specific validation.
- Re-running individual collection stages.
- Easier debugging.
- Separation between collection and strategy execution.

The utility script under `src/utils/` provides an optional Google Drive folder downloader for prepared files. It is not a mandatory part of the original-source data collection workflow.

### 3.3 Data Validation

Collected data must be checked before being used in downstream processing.

Relevant validation concerns include:

- Missing observations.
- Duplicate records.
- Invalid dates.
- Incorrect data types.
- Unexpected symbol coverage.
- Historical continuity.
- Data integrity.
- Temporal consistency.

Validation procedures are maintained through the corresponding scripts and project processing stages.

### 3.4 Data Storage

The project separates source code from large datasets and generated artifacts.

Data storage is organized by processing stage and purpose, including:

- Raw and collected data.
- Validated datasets.
- Integrated datasets.
- Engineered feature datasets.
- Strategy-specific training inputs.
- Model artifacts.
- Strategy execution outputs.

Large data files are not intended to be committed to the source-code repository.

## 4. Point-in-Time Data Processing

### 4.1 Purpose

Point-in-time processing ensures that historical model inputs and trading decisions do not use information that was unavailable at the time.

This is particularly important for macroeconomic data because published observations may later be revised.

Using the latest revised historical value in a historical decision can introduce look-ahead bias.

### 4.2 Availability Dates

The system distinguishes between:

- **Observation Date:** The period or date represented by the data.
- **Availability Date:** The date on which the information became available to market participants.
- **Decision Date:** The date on which the strategy evaluates available information.

The availability date is essential when reconstructing historical information sets.

### 4.3 Historical Information Constraints

The project's point-in-time convention masks information when:

```python
Available_From_Date >= Decision_Date
```

This ensures that information unavailable before the decision date is excluded.

The exact handling of publication dates, revised observations, and vintage information depends on the relevant source-processing workflow.

### 4.4 Trading-Time Convention

The system follows a close-based decision convention:

1. Market information available by the session close is evaluated.
2. Strategy predictions and signals are generated using the available information.
3. Execution is modeled for the following trading session where applicable.

This convention must remain consistent across feature construction, target calculation, and trading simulation.

## 5. Temporal Alignment

### 5.1 Objective

Financial and economic datasets frequently use different observation frequencies and publication schedules.

Temporal alignment ensures that these datasets can be combined without introducing future information.

### 5.2 Alignment Considerations

The processing workflow accounts for:

- Trading-session dates.
- Calendar dates.
- Economic observation periods.
- Publication and availability dates.
- Missing observations.
- Historical revisions.
- Different source frequencies.

### 5.3 Integrated Datasets

After validation and temporal alignment, market and economic information can be integrated into a common analytical structure.

The resulting datasets support downstream feature engineering and strategy-specific preparation.

## 6. Feature Engineering

### 6.1 General Feature Engineering

The project develops features from several information categories:

- Price and return behavior.
- Momentum.
- Volatility.
- Trading activity.
- Relative stock performance.
- Sector-level behavior.
- Macroeconomic conditions.
- Pair-level relationships.

Feature engineering is performed through dedicated scripts and research notebooks.

### 6.2 Strategy 1 Features

Strategy 1 combines stock-level features with sector-level information.

Sector-related features include:

- Sector momentum rankings.
- Relative sector strength.
- Momentum rank changes.
- Top-sector leadership indicators.
- Consecutive sector leadership information.

These features provide context for comparing stocks across different sectors.

### 6.3 Strategy 2 Features

Strategy 2 uses stock-level and pair-level information.

Stock-level features describe individual stock behavior.

Pair-level features describe the characteristics and historical behavior of a stock pair.

Categorical and numerical features are handled separately during pair-model preprocessing.

### 6.4 Preprocessing Principles

Model preprocessing must respect the separation between training and validation data.

In particular:

- Imputation parameters are fitted using training data.
- Categorical encoders are fitted using training data.
- Validation data is transformed using the fitted training preprocessors.
- Feature columns must remain consistent between training and inference.
- Identifiers and unavailable-at-decision-time fields must not be used as predictive features.

## 7. Strategy Universe Construction

### 7.1 Purpose

The strategy universe defines the set of eligible stocks used in strategy-specific research and execution.

The project uses company classification and supporting evidence to establish sector and industry assignments.

### 7.2 Current Approved Universe

The current approved strategy development universe contains:

- 233 stocks.
- 11 sectors.
- 94 industries.

Stocks without sufficient classification evidence were excluded from the approved universe.

### 7.3 Universe Usage

The universe provides a consistent stock set for:

- Feature engineering.
- Strategy-specific dataset construction.
- Model training.
- Sector-level analysis.
- Stock selection.

The approved universe is distinct from the complete universe of securities available in the US market.

## 8. Strategy 1 — Sector Rotation

### 8.1 Objective

Strategy 1 aims to identify attractive stocks by combining individual stock characteristics with sector-level relative strength.

The strategy uses predictive modeling and sector context to rank potential investment opportunities.

### 8.2 Data Inputs

The strategy uses:

- Strategy-specific stock features.
- Sector and industry classifications.
- Sector momentum features.
- Prepared stock attractiveness targets.
- Relevant historical price information for downstream strategy operations.

Benchmark information is reserved for comparative evaluation rather than predictive feature construction or target generation.

### 8.3 Prediction Targets

The strategy uses two stock-attractiveness prediction horizons:

| Target | Horizon | Role |
|---|---:|---|
| `Target_Stock_Attractiveness_21D` | 21 trading days | Primary prediction target |
| `Target_Stock_Attractiveness_63D` | 63 trading days | Secondary prediction target |

The target construction uses adjusted closing prices to represent investment attractiveness.

### 8.4 Modeling Workflow

The modeling workflow consists of:

1. Loading strategy-specific features and targets.
2. Validating identifiers and date alignment.
3. Separating training and validation periods.
4. Preparing numerical and categorical features.
5. Fitting preprocessing components on training data.
6. Training the selected predictive models.
7. Generating validation predictions.
8. Evaluating predictive performance.

### 8.5 Strategy Execution Components

The Strategy 1 implementation is organized into dedicated modules:

| Module | Main Responsibility |
|---|---|
| `strategy_1_main.py` | Strategy entry point and execution coordination. |
| `strategy_1_model.py` | Predictive model functionality. |
| `strategy_1_data.py` | Strategy data handling. |
| `strategy_1_selection.py` | Stock selection and ranking. |
| `strategy_1_benchmark.py` | Benchmark-related functionality. |
| `strategy_1_backtest.py` | Backtesting functionality. |
| `strategy_1_evaluation.py` | Evaluation functionality. |
| `portfolio_engine.py` | Portfolio construction and management logic. |
| `strategy_1_config.py` | Strategy configuration. |

The exact execution sequence and model configuration are determined by the implementation and its configuration files.

### 8.6 Evaluation

Strategy 1 evaluation should distinguish between predictive quality and portfolio performance.

Predictive evaluation may include:

- RMSE.
- R-squared.
- Rank Information Coefficient (Rank IC).
- Mean and median daily Rank IC.
- Percentage of positive Rank IC days.

Trading evaluation may include:

- Portfolio returns.
- Benchmark-relative returns.
- Drawdown.
- Risk-adjusted performance.
- Turnover and other trading-related metrics.

Predictive performance alone does not establish that a strategy is profitable or suitable for live trading.

## 9. Strategy 2 — Sector-Aware Pairs Trading

### 9.1 Objective

Strategy 2 evaluates stock pairs and identifies potential trading opportunities using stock-level predictions, pair-level predictions, and sector context.

The strategy separates individual stock forecasting from pair-level return estimation.

### 9.2 Modeling Architecture

Strategy 2 contains two modeling components.

#### Model 1 — Stock-Level Model

The stock-level model estimates future adjusted closing prices.

Its training configuration includes:

| Attribute | Value |
|---|---|
| Model | Ridge Regression |
| Target | `Future_Adj_Close_60D` |
| Prediction Horizon | 60 trading days |
| Regularization Parameter | 3.5 |

The model uses prepared stock-level features and the corresponding preprocessing workflow.

#### Model 2 — Pair-Level Model

The pair-level model estimates future pair returns.

Its training dataset contains pair-specific observations and features.

The target is:

```text
Target_Pair_Return_63D
```

The selected model is:

```python
RandomForestRegressor(
    n_estimators=100,
    max_depth=12,
    min_samples_leaf=25,
    max_features=0.5,
    random_state=42,
    n_jobs=2
)
```

Pair-level preprocessing handles numerical and categorical inputs separately.

The following identifiers are maintained for pair identification and alignment rather than being treated as ordinary predictive features:

- `Date`
- `Pair_ID`
- `Symbol_A`
- `Symbol_B`

Categorical pair information includes:

- `Pair_Strategy`
- `Cointegration_FDR_Significant`

Window boundary fields are excluded from predictive features.

### 9.3 Strategy 2 Data Components

The data modules provide functionality for:

- Loading stock-level data.
- Preparing stock model inputs.
- Loading pair-level features.
- Maintaining feature-column consistency.
- Preparing inference datasets.

Relevant modules include:

- `data/data_loader.py`
- `data/stock_dataset.py`

### 9.4 Prediction Components

The prediction modules apply saved models and fitted preprocessing components to generate stock-level and pair-level predictions.

Relevant modules include:

- `models/predictions.py`
- `models/stock_model.py`
- `models/pair_model.py`

### 9.5 Pair Ranking and Signal Generation

Predictions are used by downstream strategy components to rank candidate pairs and generate trading signals.

Relevant modules include:

- `signals/pair_ranking.py`
- `signals/signal_generator.py`

These components separate predictive outputs from the rules used to determine trading opportunities.

### 9.6 Portfolio Construction

The portfolio layer translates selected pair opportunities into portfolio positions.

Relevant modules include:

- `portfolio/portfolio_builder.py`
- `portfolio/position_sizing.py`

Their responsibilities include portfolio construction and position sizing.

### 9.7 Risk Management and Simulation

The simulation layer supports the evaluation of trading activity and portfolio behavior.

Relevant modules include:

- `simulation/risk_management.py`
- `simulation/trading_simulator.py`
- `simulation/position_valuation.py`

Performance-related components include:

- `performance/metrics.py`
- `performance/benchmark.py`

These modules provide the infrastructure for risk-related calculations, position valuation, trading simulation, and performance assessment.

## 10. Model Persistence

### 10.1 Purpose

Model persistence allows trained models and their fitted preprocessing components to be reused during strategy execution.

This avoids unnecessary retraining when valid saved artifacts are available.

### 10.2 Strategy 2 Model Bundle

Strategy 2 stores the fitted modeling components and the feature-column definitions required for inference.

The saved bundle includes:

- Stock-level model.
- Stock-level imputer.
- Stock-level scaler.
- Stock feature columns.
- Pair-level model.
- Pair numerical imputer.
- Pair categorical encoder.
- Pair feature columns.

The persistence implementation is maintained in:

```text
strategy_2_pairs_trading/models/model_persistence.py
```

The model bundle is stored under:

```text
data/models/strategy_2/strategy_2_models.joblib
```

### 10.3 Model Loading and Training

The Strategy 2 execution workflow checks for an available saved model bundle.

When a valid bundle is available, it can be loaded for inference.

If the required bundle is unavailable, the strategy's training workflow can be invoked to create and persist the models, according to the implementation.

## 11. Strategy Execution Pipeline

### 11.1 Centralized Entry Point

The project uses:

```text
src/strategies/run_pipeline.py
```

as the centralized execution entry point.

Its responsibility is to orchestrate the selected strategies rather than duplicate their internal modeling or trading logic.

### 11.2 Supported Execution Modes

The pipeline supports:

| Argument | Execution |
|---|---|
| `--strategy 1` | Strategy 1 |
| `--strategy 2` | Strategy 2 |
| `--strategy all` | Both strategies |

### 11.3 Execution Flow

The general execution process is:

1. Parse the requested strategy.
2. Import the corresponding strategy entry point.
3. Execute the selected strategy.
4. Collect the returned strategy results.
5. Persist outputs through the relevant persistence functionality.

Each strategy retains responsibility for its own internal workflow.

## 12. Result Persistence

### 12.1 Purpose

Strategy outputs must be stored separately from temporary in-memory execution results.

The project provides centralized result persistence through:

```text
src/strategies/result_persistence.py
```

### 12.2 Output Organization

Strategy results are organized by strategy:

```text
data/
└── strategy_outputs/
    ├── strategy_1/
    └── strategy_2/
```

This separation supports independent result management and makes it easier to inspect outputs from individual strategies.

### 12.3 Result Storage Considerations

Result persistence is distinct from model persistence:

- **Model Persistence:** Stores fitted models and preprocessing artifacts.
- **Result Persistence:** Stores generated strategy outputs and execution results.

The exact output files depend on the strategy and the persistence implementation.

## 13. Dashboard Architecture

### 13.1 Overview

The project includes a Flask-based dashboard.

Its primary purpose is to provide a browser-based interface for viewing and browsing available project files and strategy outputs.

### 13.2 Components

```text
dashboard/
├── app.py
├── templates/
│   ├── index.html
│   └── viewer.html
└── static/
    └── css/
        └── style.css
```

| Component | Responsibility |
|---|---|
| `app.py` | Flask application and routing. |
| `templates/index.html` | Main dashboard interface. |
| `templates/viewer.html` | File-viewing interface. |
| `static/css/style.css` | Dashboard styling. |

### 13.3 Separation from Strategy Execution

The dashboard is a presentation component.

It does not replace the strategy pipeline and is not responsible for model training or trading strategy execution.

## 14. Docker Architecture

### 14.1 Purpose

Docker provides a containerized environment for installing project dependencies and executing the application.

### 14.2 Dockerfile

The Dockerfile defines:

- Python base image.
- System dependencies.
- Python dependency installation.
- Project file copying.
- Environment variables.
- Exposed dashboard port.
- Default dashboard command.

### 14.3 Docker Build

```bash
docker build -t quant-trading-system .
```

### 14.4 Strategy Execution

Strategy execution is performed by passing the pipeline command to the container:

```bash
docker run --rm quant-trading-system \
    python /app/src/strategies/run_pipeline.py --strategy 1
```

```bash
docker run --rm quant-trading-system \
    python /app/src/strategies/run_pipeline.py --strategy 2
```

```bash
docker run --rm quant-trading-system \
    python /app/src/strategies/run_pipeline.py --strategy all
```

### 14.5 Dashboard Execution

```bash
docker run -d \
    --name quant-dashboard \
    -p 5000:5000 \
    quant-trading-system
```

The dashboard is then accessible through:

```text
http://localhost:5000
```

### 14.6 Container Storage

The strategy execution examples use disposable containers.

Files written inside a container are not automatically retained after a container started with `--rm` exits.

Persistent storage must be configured separately when outputs or newly generated model artifacts need to survive container removal.

## 15. Dependencies and Runtime Environment

### 15.1 Python Environment

The project is developed for Python 3.13.

Dependencies are maintained in:

```text
requirements.txt
```

### 15.2 Main Dependency Categories

| Category | Main Libraries |
|---|---|
| Data Processing | NumPy, Pandas, PyArrow |
| Machine Learning | Scikit-learn, XGBoost, CatBoost |
| Statistical Analysis | SciPy, Statsmodels |
| Financial Data Collection | yfinance, pandas-datareader, fredapi |
| Data Access and Storage | DuckDB, SQLAlchemy |
| Visualization | Matplotlib, Seaborn, Plotly |
| Persistence | Joblib |
| Web Application | Flask |
| Configuration | python-dotenv, PyYAML |
| Utilities | Requests, BeautifulSoup, lxml, Tenacity, tqdm |

The complete dependency list is defined by `requirements.txt`.

## 16. Reproducibility and Integrity

Reproducible research requires more than saving model files.

The project uses structured workflows and validation practices to support data and model integrity.

Important considerations include:

- Maintaining consistent dataset definitions.
- Preserving historical availability constraints.
- Avoiding leakage between training and validation.
- Fitting preprocessing components only on training data.
- Keeping feature-column definitions consistent.
- Separating model artifacts from strategy outputs.
- Maintaining organized processing scripts and documentation.
- Validating input data before strategy execution.

Where applicable, file integrity checks and dataset validation should be used to verify that inputs have not changed unexpectedly.

## 17. Limitations and Future Extensions

The system is an evolving quantitative research and engineering project.

Potential future extensions include:

- Additional quantitative trading strategies.
- Further model evaluation and optimization.
- Expanded portfolio-level risk controls.
- More comprehensive trading cost modeling.
- Improved execution simulation.
- Additional performance analytics.
- Extended dashboard capabilities.
- Automated scheduled execution and monitoring.

These extensions should be distinguished from functionality already implemented and validated.

## 18. Disclaimer

This system is intended for quantitative research, software development, and educational purposes.

Historical model performance and simulated trading results do not guarantee future returns.

Any real-world deployment requires additional validation, operational safeguards, risk controls, and consideration of transaction costs and market conditions.
