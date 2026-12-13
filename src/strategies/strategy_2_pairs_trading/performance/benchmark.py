# =============================================================================
# STRATEGY 2 — BENCHMARK
# =============================================================================

import time
import numpy as np
import pandas as pd
import yfinance as yf


# =============================================================================
# 1. BENCHMARK STOCK PRICE DOWNLOADER
# =============================================================================

def DOWNLOAD_BENCHMARK_STOCK_PRICES(
    SYMBOLS,
    START_DATE,
    END_DATE,
    BATCH_SIZE=25,
    RETRIES=3,
    RETRY_DELAY=3
):

    SYMBOLS = sorted(set(SYMBOLS))

    START_DATE = pd.Timestamp(START_DATE)
    END_DATE = pd.Timestamp(END_DATE)

    DOWNLOAD_END = END_DATE + pd.Timedelta(days=1)

    RESULTS = []
    FAILED_SYMBOLS = []

    for START in range(0, len(SYMBOLS), BATCH_SIZE):

        BATCH = SYMBOLS[START:START + BATCH_SIZE]
        BATCH_RESULT = None

        for ATTEMPT in range(1, RETRIES + 1):

            try:
                DATA = yf.download(
                    tickers=BATCH,
                    start=START_DATE.strftime("%Y-%m-%d"),
                    end=DOWNLOAD_END.strftime("%Y-%m-%d"),
                    auto_adjust=False,
                    actions=False,
                    threads=False,
                    progress=False,
                    timeout=30
                )

                if DATA is not None and not DATA.empty:
                    BATCH_RESULT = DATA
                    break

            except Exception:
                pass

            if ATTEMPT < RETRIES:
                time.sleep(RETRY_DELAY)

        if BATCH_RESULT is None:
            FAILED_SYMBOLS.extend(BATCH)
            continue

        if isinstance(BATCH_RESULT.columns, pd.MultiIndex):

            AVAILABLE_SYMBOLS = set(
                BATCH_RESULT.columns.get_level_values(-1)
            )

            for SYMBOL in BATCH:

                if SYMBOL not in AVAILABLE_SYMBOLS:
                    FAILED_SYMBOLS.append(SYMBOL)
                    continue

                try:
                    STOCK_DATA = BATCH_RESULT.xs(
                        SYMBOL,
                        axis=1,
                        level=-1
                    ).reset_index()

                    if "Adj Close" not in STOCK_DATA.columns:
                        FAILED_SYMBOLS.append(SYMBOL)
                        continue

                    STOCK_DATA["Original_Symbol"] = SYMBOL
                    RESULTS.append(STOCK_DATA)

                except Exception:
                    FAILED_SYMBOLS.append(SYMBOL)

        else:

            if len(BATCH) == 1:

                STOCK_DATA = BATCH_RESULT.reset_index()
                STOCK_DATA["Original_Symbol"] = BATCH[0]

                if "Adj Close" in STOCK_DATA.columns:
                    RESULTS.append(STOCK_DATA)
                else:
                    FAILED_SYMBOLS.append(BATCH[0])

            else:
                FAILED_SYMBOLS.extend(BATCH)

        print(
            f"Processed {min(START + BATCH_SIZE, len(SYMBOLS)):,}"
            f" / {len(SYMBOLS):,} stocks"
        )

    if not RESULTS:
        return pd.DataFrame(), FAILED_SYMBOLS

    PRICES_DF = pd.concat(RESULTS, ignore_index=True)

    PRICES_DF["Date"] = pd.to_datetime(PRICES_DF["Date"])

    PRICES_DF = PRICES_DF[
        [
            "Date",
            "Original_Symbol",
            "Open",
            "Close",
            "Adj Close"
        ]
    ].copy()

    PRICES_DF = PRICES_DF.sort_values(
        ["Date", "Original_Symbol"]
    ).reset_index(drop=True)

    return PRICES_DF, sorted(set(FAILED_SYMBOLS))


# =============================================================================
# 2. EQUAL-WEIGHT STOCK BENCHMARK
# Source: Notebook Cell 127
# =============================================================================

def BUILD_STOCK_BENCHMARK(
    PRICES_DF,
    SYMBOLS,
    INITIAL_CAPITAL=100_000.0,
    TRADING_DAYS=252
):

    REQUIRED_COLUMNS = [
        "Date",
        "Original_Symbol",
        "Adj Close"
    ]

    MISSING_COLUMNS = [
        COL for COL in REQUIRED_COLUMNS
        if COL not in PRICES_DF.columns
    ]

    if MISSING_COLUMNS:
        raise ValueError(
            f"Missing required columns: {MISSING_COLUMNS}"
        )

    SYMBOLS = sorted(set(SYMBOLS))

    DATA = PRICES_DF[REQUIRED_COLUMNS].copy()

    DATA["Date"] = pd.to_datetime(DATA["Date"])

    DATA = DATA[
        DATA["Original_Symbol"].isin(SYMBOLS)
    ].copy()

    if DATA.duplicated(
        ["Date", "Original_Symbol"]
    ).any():
        raise ValueError(
            "Duplicate Date-Symbol observations found."
        )

    if INITIAL_CAPITAL <= 0 or TRADING_DAYS <= 0:
        raise ValueError("Invalid capital or trading days.")

    # -------------------------------------------------------------------------
    # PRICE PANEL
    # -------------------------------------------------------------------------

    PRICE_PIVOT = (
        DATA.pivot(
            index="Date",
            columns="Original_Symbol",
            values="Adj Close"
        )
        .sort_index()
    )

    if len(PRICE_PIVOT) < 2:
        raise ValueError("Insufficient trading sessions.")

    # -------------------------------------------------------------------------
    # INITIAL ELIGIBILITY
    # -------------------------------------------------------------------------

    INITIAL_DATE = PRICE_PIVOT.index[0]

    AVAILABLE_AT_START = PRICE_PIVOT.iloc[0]

    ELIGIBLE_SYMBOLS = sorted(
        AVAILABLE_AT_START[
            AVAILABLE_AT_START.notna()
            & np.isfinite(AVAILABLE_AT_START)
            & (AVAILABLE_AT_START > 0)
        ].index.tolist()
    )

    EXCLUDED_SYMBOLS = sorted(
        set(SYMBOLS) - set(ELIGIBLE_SYMBOLS)
    )

    if not ELIGIBLE_SYMBOLS:
        raise ValueError("No eligible stocks at initial date.")

    PRICE_PIVOT = PRICE_PIVOT[ELIGIBLE_SYMBOLS]

    # -------------------------------------------------------------------------
    # COMPLETE PRICE VALIDATION
    # -------------------------------------------------------------------------

    if PRICE_PIVOT.isna().any().any():

        MISSING_BY_STOCK = PRICE_PIVOT.isna().sum()

        raise ValueError(
            "Missing prices found after initial eligibility filtering:\n"
            f"{MISSING_BY_STOCK[MISSING_BY_STOCK > 0]}"
        )

    if (
        ~np.isfinite(PRICE_PIVOT.to_numpy())
    ).any() or (PRICE_PIVOT <= 0).any().any():

        raise ValueError("Invalid prices found.")

    # -------------------------------------------------------------------------
    # EQUAL-WEIGHT BUY & HOLD
    # -------------------------------------------------------------------------

    ALLOCATION_PER_STOCK = (
        INITIAL_CAPITAL / len(ELIGIBLE_SYMBOLS)
    )

    INITIAL_PRICES = PRICE_PIVOT.iloc[0]

    SHARES = ALLOCATION_PER_STOCK / INITIAL_PRICES

    EQUITY = PRICE_PIVOT.mul(
        SHARES,
        axis=1
    ).sum(axis=1)

    EQUITY_CURVE = pd.DataFrame({
        "Date": EQUITY.index,
        "Benchmark_Equity": EQUITY.values
    })

    EQUITY_CURVE["Daily_Return"] = (
        EQUITY_CURVE["Benchmark_Equity"].pct_change()
    )

    EQUITY_CURVE["Rolling_Return_21D"] = (
        EQUITY_CURVE["Benchmark_Equity"].pct_change(21)
    )

    EQUITY_CURVE["Rolling_Return_63D"] = (
        EQUITY_CURVE["Benchmark_Equity"].pct_change(63)
    )

    EQUITY_CURVE["Drawdown"] = (
        EQUITY_CURVE["Benchmark_Equity"]
        / EQUITY_CURVE["Benchmark_Equity"].cummax()
        - 1
    )

    # -------------------------------------------------------------------------
    # PERFORMANCE METRICS
    # -------------------------------------------------------------------------

    DAILY_RETURNS = EQUITY_CURVE["Daily_Return"].dropna()

    TOTAL_RETURN = (
        EQUITY.iloc[-1] / INITIAL_CAPITAL - 1
    )

    CAGR = (
        (EQUITY.iloc[-1] / INITIAL_CAPITAL)
        ** (TRADING_DAYS / (len(EQUITY) - 1))
    ) - 1

    DAILY_VOLATILITY = DAILY_RETURNS.std()

    ANNUALIZED_VOLATILITY = (
        DAILY_VOLATILITY * np.sqrt(TRADING_DAYS)
    )

    SHARPE_RATIO = (
        DAILY_RETURNS.mean() / DAILY_VOLATILITY
        * np.sqrt(TRADING_DAYS)
        if DAILY_VOLATILITY > 0 else np.nan
    )

    MAX_DRAWDOWN = EQUITY_CURVE["Drawdown"].min()

    # -------------------------------------------------------------------------
    # SUMMARY
    # -------------------------------------------------------------------------

    METRICS = {
        "Initial_Capital": INITIAL_CAPITAL,
        "Final_Equity": float(EQUITY.iloc[-1]),
        "Total_Return": float(TOTAL_RETURN),
        "CAGR": float(CAGR),
        "Annualized_Volatility": float(ANNUALIZED_VOLATILITY),
        "Sharpe_Ratio": float(SHARPE_RATIO),
        "Max_Drawdown": float(MAX_DRAWDOWN),
        "Original_Stocks": len(SYMBOLS),
        "Included_Stocks": len(ELIGIBLE_SYMBOLS),
        "Excluded_Stocks": len(EXCLUDED_SYMBOLS),
        "Number_of_Sessions": len(EQUITY),
        "Allocation_Per_Stock": ALLOCATION_PER_STOCK,
        "Start_Date": EQUITY.index.min(),
        "End_Date": EQUITY.index.max(),
    }

    return {
        "Equity_Curve": EQUITY_CURVE,
        "Metrics": METRICS,
        "Shares": SHARES,
        "Price_Pivot": PRICE_PIVOT,
        "Included_Symbols": ELIGIBLE_SYMBOLS,
        "Excluded_Symbols": EXCLUDED_SYMBOLS,
    }
