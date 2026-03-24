from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

import pandas as pd
import yfinance as yf

from nikkei_quant.config import ProjectConfig


@dataclass
class MarketDataBundle:
    price: pd.DataFrame
    benchmark: pd.DataFrame
    macro: pd.DataFrame


def _normalize_columns(frame: pd.DataFrame) -> pd.DataFrame:
    if isinstance(frame.columns, pd.MultiIndex):
        frame.columns = frame.columns.get_level_values(0)
    frame = frame.rename(columns=str.lower)
    return frame


def _download_single_ticker(ticker: str, start_date, end_date) -> pd.DataFrame:
    frame = yf.download(
        ticker,
        start=start_date.isoformat(),
        end=(end_date + timedelta(days=1)).isoformat(),
        auto_adjust=True,
        progress=False,
    )
    if frame.empty:
        return frame
    frame = _normalize_columns(frame).dropna().copy()
    frame.index = pd.to_datetime(frame.index).tz_localize(None)
    return frame


def _build_macro_frame(
    tickers: dict[str, str],
    start_date,
    end_date,
    anchor_index: pd.Index,
) -> pd.DataFrame:
    series_map = {}
    for name, ticker in tickers.items():
        frame = _download_single_ticker(ticker, start_date, end_date)
        if frame.empty:
            continue
        if "close" not in frame.columns:
            continue
        series_map[f"{name}_close"] = frame["close"]

    if not series_map:
        raise ValueError("No macro factor data downloaded from external tickers")

    macro = pd.DataFrame(series_map).sort_index()
    macro = macro.reindex(anchor_index).ffill().bfill()
    return macro


def download_market_data(config: ProjectConfig) -> MarketDataBundle:
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=365 * config.lookback_years + 30)

    price = _download_single_ticker(config.ticker, start_date, end_date)
    benchmark = _download_single_ticker(config.benchmark_ticker, start_date, end_date)

    if price.empty:
        raise ValueError(f"No price data downloaded for {config.ticker}")

    macro = _build_macro_frame(config.external_tickers, start_date, end_date, price.index)
    if not benchmark.empty:
        benchmark = benchmark.reindex(price.index).ffill().bfill()

    return MarketDataBundle(price=price, benchmark=benchmark, macro=macro)
