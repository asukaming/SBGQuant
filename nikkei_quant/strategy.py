from __future__ import annotations

import numpy as np
import pandas as pd


def build_signal_frame(data: pd.DataFrame, strategy_spec: dict, allow_short: bool) -> pd.DataFrame:
    frame = data.copy()

    trend_score = np.where(frame["ma_spread"] > strategy_spec["trend_threshold"], 1.0, -1.0)
    momentum_score = np.where(frame["momentum"] > strategy_spec["momentum_threshold"], 1.0, -1.0)
    rsi_score = np.select(
        [
            frame["rsi"] <= strategy_spec["rsi_oversold"],
            frame["rsi"] >= strategy_spec["rsi_overbought"],
        ],
        [1.0, -1.0],
        default=0.0,
    )
    band_score = np.select(
        [
            frame["band_position"] <= strategy_spec["band_buy_threshold"],
            frame["band_position"] >= strategy_spec["band_sell_threshold"],
        ],
        [1.0, -1.0],
        default=0.0,
    )
    macro_dxy_score = np.select(
        [
            frame["dxy_zscore"] <= strategy_spec["dxy_buy_zscore"],
            frame["dxy_zscore"] >= strategy_spec["dxy_sell_zscore"],
        ],
        [1.0, -1.0],
        default=0.0,
    )
    macro_vix_score = np.select(
        [
            frame["vix_zscore"] <= strategy_spec["vix_buy_zscore"],
            frame["vix_zscore"] >= strategy_spec["vix_sell_zscore"],
        ],
        [1.0, -1.0],
        default=0.0,
    )
    macro_crude_score = np.select(
        [
            frame["crude_oil_return"] >= strategy_spec["crude_buy_threshold"],
            frame["crude_oil_return"] <= strategy_spec["crude_sell_threshold"],
        ],
        [1.0, -1.0],
        default=0.0,
    )
    macro_rate_score = np.select(
        [
            frame["rate_10y_change"] <= strategy_spec["rate_buy_threshold"],
            frame["rate_10y_change"] >= strategy_spec["rate_sell_threshold"],
        ],
        [1.0, -1.0],
        default=0.0,
    )
    macro_curve_score = np.select(
        [
            frame["yield_curve_change"] >= strategy_spec["curve_buy_threshold"],
            frame["yield_curve_change"] <= strategy_spec["curve_sell_threshold"],
        ],
        [1.0, -1.0],
        default=0.0,
    )
    vol_filter = np.where(frame["volatility"] <= strategy_spec["max_volatility"], 1.0, 0.0)
    stress_filter = np.where(frame["vix_zscore"] <= strategy_spec["vix_hard_filter"], 1.0, 0.0)

    trend_regime = np.select(
        [
            frame["ma_spread"] >= strategy_spec["trend_hold_threshold"],
            frame["ma_spread"] <= -strategy_spec["trend_hold_threshold"],
        ],
        [1.0, -1.0],
        default=0.0,
    )

    weighted_score = (
        trend_score * strategy_spec["trend_weight"]
        + momentum_score * strategy_spec["momentum_weight"]
        + rsi_score * strategy_spec["rsi_weight"]
        + band_score * strategy_spec["band_weight"]
        + macro_dxy_score * strategy_spec["dxy_weight"]
        + macro_vix_score * strategy_spec["vix_weight"]
        + macro_crude_score * strategy_spec["crude_weight"]
        + macro_rate_score * strategy_spec["rate_weight"]
        + macro_curve_score * strategy_spec["curve_weight"]
    ) * vol_filter * stress_filter

    frame["raw_score"] = weighted_score
    frame["trailing_stop_pct"] = float(strategy_spec["trailing_stop_pct"])
    frame["signal"] = 0

    current_position = 0
    for idx in frame.index:
        score = float(frame.at[idx, "raw_score"])
        regime = float(trend_regime[frame.index.get_loc(idx)])

        if current_position == 0:
            if score >= strategy_spec["long_entry_score"]:
                current_position = 1
            elif allow_short and score <= strategy_spec["short_entry_score"]:
                current_position = -1
        elif current_position == 1:
            should_exit_long = score <= strategy_spec["long_exit_score"] or regime < 0
            if should_exit_long:
                if allow_short and score <= strategy_spec["short_entry_score"]:
                    current_position = -1
                else:
                    current_position = 0
        elif current_position == -1:
            should_exit_short = score >= strategy_spec["short_exit_score"] or regime > 0
            if should_exit_short:
                if score >= strategy_spec["long_entry_score"]:
                    current_position = 1
                else:
                    current_position = 0

        frame.at[idx, "signal"] = current_position

    return frame
