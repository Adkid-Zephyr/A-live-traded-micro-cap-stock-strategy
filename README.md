# JoinQuant A-share micro-cap strategy

A small, auditable JoinQuant strategy that selects the three lowest-market-cap tradeable stocks in the configured CNY 2–3 billion market-cap range and rebalances every five trading days.

## What changed

The original version scheduled the strategy on `every_bar` and incremented the rebalance counter on every callback. That could turn “every five trading days” into “every five intraday bars.” The current version runs once per trading day at 09:35 and counts trading-day callbacks explicitly.

It also:

- rebalances existing holdings to target weights instead of liquidating everything first;
- skips paused, ST, delisting-marked and limit-up/limit-down stocks;
- excludes stocks listed for fewer than 375 calendar days;
- keeps current holdings unchanged when no valid candidate exists;
- includes a small platform-independent schedule test.

## Run on JoinQuant

1. Create a JoinQuant backtest.
2. Copy `strategy.py` into the strategy editor.
3. Configure the backtest dates, initial capital and benchmark.
4. Run the backtest and inspect turnover, fill failures, maximum drawdown and capacity—not only headline return.

The market-cap unit follows JoinQuant's `valuation.market_cap` field. Verify the platform's current data definition before changing the `between(20, 30)` filter.

## Local check

The JoinQuant APIs are injected by the hosted runtime, so a complete local backtest is not available in this repository. The platform-independent scheduling logic can be checked with:

```bash
python -m unittest discover -s tests -v
```

## Risks and limitations

Micro-cap strategies are exposed to liquidity constraints, limit events, survivorship and look-ahead mistakes, corporate actions, transaction costs and material market-impact risk. A historical backtest or uploaded trade log is not evidence that future live performance will match it.

This project is for research and education only and is not investment advice.
