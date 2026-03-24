from __future__ import annotations

from dataclasses import asdict

import pandas as pd

from nikkei_quant.agents.factor_research_agent import FactorResearchAgent
from nikkei_quant.agents.feedback_agent import FeedbackAgent
from nikkei_quant.agents.strategy_backtest_agent import StrategyBacktestAgent
from nikkei_quant.backtest import save_result_artifacts
from nikkei_quant.config import ProjectConfig
from nikkei_quant.data import download_market_data
from nikkei_quant.visualization import plot_backtest


class CoordinatorAgent:
    name = "main_coordinator_agent"

    def __init__(self, config: ProjectConfig) -> None:
        self.config = config
        self.factor_agent = FactorResearchAgent()
        self.backtest_agent = StrategyBacktestAgent()
        self.feedback_agent = FeedbackAgent()

    @staticmethod
    def _score(metrics: dict, target_multiple: float) -> float:
        realized_multiple = metrics["total_return"] + 1.0
        target_gap = min(realized_multiple / target_multiple, 1.0)
        return (
            metrics["sharpe"] * 0.18
            + metrics["calmar"] * 0.18
            + metrics["total_return"] * 0.24
            + metrics["win_rate"] * 0.10
            + metrics.get("upside_capture", 0.0) * 0.12
            - abs(min(metrics.get("downside_capture", 0.0), 0.0)) * 0.04
            + min(metrics.get("avg_holding_days", 0.0) / 60.0, 1.0) * 0.04
            + target_gap * 0.18
        )

    def run(self) -> dict:
        bundle = download_market_data(self.config)
        candidates = self.factor_agent.initial_candidates()
        best_package = None
        iteration_rows = []
        feedback = None

        for iteration in range(1, self.config.optimization_rounds + 1):
            round_results = []
            for candidate in candidates:
                result = self.backtest_agent.evaluate(bundle.price, bundle.macro, bundle.benchmark, candidate, self.config)
                score = self._score(result.metrics, self.config.target_multiple)
                round_results.append(
                    {
                        "strategy_name": candidate["strategy_name"],
                        "params": candidate["params"],
                        "result": result,
                        "score": score,
                    }
                )
                iteration_rows.append(
                    {
                        "iteration": iteration,
                        "strategy_name": candidate["strategy_name"],
                        "score": score,
                        **result.metrics,
                    }
                )

            round_results.sort(key=lambda item: item["score"], reverse=True)
            top = round_results[0]

            if best_package is None or top["score"] > best_package["score"]:
                best_package = top

            feedback = self.feedback_agent.review(top["result"].metrics)
            revised_candidates = self.factor_agent.revise_candidates(
                best_candidate={"strategy_name": top["strategy_name"], "params": top["params"]},
                feedback=feedback,
            )
            candidates = [{"strategy_name": top["strategy_name"], "params": top["params"]}] + revised_candidates

        pd.DataFrame(iteration_rows).to_csv(self.config.output_dir / "iteration_summary.csv", index=False)

        save_result_artifacts(
            result=best_package["result"],
            strategy_name=best_package["strategy_name"],
            params=best_package["params"],
            output_dir=self.config.output_dir,
        )
        plot_backtest(
            signal_frame=best_package["result"].signal_frame,
            output_path=self.config.output_dir / "best_chart.png",
            title=f'{self.config.ticker} | {best_package["strategy_name"]}',
        )

        return {
            "strategy_name": best_package["strategy_name"],
            "parameters": best_package["params"],
            "metrics": best_package["result"].metrics,
            "score": best_package["score"],
            "config": asdict(self.config),
        }
