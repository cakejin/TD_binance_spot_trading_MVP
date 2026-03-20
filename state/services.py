from __future__ import annotations


class TradingStateService:
    def __init__(self, order_repository, balance_repository) -> None:
        self._order_repository = order_repository
        self._balance_repository = balance_repository

    def get_open_orders(self, symbol: str) -> list[dict]:
        return self._order_repository.get_open_orders(symbol)

    def has_filled_buy(self, symbol: str) -> bool:
        return self._order_repository.has_filled_buy(symbol)
