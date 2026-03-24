from nikkei_quant.agents.coordinator_agent import CoordinatorAgent
from nikkei_quant.config import ProjectConfig


def main() -> None:
    config = ProjectConfig()
    coordinator = CoordinatorAgent(config)
    result = coordinator.run()

    print("Best strategy name:", result["strategy_name"])
    print("Score:", round(result["score"], 4))
    print("Total return:", f'{result["metrics"]["total_return"]:.2%}')
    print("CAGR:", f'{result["metrics"]["cagr"]:.2%}')
    print("Max drawdown:", f'{result["metrics"]["max_drawdown"]:.2%}')
    print("Sharpe:", round(result["metrics"]["sharpe"], 3))
    print("Trades:", result["metrics"]["trade_count"])
    print("Artifacts written to:", config.output_dir)


if __name__ == "__main__":
    main()
