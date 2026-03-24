from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from nikkei_quant.config import ProjectConfig


@dataclass
class BacktestResult:
    metrics: dict
    equity_curve: pd.DataFrame
    trades: pd.DataFrame
    signal_frame: pd.DataFrame


def _max_drawdown(equity_curve: pd.Series) -> float:
    running_max = equity_curve.cummax()
    drawdown = equity_curve / running_max - 1.0
    return float(drawdown.min())


def _profit_factor(trades: pd.DataFrame) -> float:
    if trades.empty:
        return 0.0
    gross_profit = trades.loc[trades["pnl"] > 0, "pnl"].sum()
    gross_loss = -trades.loc[trades["pnl"] < 0, "pnl"].sum()
    if gross_loss == 0:
        return float("inf") if gross_profit > 0 else 0.0
    return float(gross_profit / gross_loss)


def _profit_loss_ratio(trades: pd.DataFrame) -> float:
    if trades.empty:
        return 0.0
    avg_profit = trades.loc[trades["pnl"] > 0, "pnl"].mean()
    avg_loss = trades.loc[trades["pnl"] < 0, "pnl"].abs().mean()
    if pd.isna(avg_profit) or pd.isna(avg_loss) or avg_loss == 0:
        return 0.0
    return float(avg_profit / avg_loss)


def _alpha_beta(strategy_returns: pd.Series, benchmark_returns: pd.Series, risk_free_rate: float) -> tuple[float, float]:
    combined = pd.concat([strategy_returns, benchmark_returns], axis=1).dropna()
    if combined.empty or combined.iloc[:, 1].var() == 0:
        return 0.0, 0.0

    strategy_daily = combined.iloc[:, 0]
    benchmark_daily = combined.iloc[:, 1]
    rf_daily = risk_free_rate / 252
    excess_strategy = strategy_daily - rf_daily
    excess_benchmark = benchmark_daily - rf_daily

    beta = excess_strategy.cov(excess_benchmark) / excess_benchmark.var()
    alpha_daily = excess_strategy.mean() - beta * excess_benchmark.mean()
    alpha_annual = alpha_daily * 252
    return float(alpha_annual), float(beta)


def _capture_ratios(strategy_returns: pd.Series, asset_returns: pd.Series) -> tuple[float, float]:
    up_mask = asset_returns > 0
    down_mask = asset_returns < 0

    upside_capture = 0.0
    downside_capture = 0.0

    if up_mask.any():
        asset_up = asset_returns[up_mask].mean()
        strategy_up = strategy_returns[up_mask].mean()
        upside_capture = float(strategy_up / asset_up) if asset_up else 0.0

    if down_mask.any():
        asset_down = asset_returns[down_mask].mean()
        strategy_down = strategy_returns[down_mask].mean()
        downside_capture = float(strategy_down / asset_down) if asset_down else 0.0

    return upside_capture, downside_capture


def _compute_metrics(
    equity: pd.Series,
    daily_returns: pd.Series,
    trades: pd.DataFrame,
    benchmark_returns: pd.Series,
    asset_returns: pd.Series,
    turnover_series: pd.Series,
    config: ProjectConfig,
) -> dict:
    periods = max(len(daily_returns), 1)
    years = periods / 252
    total_return = equity.iloc[-1] / equity.iloc[0] - 1.0
    cagr = (equity.iloc[-1] / equity.iloc[0]) ** (1 / years) - 1.0 if years > 0 else 0.0
    volatility = daily_returns.std() * np.sqrt(252)
    downside_std = daily_returns[daily_returns < 0].std() * np.sqrt(252)
    sharpe = ((daily_returns.mean() * 252) - config.risk_free_rate) / volatility if volatility else 0.0
    sortino = ((daily_returns.mean() * 252) - config.risk_free_rate) / downside_std if downside_std else 0.0
    max_drawdown = _max_drawdown(equity)
    calmar = cagr / abs(max_drawdown) if max_drawdown else 0.0
    alpha, beta = _alpha_beta(daily_returns, benchmark_returns, config.risk_free_rate)
    treynor = ((daily_returns.mean() * 252) - config.risk_free_rate) / beta if beta else 0.0
    upside_capture, downside_capture = _capture_ratios(daily_returns, asset_returns)

    trade_count = int(len(trades))
    win_rate = float((trades["pnl"] > 0).mean()) if trade_count else 0.0
    avg_hold_days = float(trades["holding_days"].mean()) if trade_count else 0.0
    turnover_rate = float(turnover_series.mean() * 252 / 2) if not turnover_series.empty else 0.0
    long_trade_count = int((trades["side"] == "LONG").sum()) if trade_count else 0
    short_trade_count = int((trades["side"] == "SHORT").sum()) if trade_count else 0

    return {
        "total_return": float(total_return),
        "ending_equity": float(equity.iloc[-1]),
        "cagr": float(cagr),
        "annualized_return": float(cagr),
        "annualized_volatility": float(volatility) if pd.notna(volatility) else 0.0,
        "volatility": float(volatility) if pd.notna(volatility) else 0.0,
        "downside_risk": float(downside_std) if pd.notna(downside_std) else 0.0,
        "sharpe": float(sharpe) if pd.notna(sharpe) else 0.0,
        "sortino": float(sortino) if pd.notna(sortino) else 0.0,
        "max_drawdown": float(max_drawdown),
        "calmar": float(calmar) if pd.notna(calmar) else 0.0,
        "alpha": alpha,
        "beta": beta,
        "treynor": float(treynor) if pd.notna(treynor) else 0.0,
        "upside_capture": upside_capture,
        "downside_capture": downside_capture,
        "trade_count": trade_count,
        "long_trade_count": long_trade_count,
        "short_trade_count": short_trade_count,
        "win_rate": win_rate,
        "avg_holding_days": avg_hold_days,
        "profit_factor": _profit_factor(trades),
        "profit_loss_ratio": _profit_loss_ratio(trades),
        "turnover_rate": turnover_rate,
        "target_multiple_hit": float(total_return + 1.0 >= config.target_multiple),
    }


def run_backtest(signal_frame: pd.DataFrame, benchmark_frame: pd.DataFrame, config: ProjectConfig) -> BacktestResult:
    frame = signal_frame.copy()
    if "trailing_stop_pct" not in frame.columns:
        frame["trailing_stop_pct"] = 0.0
    frame["position"] = 0

    current_position = 0
    last_trade_dt = None
    entry_dt = None
    entry_price = None
    high_water_mark = None
    low_water_mark = None
    trades = []

    for idx, row in frame.iterrows():
        desired_position = int(row["signal"])
        if last_trade_dt is not None:
            days_since_trade = (idx - last_trade_dt).days
        else:
            days_since_trade = config.min_trade_gap_days

        must_exit = current_position != 0 and entry_dt is not None and (idx - entry_dt).days >= config.max_holding_days
        monthly_review_due = current_position != 0 and last_trade_dt is not None and days_since_trade >= config.rebalance_review_days

        if current_position == 1:
            high_water_mark = max(high_water_mark or float(row["close"]), float(row["close"]))
            trailing_stop_hit = float(row["close"]) <= high_water_mark * (1 - row.get("trailing_stop_pct", 0.0))
        elif current_position == -1:
            low_water_mark = min(low_water_mark or float(row["close"]), float(row["close"]))
            trailing_stop_hit = float(row["close"]) >= low_water_mark * (1 + row.get("trailing_stop_pct", 0.0))
        else:
            trailing_stop_hit = False

        if must_exit or trailing_stop_hit:
            desired_position = 0
        elif monthly_review_due and desired_position == current_position:
            desired_position = current_position

        if desired_position != current_position and days_since_trade >= config.min_trade_gap_days:
            if current_position != 0 and entry_price is not None and entry_dt is not None:
                pnl = current_position * ((row["close"] / entry_price) - 1.0)
                trades.append(
                    {
                        "entry_date": entry_dt,
                        "exit_date": idx,
                        "side": "LONG" if current_position == 1 else "SHORT",
                        "entry_price": float(entry_price),
                        "exit_price": float(row["close"]),
                        "pnl": float(pnl),
                        "holding_days": int((idx - entry_dt).days),
                    }
                )

            current_position = desired_position
            last_trade_dt = idx
            if current_position != 0:
                entry_dt = idx
                entry_price = float(row["close"])
                high_water_mark = float(row["close"])
                low_water_mark = float(row["close"])
            else:
                entry_dt = None
                entry_price = None
                high_water_mark = None
                low_water_mark = None

        frame.at[idx, "position"] = current_position

    if current_position != 0 and entry_price is not None and entry_dt is not None:
        last_idx = frame.index[-1]
        last_close = float(frame.iloc[-1]["close"])
        pnl = current_position * ((last_close / entry_price) - 1.0)
        trades.append(
            {
                "entry_date": entry_dt,
                "exit_date": last_idx,
                "side": "LONG" if current_position == 1 else "SHORT",
                "entry_price": float(entry_price),
                "exit_price": last_close,
                "pnl": float(pnl),
                "holding_days": int((last_idx - entry_dt).days),
            }
        )

    trades_df = pd.DataFrame(trades)

    frame["asset_return"] = frame["close"].pct_change().fillna(0.0)
    cost_rate = config.transaction_cost_bps / 10000.0
    frame["trade_flag"] = frame["position"].diff().abs().fillna(0.0)
    frame["strategy_return"] = (
        frame["position"].shift(1).fillna(0.0) * frame["asset_return"]
        - frame["trade_flag"] * cost_rate
    )
    frame["equity"] = config.initial_capital * (1.0 + frame["strategy_return"]).cumprod()
    if benchmark_frame.empty:
        benchmark_returns = pd.Series(0.0, index=frame.index)
    else:
        benchmark_close = benchmark_frame.reindex(frame.index)["close"].ffill().bfill()
        benchmark_returns = benchmark_close.pct_change().fillna(0.0)
        frame["benchmark_close"] = benchmark_close
        frame["benchmark_return"] = benchmark_returns

    metrics = _compute_metrics(
        equity=frame["equity"],
        daily_returns=frame["strategy_return"],
        trades=trades_df,
        benchmark_returns=benchmark_returns,
        asset_returns=frame["asset_return"],
        turnover_series=frame["trade_flag"],
        config=config,
    )

    equity_curve_columns = ["close", "position", "equity", "strategy_return", "raw_score", "trade_flag"]
    if "benchmark_close" in frame.columns:
        equity_curve_columns.extend(["benchmark_close", "benchmark_return"])
    equity_curve = frame[equity_curve_columns].copy()
    return BacktestResult(metrics=metrics, equity_curve=equity_curve, trades=trades_df, signal_frame=frame)


def save_result_artifacts(
    result: BacktestResult,
    strategy_name: str,
    params: dict,
    output_dir: Path,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    result.trades.to_csv(output_dir / "best_trades.csv", index=False)
    result.equity_curve.to_csv(output_dir / "best_equity_curve.csv")

    with (output_dir / "best_metrics.json").open("w", encoding="utf-8") as fp:
        json.dump(
            {"strategy_name": strategy_name, "parameters": params, "metrics": result.metrics},
            fp,
            indent=2,
            ensure_ascii=False,
        )
