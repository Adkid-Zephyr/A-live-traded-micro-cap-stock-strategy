"""Offline check of the rebalancing logic with a minimal fake JoinQuant API.

This does not reproduce JoinQuant's fills or prices; it checks which orders
the strategy sends and with what order style.
"""
import types
from pathlib import Path

import pandas as pd
import pytest

SRC = (Path(__file__).resolve().parents[1] / "micro_cap_joinquant.py").read_text()


class Quote(types.SimpleNamespace):
    pass


def make_env(universe, quotes, positions, cash=1_000_000):
    orders = []
    env = {}

    class MarketOrderStyle:
        def __init__(self, limit_price=None):
            self.limit_price = limit_price

    class _Q:  # query(...).filter(...).order_by(...)
        def filter(self, *a): return self
        def order_by(self, *a): return self

    class _Field:
        def between(self, *a): return None
        def asc(self): return None

    env.update(
        g=types.SimpleNamespace(),
        query=lambda *a: _Q(),
        valuation=types.SimpleNamespace(code=_Field(), market_cap=_Field()),
        get_fundamentals=lambda q: pd.DataFrame({"code": universe}),
        get_current_data=lambda: quotes,
        MarketOrderStyle=MarketOrderStyle,
        order_target_value=lambda s, v, style=None: (orders.append(("sell", s, style)),
                                                     positions.pop(s, None)),
        order_value=lambda s, v, style=None: orders.append(("buy", s, v, style)),
        set_benchmark=lambda *a: None, set_option=lambda *a: None,
        set_order_cost=lambda *a, **k: None, OrderCost=lambda **k: None,
        run_daily=lambda *a: None,
    )
    exec(SRC, env)
    ctx = types.SimpleNamespace(portfolio=types.SimpleNamespace(
        positions=positions, available_cash=cash))
    env["initialize"](ctx)
    return env, ctx, orders


def q(price=10.0, paused=False, st=False, limit_up=False):
    hi = price if limit_up else round(price * 1.1, 2)
    return Quote(last_price=price, high_limit=hi, low_limit=round(price * 0.9, 2),
                 paused=paused, is_st=st)


def test_keeps_selected_holdings_and_only_trades_the_difference():
    quotes = {s: q() for s in ["A", "B", "C", "D"]}
    positions = {"A": 1, "X": 1}
    quotes["X"] = q()
    env, ctx, orders = make_env(["A", "B", "C", "D"], quotes, positions)
    env["trade"](ctx)
    sells = [o[1] for o in orders if o[0] == "sell"]
    buys = [o[1] for o in orders if o[0] == "buy"]
    assert sells == ["X"]                 # A is still a target: not sold
    assert buys == ["B", "C"]             # fill the two free slots
    assert all(o[2] == 500_000 for o in orders if o[0] == "buy")


def test_star_market_orders_carry_protective_price():
    quotes = {"688001.XSHG": q(50.0), "000001.XSHE": q(10.0), "600000.XSHG": q(8.0)}
    env, ctx, orders = make_env(list(quotes), quotes, {})
    env["trade"](ctx)
    styles = {o[1]: o[3] for o in orders if o[0] == "buy"}
    assert styles["688001.XSHG"].limit_price == pytest.approx(51.0)
    assert styles["000001.XSHE"].limit_price == pytest.approx(10.2)


def test_protective_price_capped_at_limit_up():
    quotes = {"A": Quote(last_price=10.0, high_limit=10.1, low_limit=9.0,
                         paused=False, is_st=False)}
    env, ctx, orders = make_env(["A"], quotes, {})
    env["trade"](ctx)
    assert orders[0][3].limit_price == pytest.approx(10.1)


def test_filters_paused_st_and_limit_up():
    quotes = {"P": q(paused=True), "S": q(st=True), "L": q(limit_up=True),
              "OK1": q(), "OK2": q()}
    env, ctx, orders = make_env(list(quotes), quotes, {})
    env["trade"](ctx)
    assert [o[1] for o in orders if o[0] == "buy"] == ["OK1", "OK2"]


def test_limit_up_holding_is_kept():
    quotes = {"L": q(limit_up=True), "B": q(), "C": q()}
    env, ctx, orders = make_env(["L", "B", "C"], quotes, {"L": 1})
    env["trade"](ctx)
    assert not [o for o in orders if o[0] == "sell"]


def test_rebalances_every_fifth_day_only():
    quotes = {s: q() for s in "ABC"}
    env, ctx, orders = make_env(list("ABC"), quotes, {})
    for _ in range(11):
        env["trade"](ctx)
        ctx.portfolio.positions.clear()   # pretend we hold nothing each day
    buy_days = len([o for o in orders if o[0] == "buy"]) // 3
    assert buy_days == 3                  # days 0, 5, 10
