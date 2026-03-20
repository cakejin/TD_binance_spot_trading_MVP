from __future__ import annotations

from decimal import Decimal


class BalanceService:
    def __init__(self, client, balance_repository) -> None:
        self._client = client
        self._balance_repository = balance_repository

    def has_sufficient_quote_balance(self, quote_asset: str, required_amount: Decimal) -> bool:
        balance = self._client.fetch_balance()
        free_balance = Decimal(str(balance[quote_asset]["free"]))
        return free_balance >= required_amount

    def capture_snapshot(self, quote_asset: str, base_asset: str) -> None:
        balance = self._client.fetch_balance()
        self._balance_repository.insert_snapshot(
            base_asset=base_asset,
            base_free=str(balance[base_asset]["free"]),
            base_used=str(balance[base_asset]["used"]),
            quote_asset=quote_asset,
            quote_free=str(balance[quote_asset]["free"]),
            quote_used=str(balance[quote_asset]["used"]),
        )
