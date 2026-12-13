# Strategy 1 Python Modules

Copy these files into the project's `strategies_scripts/` directory.

Included:
- strategy_1_config.py
- strategy_1_data.py
- strategy_1_model.py
- strategy_1_selection.py
- strategy_1_backtest.py

Important:
- Keep the existing, previously tested `portfolio_engine.py` unchanged.
- The data module expects `sector_rotation_features.parquet` and
  `strategy_1_target_dataset.parquet` in the approved training directory.
- The project-root calculation in strategy_1_config.py assumes this module
  folder is directly under the project root's `strategies_scripts/` folder.
- Run import and parity tests before using these modules in production.


## Benchmark and evaluation modules

- `strategy_1_benchmark.py`: downloads and validates SPY benchmark prices.
- `strategy_1_evaluation.py`: compares SPY Buy & Hold against all allocation methods and creates the CAGR summary.

Install the benchmark data dependency in the project environment if needed:
`pip install yfinance`

The benchmark uses SPY adjusted close for Buy & Hold valuation and aligns it exactly
to each horizon's validation dates. Strategy backtest functions remain in the
existing, separately tested `portfolio_engine.py`.
