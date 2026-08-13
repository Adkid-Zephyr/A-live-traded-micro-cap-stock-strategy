"""JoinQuant micro-cap strategy.

Paste this module into the JoinQuant strategy editor. JoinQuant supplies the
market-data and order APIs referenced below at runtime.
"""
# ruff: noqa: F821  # JoinQuant injects its strategy APIs into the runtime.

from datetime import timedelta


def should_rebalance(trading_day_count, refresh_rate):
    """Return True on day zero and every ``refresh_rate`` trading days."""
    if refresh_rate <= 0:
        raise ValueError("refresh_rate must be positive")
    return trading_day_count % refresh_rate == 0


def initialize(context):
    set_benchmark("000300.XSHG")
    set_option("use_real_price", True)
    set_option("order_volume_ratio", 1)
    set_order_cost(
        OrderCost(
            open_tax=0,
            close_tax=0.001,
            open_commission=0.0003,
            close_commission=0.0003,
            close_today_commission=0,
            min_commission=5,
        ),
        type="stock",
    )
    g.stock_num = 3
    g.trading_day_count = 0
    g.refresh_rate = 5
    g.minimum_listing_days = 375
    run_daily(rebalance, time="09:35", reference_security="000300.XSHG")


def select_stocks(context):
    query_object = (
        query(valuation.code, valuation.market_cap)
        .filter(valuation.market_cap.between(20, 30))
        .order_by(valuation.market_cap.asc())
    )
    candidates = list(get_fundamentals(query_object)["code"])
    candidates = filter_tradeable_stocks(context, candidates)
    return candidates[: g.stock_num]


def filter_tradeable_stocks(context, stock_list):
    current_data = get_current_data()
    cutoff = context.previous_date - timedelta(days=g.minimum_listing_days)
    result = []
    for stock in stock_list:
        snapshot = current_data[stock]
        security_info = get_security_info(stock)
        if snapshot.paused or snapshot.is_st or "退" in snapshot.name:
            continue
        if security_info.start_date > cutoff:
            continue
        if snapshot.last_price >= snapshot.high_limit or snapshot.last_price <= snapshot.low_limit:
            continue
        result.append(stock)
    return result


def rebalance(context):
    if not should_rebalance(g.trading_day_count, g.refresh_rate):
        g.trading_day_count += 1
        return

    targets = select_stocks(context)
    if not targets:
        log.warning("No tradeable stocks matched the selection rules; existing positions are unchanged.")
        g.trading_day_count += 1
        return

    target_set = set(targets)
    for stock in list(context.portfolio.positions):
        if stock not in target_set:
            order_target_value(stock, 0)

    target_value = context.portfolio.total_value / len(targets)
    for stock in targets:
        order_target_value(stock, target_value)

    log.info("Rebalanced to %s with target value %.2f", targets, target_value)
    g.trading_day_count += 1
