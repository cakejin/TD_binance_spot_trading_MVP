from __future__ import annotations

from strategy.models import OrderIntent


class BuyOnceStrategy:
    def __init__(self, settings) -> None:
        self._settings = settings

    def decide(self, snapshot, has_open_order: bool, has_filled_buy: bool, balance_ok: bool):
        if has_open_order or has_filled_buy or not balance_ok:
            return None
        if snapshot.spread_bps < self._settings.min_spread_bps:
            return None
        return OrderIntent(
            symbol=self._settings.symbol,
            side="buy",
            order_type="market",
            quote_order_qty=self._settings.quote_order_qty,
            ttl_seconds=self._settings.order_ttl_sec,
            intent_key=f"{self._settings.symbol}:buy_once",
            reason=f"spread {snapshot.spread_bps} bps >= threshold",
        )
