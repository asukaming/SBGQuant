from __future__ import annotations

from copy import deepcopy


class FactorResearchAgent:
    name = "agent1_factor_research"

    def initial_candidates(self) -> list[dict]:
        return [
            {
                "strategy_name": "trend_momentum_balanced",
                "params": {
                    "fast_ma": 20,
                    "slow_ma": 90,
                    "momentum_window": 30,
                    "rsi_period": 14,
                    "volatility_window": 20,
                    "band_window": 20,
                    "macro_window": 30,
                    "trend_threshold": 0.003,
                    "momentum_threshold": 0.02,
                    "rsi_oversold": 38,
                    "rsi_overbought": 68,
                    "band_buy_threshold": 0.25,
                    "band_sell_threshold": 0.80,
                    "dxy_buy_zscore": -0.4,
                    "dxy_sell_zscore": 0.8,
                    "vix_buy_zscore": -0.3,
                    "vix_sell_zscore": 1.0,
                    "crude_buy_threshold": 0.015,
                    "crude_sell_threshold": -0.02,
                    "rate_buy_threshold": -0.15,
                    "rate_sell_threshold": 0.15,
                    "curve_buy_threshold": 0.05,
                    "curve_sell_threshold": -0.05,
                    "vix_hard_filter": 2.2,
                    "max_volatility": 0.28,
                    "trend_weight": 0.28,
                    "momentum_weight": 0.18,
                    "rsi_weight": 0.15,
                    "band_weight": 0.09,
                    "dxy_weight": 0.10,
                    "vix_weight": 0.06,
                    "crude_weight": 0.06,
                    "rate_weight": 0.04,
                    "curve_weight": 0.04,
                    "long_entry_score": 0.32,
                    "short_entry_score": -0.32,
                    "long_exit_score": 0.08,
                    "short_exit_score": -0.08,
                    "trend_hold_threshold": 0.012,
                    "trailing_stop_pct": 0.07,
                },
            },
            {
                "strategy_name": "trend_breakout_swing",
                "params": {
                    "fast_ma": 18,
                    "slow_ma": 75,
                    "momentum_window": 25,
                    "rsi_period": 10,
                    "volatility_window": 15,
                    "band_window": 18,
                    "macro_window": 25,
                    "trend_threshold": 0.0025,
                    "momentum_threshold": 0.012,
                    "rsi_oversold": 35,
                    "rsi_overbought": 72,
                    "band_buy_threshold": 0.20,
                    "band_sell_threshold": 0.85,
                    "dxy_buy_zscore": -0.2,
                    "dxy_sell_zscore": 0.9,
                    "vix_buy_zscore": -0.5,
                    "vix_sell_zscore": 1.2,
                    "crude_buy_threshold": 0.02,
                    "crude_sell_threshold": -0.03,
                    "rate_buy_threshold": -0.18,
                    "rate_sell_threshold": 0.18,
                    "curve_buy_threshold": 0.04,
                    "curve_sell_threshold": -0.04,
                    "vix_hard_filter": 2.5,
                    "max_volatility": 0.33,
                    "trend_weight": 0.30,
                    "momentum_weight": 0.24,
                    "rsi_weight": 0.10,
                    "band_weight": 0.06,
                    "dxy_weight": 0.10,
                    "vix_weight": 0.07,
                    "crude_weight": 0.07,
                    "rate_weight": 0.03,
                    "curve_weight": 0.03,
                    "long_entry_score": 0.34,
                    "short_entry_score": -0.34,
                    "long_exit_score": 0.05,
                    "short_exit_score": -0.05,
                    "trend_hold_threshold": 0.015,
                    "trailing_stop_pct": 0.09,
                },
            },
            {
                "strategy_name": "trend_following_macro_regime",
                "params": {
                    "fast_ma": 30,
                    "slow_ma": 140,
                    "momentum_window": 45,
                    "rsi_period": 12,
                    "volatility_window": 25,
                    "band_window": 25,
                    "macro_window": 40,
                    "trend_threshold": 0.002,
                    "momentum_threshold": 0.018,
                    "rsi_oversold": 34,
                    "rsi_overbought": 72,
                    "band_buy_threshold": 0.20,
                    "band_sell_threshold": 0.82,
                    "dxy_buy_zscore": -0.6,
                    "dxy_sell_zscore": 0.7,
                    "vix_buy_zscore": -0.2,
                    "vix_sell_zscore": 1.0,
                    "crude_buy_threshold": 0.018,
                    "crude_sell_threshold": -0.018,
                    "rate_buy_threshold": -0.14,
                    "rate_sell_threshold": 0.14,
                    "curve_buy_threshold": 0.03,
                    "curve_sell_threshold": -0.03,
                    "vix_hard_filter": 2.0,
                    "max_volatility": 0.27,
                    "trend_weight": 0.34,
                    "momentum_weight": 0.20,
                    "rsi_weight": 0.08,
                    "band_weight": 0.06,
                    "dxy_weight": 0.12,
                    "vix_weight": 0.06,
                    "crude_weight": 0.06,
                    "rate_weight": 0.04,
                    "curve_weight": 0.04,
                    "long_entry_score": 0.30,
                    "short_entry_score": -0.30,
                    "long_exit_score": 0.04,
                    "short_exit_score": -0.04,
                    "trend_hold_threshold": 0.018,
                    "trailing_stop_pct": 0.11,
                },
            },
        ]

    def revise_candidates(self, best_candidate: dict, feedback: dict, generation_size: int = 3) -> list[dict]:
        base = deepcopy(best_candidate)
        params = base["params"]

        variants = []
        multipliers = feedback.get("multipliers", [0.9, 1.0, 1.1])
        threshold_shift = feedback.get("threshold_shift", 0.0)
        vol_shift = feedback.get("vol_shift", 0.0)
        macro_shift = feedback.get("macro_shift", 0.0)
        hold_shift = feedback.get("hold_shift", 0.0)
        stop_shift = feedback.get("stop_shift", 0.0)
        momentum_shift = feedback.get("momentum_shift", 1.0)

        for idx, mult in enumerate(multipliers[:generation_size], start=1):
            candidate = deepcopy(base)
            candidate["strategy_name"] = f'{base["strategy_name"]}_rev{idx}'
            candidate["params"]["fast_ma"] = max(5, int(params["fast_ma"] * mult))
            candidate["params"]["slow_ma"] = max(candidate["params"]["fast_ma"] + 10, int(params["slow_ma"] * mult))
            candidate["params"]["momentum_window"] = max(5, int(params["momentum_window"] * mult * momentum_shift))
            candidate["params"]["macro_window"] = max(10, int(params["macro_window"] * mult))
            candidate["params"]["trend_threshold"] = max(0.0, params["trend_threshold"] + threshold_shift * (idx - 2))
            candidate["params"]["momentum_threshold"] = max(0.0, params["momentum_threshold"] + threshold_shift * (idx - 2))
            candidate["params"]["max_volatility"] = max(0.12, params["max_volatility"] + vol_shift * (idx - 2))
            candidate["params"]["dxy_weight"] = max(0.0, params["dxy_weight"] + macro_shift * (idx - 2))
            candidate["params"]["vix_weight"] = max(0.0, params["vix_weight"] + macro_shift * 0.7 * (idx - 2))
            candidate["params"]["crude_weight"] = max(0.0, params["crude_weight"] + macro_shift * 0.5 * (idx - 2))
            candidate["params"]["rate_weight"] = max(0.0, params["rate_weight"] + macro_shift * 0.3 * (idx - 2))
            candidate["params"]["long_entry_score"] = params["long_entry_score"] + 0.03 * (idx - 2)
            candidate["params"]["short_entry_score"] = params["short_entry_score"] - 0.03 * (idx - 2)
            candidate["params"]["long_exit_score"] = params["long_exit_score"] + threshold_shift * 0.5 * (idx - 2)
            candidate["params"]["short_exit_score"] = params["short_exit_score"] - threshold_shift * 0.5 * (idx - 2)
            candidate["params"]["trend_hold_threshold"] = max(
                0.002,
                params["trend_hold_threshold"] + hold_shift * (idx - 2),
            )
            candidate["params"]["trailing_stop_pct"] = min(
                0.18,
                max(0.03, params["trailing_stop_pct"] + stop_shift * (idx - 2)),
            )
            variants.append(candidate)

        return variants
