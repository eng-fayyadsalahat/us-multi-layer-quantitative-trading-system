"""
US Multi-Layer Quantitative Trading System
Main pipeline entry point.

The pipeline only orchestrates the existing strategy functions.
It does not duplicate data processing, modelling, signal, or simulation logic.
"""

from __future__ import annotations

import argparse
import logging
from typing import Any


LOGGER = logging.getLogger("pipeline")


def run_pipeline(
    strategy_1: bool = True,
    strategy_2: bool = True,
) -> dict[str, Any]:
    """Run the selected strategies and return their outputs."""

    results: dict[str, Any] = {}

    if strategy_1:
        LOGGER.info("Starting Strategy 1 — Sector Rotation")

        from strategy_1_sector_rotation.strategy_1_main import RUN_STRATEGY_1

        results["strategy_1"] = RUN_STRATEGY_1()

        LOGGER.info("Strategy 1 completed")

    if strategy_2:
        LOGGER.info("Starting Strategy 2 — Sector-Aware Pairs Trading")

        from strategy_2_pairs_trading.main import RUN_STRATEGY_2

        results["strategy_2"] = RUN_STRATEGY_2()

        LOGGER.info("Strategy 2 completed")

    return results


def main():
    parser = argparse.ArgumentParser(
        description="US Multi-Layer Quantitative Trading System"
    )

    parser.add_argument(
        "--strategy",
        choices=("1", "2", "all"),
        default="1",
        help="Strategy to execute: 1, 2, or all",
    )

    args = parser.parse_args()

    run_pipeline(
        strategy_1=args.strategy in ("1", "all"),
        strategy_2=args.strategy in ("2", "all"),
    )


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    main()