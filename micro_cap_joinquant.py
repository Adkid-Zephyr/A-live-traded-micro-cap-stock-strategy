# Micro-cap rotation strategy for the JoinQuant (聚宽) platform.
# Paste this file into a JoinQuant strategy to backtest or paper-trade it.
#
# Every `refresh_rate` trading days: rank all A-shares with a market cap
# between `cap_min` and `cap_max` (unit: 100 million CNY, i.e. 亿元) from
# smallest to largest, drop suspended / ST / limit-up names, and hold the
# smallest `stocknum` of them in equal weight.
#
# Changes from the first version (see README "Changelog"):
#   1. Orders carry a protective price, which STAR Market (688xxx) market
#      orders require; without it 12 of 37 logged rebalances left a third
#      of the capital in cash.
#   2. Only holdings that drop out of the target list are sold, so a stock
#      that is still selected is no longer sold and bought back the same day.
#   3. Stocks already at the daily limit-up are skipped (they cannot be bought).

def initialize(context):
    set_benchmark('000300.XSHG')
    set_option('use_real_price', True)
    set_option('order_volume_ratio', 1)
    set_order_cost(OrderCost(open_tax=0, close_tax=0.001,
                             open_commission=0.0003, close_commission=0.0003,
                             close_today_commission=0, min_commission=5),
                   type='stock')
    g.stocknum = 3          # number of holdings
    g.refresh_rate = 5      # rebalance every N trading days
    g.cap_min = 20          # market-cap band, 亿元
    g.cap_max = 30
    g.protect_pct = 0.02    # protective price offset for market orders
    g.days = 0
    run_daily(trade, 'every_bar')


def check_stocks(context):
    q = query(valuation.code, valuation.market_cap) \
        .filter(valuation.market_cap.between(g.cap_min, g.cap_max)) \
        .order_by(valuation.market_cap.asc())
    buylist = list(get_fundamentals(q)['code'])
    buylist = filter_paused_stock(buylist)
    buylist = filter_st_stock(buylist)
    buylist = filter_limit_up_stock(context, buylist)
    return buylist[:g.stocknum]


def market_style(stock, side):
    """Market order with a protective price inside the daily limits.

    STAR Market (688xxx) rejects market orders without one; for other boards
    the protective price is harmless.
    """
    d = get_current_data()[stock]
    if side == 'buy':
        price = min(d.last_price * (1 + g.protect_pct), d.high_limit)
    else:
        price = max(d.last_price * (1 - g.protect_pct), d.low_limit)
    return MarketOrderStyle(round(price, 2))


def trade(context):
    if g.days % g.refresh_rate != 0:
        g.days += 1
        return

    target = check_stocks(context)

    # 1. sell holdings that are no longer targets
    for stock in list(context.portfolio.positions.keys()):
        if stock not in target:
            order_target_value(stock, 0, style=market_style(stock, 'sell'))

    # 2. buy targets we do not hold yet, splitting cash equally
    held = set(context.portfolio.positions.keys())
    free_slots = g.stocknum - len(held)
    to_buy = [s for s in target if s not in held][:max(free_slots, 0)]
    if to_buy:
        cash_each = context.portfolio.available_cash / len(to_buy)
        for stock in to_buy:
            order_value(stock, cash_each, style=market_style(stock, 'buy'))

    g.days = 1


def filter_paused_stock(stock_list):
    current_data = get_current_data()
    return [s for s in stock_list if not current_data[s].paused]


def filter_st_stock(stock_list):
    current_data = get_current_data()
    return [s for s in stock_list if not current_data[s].is_st]


def filter_limit_up_stock(context, stock_list):
    """Drop limit-up names we would have to buy; keep ones we already hold."""
    current_data = get_current_data()
    held = context.portfolio.positions
    return [s for s in stock_list
            if s in held or current_data[s].last_price < current_data[s].high_limit]
