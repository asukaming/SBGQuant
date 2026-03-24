from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ProjectConfig:
    ticker: str = "9984.T"
    benchmark_ticker: str = "^N225"
    lookback_years: int = 3
    initial_capital: float = 100000.0
    optimization_rounds: int = 8
    min_trade_gap_days: int = 7
    max_holding_days: int = 180
    rebalance_review_days: int = 30
    transaction_cost_bps: float = 8.0
    allow_short: bool = True
    risk_free_rate: float = 0.02
    target_multiple: float = 3.0
    external_tickers: dict[str, str] = field(
        default_factory=lambda: {
            "dxy": "DX-Y.NYB",
            "vix": "^VIX",
            "crude_oil": "CL=F",
            "rate_10y": "^TNX",
            "rate_2y": "^IRX",
        }
    )
    output_dir: Path = field(default_factory=lambda: Path("outputs"))

    def __post_init__(self) -> None:
        self.output_dir.mkdir(parents=True, exist_ok=True)
