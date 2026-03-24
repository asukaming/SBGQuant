from __future__ import annotations

import numpy as np
import pandas as pd


def compute_rsi(series: pd.Series, period: int) -> pd.Series:
    delta = series.diff()
    gains = delta.clip(lower=0)
    losses = -delta.clip(upper=0)
    avg_gain = gains.ewm(alpha=1 / period, adjust=False).mean()
    avg_loss = losses.ewm(alpha=1 / period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def compute_atr(frame: pd.DataFrame, period: int) -> pd.Series:
    high_low = frame["high"] - frame["low"]
    high_close = (frame["high"] - frame["close"].shift(1)).abs()
    low_close = (frame["low"] - frame["close"].shift(1)).abs()
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    return true_range.rolling(period).mean()


def compute_zscore(series: pd.Series, window: int) -> pd.Series:
    mean = series.rolling(window).mean()
    std = series.rolling(window).std().replace(0, np.nan)
    return (series - mean) / std


def enrich_factors(frame: pd.DataFrame, macro_frame: pd.DataFrame, params: dict) -> pd.DataFrame:
    data = frame.copy()
    data = data.join(macro_frame, how="left")
    data = data.ffill().bfill()
    close = data["close"]

    fast = params["fast_ma"]
    slow = params["slow_ma"]
    momentum_window = params["momentum_window"]
    rsi_period = params["rsi_period"]
    volatility_window = params["volatility_window"]
    band_window = params["band_window"]
    macro_window = params["macro_window"]

    data["fast_ma"] = close.rolling(fast).mean()
    data["slow_ma"] = close.rolling(slow).mean()
    data["ma_spread"] = data["fast_ma"] / data["slow_ma"] - 1.0
    data["momentum"] = close.pct_change(momentum_window)
    data["rsi"] = compute_rsi(close, rsi_period)
    data["daily_return"] = close.pct_change()
    data["volatility"] = data["daily_return"].rolling(volatility_window).std() * np.sqrt(252)
    data["atr"] = compute_atr(data, period=14)
    data["atr_pct"] = data["atr"] / close

    rolling_mean = close.rolling(band_window).mean()
    rolling_std = close.rolling(band_window).std()
    data["band_mid"] = rolling_mean
    data["band_upper"] = rolling_mean + 2 * rolling_std
    data["band_lower"] = rolling_mean - 2 * rolling_std
    band_width = (data["band_upper"] - data["band_lower"]).replace(0, np.nan)
    data["band_position"] = (close - data["band_lower"]) / band_width

    data["dxy_return"] = data["dxy_close"].pct_change(5)
    data["vix_return"] = data["vix_close"].pct_change(5)
    data["crude_oil_return"] = data["crude_oil_close"].pct_change(5)
    data["rate_10y_change"] = data["rate_10y_close"].diff(5)
    data["rate_2y_change"] = data["rate_2y_close"].diff(5)
    data["yield_curve_change"] = data["rate_10y_change"] - data["rate_2y_change"]

    data["gold_dxy_corr"] = data["daily_return"].rolling(macro_window).corr(data["dxy_close"].pct_change())
    data["gold_vix_corr"] = data["daily_return"].rolling(macro_window).corr(data["vix_close"].pct_change())
    data["gold_crude_corr"] = data["daily_return"].rolling(macro_window).corr(data["crude_oil_close"].pct_change())

    data["dxy_zscore"] = compute_zscore(data["dxy_close"], macro_window)
    data["vix_zscore"] = compute_zscore(data["vix_close"], macro_window)
    data["crude_oil_zscore"] = compute_zscore(data["crude_oil_close"], macro_window)
    data["rate_10y_zscore"] = compute_zscore(data["rate_10y_close"], macro_window)
    data["yield_curve_zscore"] = compute_zscore(
        data["rate_10y_close"] - data["rate_2y_close"],
        macro_window,
    )

    return data.dropna().copy()
