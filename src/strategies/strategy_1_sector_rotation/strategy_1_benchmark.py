"""SPY benchmark data download utilities for Strategy 1."""

import time

import pandas as pd
import yfinance as yf


def download_spy_benchmark(start_date, end_date, retries=3, retry_delay=2):
    """Download validated SPY OHLC and adjusted-close data.

    Yahoo Finance's end date is exclusive, so one calendar day is added.
    Returns columns: Date, Original_Symbol, Open, Close, Adj Close.
    """
    start_date = pd.Timestamp(start_date).normalize()
    end_date = pd.Timestamp(end_date).normalize()

    if end_date < start_date:
        raise ValueError("end_date must be on or after start_date.")
    if retries < 1:
        raise ValueError("retries must be at least 1.")

    download_end = end_date + pd.Timedelta(days=1)

    for attempt in range(1, retries + 1):
        try:
            raw = yf.download(
                "SPY",
                start=start_date.strftime("%Y-%m-%d"),
                end=download_end.strftime("%Y-%m-%d"),
                auto_adjust=False,
                actions=False,
                progress=False,
                threads=False,
                timeout=30,
            )

            if raw is None or raw.empty:
                raise ValueError("Yahoo Finance returned empty data.")

            if isinstance(raw.columns, pd.MultiIndex):
                raw.columns = raw.columns.get_level_values(0)

            required_columns = ["Open", "Close", "Adj Close"]
            missing_columns = [
                column for column in required_columns if column not in raw.columns
            ]
            if missing_columns:
                raise ValueError(f"Missing required columns: {missing_columns}")

            result = raw[required_columns].copy().reset_index()
            if "Date" not in result.columns:
                # Accommodate dataframes whose index name is not Date.
                result = result.rename(columns={result.columns[0]: "Date"})

            result["Date"] = (
                pd.to_datetime(result["Date"])
                .dt.tz_localize(None)
                .dt.normalize()
            )
            result["Original_Symbol"] = "SPY"
            result = result[
                ["Date", "Original_Symbol", "Open", "Close", "Adj Close"]
            ].sort_values("Date").reset_index(drop=True)

            if result.empty:
                raise ValueError("No valid SPY observations.")
            if result["Date"].duplicated().any():
                raise ValueError("Duplicate dates detected.")
            if result[required_columns].isna().any().any():
                raise ValueError("Missing price values detected.")
            if (result[required_columns] <= 0).any().any():
                raise ValueError("Non-positive SPY prices detected.")

            return result

        except Exception as error:
            print(f"Attempt {attempt}/{retries} failed: {error}")
            if attempt < retries:
                time.sleep(retry_delay)

    print("\\nFAIL | SPY download unsuccessful.")
    return pd.DataFrame()
