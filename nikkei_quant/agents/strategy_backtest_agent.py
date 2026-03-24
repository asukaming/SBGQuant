from __future__ import annotations

from nikkei_quant.backtest import BacktestResult, run_backtest
from nikkei_quant.config import ProjectConfig
from nikkei_quant.factors import enrich_factors
from nikkei_quant.strategy import build_signal_frame


class StrategyBacktestAgent:
    name = "agent2_strategy_backtest"

    def evaluate(self, price_frame, macro_frame, benchmark_frame, candidate: dict, config: ProjectConfig) -> BacktestResult:
        enriched = enrich_factors(price_frame, macro_frame, candidate["params"])
        signal_frame = build_signal_frame(enriched, candidate["params"], config.allow_short)
        return run_backtest(signal_frame, benchmark_frame, config)
