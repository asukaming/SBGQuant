# Nikkei SBG Agents

一个基于 Python 的日经股票量化研究项目，包含 3 个子 agent 和 1 个主 agent，默认分析 SoftBank Group Corp. `9984.T`：

- `FactorResearchAgent`：收集并组合股票相关量化因子与候选策略。
- `StrategyBacktestAgent`：根据因子配置生成信号、回测过去 3 年数据，并输出评价指标。
- `FeedbackAgent`：根据回测结果调整参数，把反馈交回给 Agent1。
- `CoordinatorAgent`：负责整个流程编排与多轮优化。

## 当前实现

- 标的默认使用 `9984.T`（SoftBank Group Corp.，东京证券交易所）。
- 基准默认使用 `^N225`（日经 225 指数）。
- 回测区间默认最近 3 年。
- 支持趋势、动量、RSI、波动率过滤、布林带位置等个股自身因子。
- 沿用同样的跨资产策略框架，支持美元指数、VIX、原油、2 年/10 年利率、收益率曲线等外部宏观因子。
- 支持多轮参数搜索和反馈优化。
- 输出收益指标、风险指标、交易效率指标、净值曲线。
- 在价格图上标注多头开仓、空头开仓、平仓点，并用底色区分多头持仓区间和空头持仓区间。
- 默认允许做多和做空。
- 提供“最长持仓 30 天”的约束，用来贴近“至少每 30 天做一次交易”的要求。

## 重要说明

- “3 年收益 3 倍”不能保证，市场收益受真实行情影响。当前代码把它当作优化目标，而不是承诺结果。
- 如果你想继续提高收益目标，建议后续增加日元汇率、日经行业指数、半导体指数、日债收益率、公司基本面等股票专属因子。

## 目录结构

```text
NikkeiSBGAgents/
├── main.py
├── requirements.txt
├── README.md
├── outputs/
└── nikkei_quant/
    ├── agents/
    ├── backtest.py
    ├── config.py
    ├── data.py
    ├── factors.py
    ├── strategy.py
    └── visualization.py
```

## 安装

```bash
cd NikkeiSBGAgents
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows 下在 PyCharm 中直接配置解释器并安装 `requirements.txt` 即可。

## 运行

```bash
python main.py
```

默认会：

1. 下载最近 3 年 `9984.T` 日线数据
2. 进行多轮 agent 协作优化
3. 输出：
   - `outputs/best_metrics.json`
   - `outputs/best_trades.csv`
   - `outputs/best_equity_curve.csv`
   - `outputs/best_chart.png`
   - `outputs/iteration_summary.csv`

## 当前输出指标

- 年化收益率
- 最大回撤
- 夏普比率
- 卡玛比率
- 胜率
- 盈亏比
- 波动率
- Alpha
- Beta
- 下行风险
- 索提诺比率
- 特雷诺指数
- 换手率
- 净值曲线

## 可调参数

主配置位于 `nikkei_quant/config.py`：

- `ticker`: 默认 `9984.T`
- `lookback_years`: 默认 3
- `min_trade_gap_days`: 默认 7
- `optimization_rounds`: 默认 8
- `max_holding_days`: 默认 180
- `rebalance_review_days`: 默认 30
- `allow_short`: 是否允许做空，默认 `True`
- `external_tickers`: 外部因子行情代码映射

## 你接下来可以怎么扩展

- 加入更多日股相关外部数据源
- 将单标的扩展为日经成分股组合或行业篮子
- 增加 walk-forward / rolling out-of-sample 验证
- 接入真实券商 API 做实盘执行
