from __future__ import annotations

from decimal import Decimal, ROUND_DOWN


def _to_decimal(value, default: str = "0") -> Decimal:
    if value in (None, "", 0):
        return Decimal(default)
    return Decimal(str(value))


def quantize_amount(amount: Decimal, step_size: Decimal) -> Decimal:
    if step_size <= 0:
        return amount
    steps = (amount / step_size).to_integral_value(rounding=ROUND_DOWN)
    return steps * step_size


def quantize_price(price: Decimal, tick_size: Decimal) -> Decimal:
    if tick_size <= 0:
        return price
    ticks = (price / tick_size).to_integral_value(rounding=ROUND_DOWN)
    return ticks * tick_size


def passes_min_notional(price: Decimal, amount: Decimal, min_notional: Decimal) -> bool:
    return price * amount >= min_notional


def parse_symbol_rules(market: dict) -> dict[str, Decimal | bool]:
    info = market.get("info") or {}
    filters = info.get("filters") or []
    tick_size = Decimal("0")
    step_size = Decimal("0")
    min_qty = Decimal("0")
    min_notional = Decimal("0")
    max_num_orders = Decimal("0")

    for item in filters:
        filter_type = item.get("filterType")
        if filter_type == "PRICE_FILTER":
            tick_size = _to_decimal(item.get("tickSize"))
        elif filter_type == "LOT_SIZE":
            step_size = _to_decimal(item.get("stepSize"))
            min_qty = _to_decimal(item.get("minQty"))
        elif filter_type in {"MIN_NOTIONAL", "NOTIONAL"}:
            min_notional = _to_decimal(item.get("minNotional") or item.get("minNotional"))
        elif filter_type == "MAX_NUM_ORDERS":
            max_num_orders = _to_decimal(item.get("maxNumOrders"))

    if step_size <= 0:
        precision = (market.get("precision") or {}).get("amount")
        if precision is not None:
            step_size = Decimal("1") / (Decimal("10") ** int(precision))
    if tick_size <= 0:
        precision = (market.get("precision") or {}).get("price")
        if precision is not None:
            tick_size = Decimal("1") / (Decimal("10") ** int(precision))
    if min_notional <= 0:
        min_cost = ((market.get("limits") or {}).get("cost") or {}).get("min")
        min_notional = _to_decimal(min_cost, "10")

    return {
        "tick_size": tick_size,
        "step_size": step_size,
        "min_qty": min_qty,
        "min_notional": min_notional,
        "max_num_orders": max_num_orders,
        "market_active": bool(market.get("active", True)),
    }
