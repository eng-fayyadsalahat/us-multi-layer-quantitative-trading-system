# Strategy 2 — Sector-Aware Pairs Trading

## Overview
Strategy 2 is a machine-learning-based pairs trading system. It combines stock-level and pair-level predictions to generate trading signals, construct portfolios, simulate trades, and evaluate performance.

## Project Structure

- `train.py` — Trains the stock and pair prediction models.
- `main.py` — Runs daily signal generation and historical backtesting.
- `config.py` — Stores project paths and strategy configurations.
- `data/` — Loads and prepares training data.
- `models/` — Contains models, prediction functions, and optional model persistence.
- `signals/` — Generates trading signals, applies liquidity filters, and ranks pairs.
- `portfolio/` — Builds portfolios and calculates position sizes.
- `simulation/` — Handles trading simulation, risk management, and position valuation.
- `performance/` — Calculates performance metrics and benchmark results.
- `audits/` — Contains validation and audit functions.

## Main Workflows

### 1. Model Training
Run `TRAIN_STRATEGY_2()` from `train.py` to train both models and evaluate their validation performance.

Model saving is optional. Use `SAVE_STRATEGY_2_MODELS()` when persistent storage is desired.

### 2. Daily Signal Generation
Use `RUN_STRATEGY_2_SIGNALS()` from `main.py` to generate predictions, trading signals, liquidity-filtered pairs, rankings, and portfolio candidates.

### 3. Historical Backtesting
Use `RUN_STRATEGY_2_BACKTEST()` to simulate historical trades, evaluate performance, and optionally compare results against a benchmark.

## Notes
- Daily signal generation does not require future realized returns.
- Historical backtesting requires prepared candidate and price-path data.
- Benchmark evaluation is optional.
- Training, inference, and backtesting are kept as separate workflows.
