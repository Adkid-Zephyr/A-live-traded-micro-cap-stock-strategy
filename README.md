# Micro-cap rotation strategy (A-shares, JoinQuant)

[English](#english) | [中文](#中文)

<a name="english"></a>

The core of a small-cap strategy run on JoinQuant (聚宽) from November 2024 to July 2025. The micro-cap effect, where the smallest listed companies earn excess returns, has been one of the most persistent factors in China's A-share market; this code keeps only that factor so it is easy to read and extend.

## Logic

Every 5 trading days:

1. Take all A-shares with a total market cap between 2 and 3 billion CNY (`market_cap` 20–30, in units of 100 million CNY), sorted from smallest to largest.
2. Drop suspended stocks, ST stocks, and stocks sitting at the daily limit-up (they cannot be bought).
3. Target the 3 smallest remaining stocks.
4. Sell any holding that is no longer a target; buy the missing targets with equal shares of the available cash.

Costs: 0.03% commission each way (minimum 5 CNY) plus 0.1% stamp duty on sales. Benchmark: CSI 300.

All parameters (`stocknum`, `refresh_rate`, `cap_min`, `cap_max`, `protect_pct`) are set in `initialize()`.

## How to run

Create a stock strategy on [JoinQuant](https://www.joinquant.com), paste in `micro_cap_joinquant.py`, and run a backtest or simulated trading. The code uses JoinQuant's API (`get_fundamentals`, `order_value`, …) and does not run elsewhere.

`tests/test_strategy_offline.py` checks the rebalancing logic offline against a minimal fake of that API (`python -m pytest`). It checks which orders are sent, not fills or returns, so confirm any change with a JoinQuant backtest.

## Changelog

The JoinQuant trading log in `logs/` (converted from GBK to UTF-8) showed problems that the current version fixes:

| Issue in the first version | Evidence in the log | Fix |
|---|---|---|
| STAR Market (688xxx) market orders were rejected because they need a protective price | 12 of 37 rebalances had a rejected buy, leaving one third of the capital in cash until the next rebalance | Every order now carries a protective price 2% beyond the last price, capped at the daily limit |
| All holdings were sold at each rebalance, including stocks still selected, and then bought back | 2 same-day round trips, about 0.16% of the position lost to costs each time | Only holdings that leave the target list are sold |
| Stocks at limit-up could be selected but not bought | — | Limit-up stocks are skipped unless already held |

The first version is in the git history as `Code under Back-testing_Joinquant.py`.

## Risks

Micro-caps are illiquid and crowded; drawdowns can be deep and the factor can stop working (as in early 2024). With 3 holdings the portfolio is highly concentrated. For research and education only; not investment advice.

---

<a name="中文"></a>

# A 股微盘股轮动策略（聚宽）

该策略的核心代码，2024 年 11 月至 2025 年 7 月在聚宽上运行。微盘股效应（市值最小的公司获得超额收益）是 A 股长期有效的因子之一；这里只保留这个因子，方便阅读和扩展。

## 逻辑

每 5 个交易日：

1. 取全部 A 股中总市值在 20 亿到 30 亿元之间的股票，按市值从小到大排序。
2. 剔除停牌、ST 和当日涨停（买不进）的股票。
3. 选市值最小的 3 只作为目标。
4. 卖出不在目标里的持仓，用可用资金等额买入还没持有的目标股。

费用：买卖佣金各万分之三（最低 5 元），卖出另收千分之一印花税。基准为沪深 300。

参数（`stocknum`、`refresh_rate`、`cap_min`、`cap_max`、`protect_pct`）都在 `initialize()` 里。

## 运行

在聚宽新建股票策略，粘贴 `micro_cap_joinquant.py`，运行回测或模拟交易即可。代码依赖聚宽 API，不能在本地直接运行。

`tests/test_strategy_offline.py` 用简化的假 API 离线检查调仓逻辑（`python -m pytest`），只验证发出了哪些订单，不模拟成交和收益，改动后仍需在聚宽回测确认。

## 更新说明

`logs/` 中的聚宽交易日志（已从 GBK 转成 UTF-8）暴露了几个问题，当前版本已修正：

- **科创板市价单被拒**：科创板（688 开头）市价单必须指定保护限价。37 次调仓中有 12 次买单被拒，三分之一资金空仓到下次调仓。现在所有订单都带上偏离最新价 2% 的保护价，并且不超过涨跌停价。
- **仍入选的股票被卖出再买回**：旧版每次调仓清空全部持仓。日志里出现 2 次当日卖出又买回同一只股票，每次白白损失约 0.16% 的交易成本。现在只卖出掉出目标名单的持仓。
- **涨停股选中却买不进**：现在跳过涨停股，已持有的除外。

旧版代码保留在 git 历史中（`Code under Back-testing_Joinquant.py`）。

## 风险

微盘股流动性差、拥挤度高，回撤可能很深，因子也可能阶段性失效（如 2024 年初）。只持有 3 只股票，集中度很高。仅供研究学习，不构成投资建议。
