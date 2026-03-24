from __future__ import annotations


class FeedbackAgent:
    name = "agent3_feedback"

    def review(self, metrics: dict) -> dict:
        feedback = {
            "multipliers": [0.9, 1.0, 1.1],
            "threshold_shift": 0.0,
            "vol_shift": 0.0,
            "macro_shift": 0.0,
            "hold_shift": 0.0,
            "stop_shift": 0.0,
            "momentum_shift": 1.0,
        }

        if metrics["trade_count"] < 10:
            feedback["multipliers"] = [0.8, 0.95, 1.05]
            feedback["threshold_shift"] = -0.002
            feedback["momentum_shift"] = 0.9

        if metrics["max_drawdown"] < -0.20:
            feedback["vol_shift"] = -0.03
            feedback["threshold_shift"] = 0.001
            feedback["macro_shift"] = 0.01
            feedback["stop_shift"] = -0.01

        if metrics["sharpe"] < 0.7:
            feedback["threshold_shift"] = feedback["threshold_shift"] + 0.001
            feedback["macro_shift"] = feedback["macro_shift"] + 0.005

        if metrics["total_return"] < 0.5:
            feedback["multipliers"] = [0.85, 1.0, 1.15]
            feedback["macro_shift"] = feedback["macro_shift"] + 0.01
            feedback["hold_shift"] = feedback["hold_shift"] + 0.004
            feedback["stop_shift"] = feedback["stop_shift"] + 0.01
            feedback["momentum_shift"] = 1.1

        if metrics.get("upside_capture", 0.0) < 0.65:
            feedback["threshold_shift"] = feedback["threshold_shift"] - 0.002
            feedback["hold_shift"] = feedback["hold_shift"] + 0.006
            feedback["stop_shift"] = feedback["stop_shift"] + 0.015

        if metrics.get("avg_holding_days", 0.0) < 20:
            feedback["hold_shift"] = feedback["hold_shift"] + 0.004
            feedback["stop_shift"] = feedback["stop_shift"] + 0.01

        if metrics.get("turnover_rate", 0.0) > 10:
            feedback["threshold_shift"] = feedback["threshold_shift"] + 0.002
            feedback["stop_shift"] = feedback["stop_shift"] - 0.01

        return feedback
