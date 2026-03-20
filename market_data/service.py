from __future__ import annotations

from market_data.models import MarketSnapshot, utc_now


class PollingMarketDataProvider:
    def __init__(self, client) -> None:
        self._client = client

    def get_snapshot(self, symbol: str) -> MarketSnapshot:
        payload = self._client.get_book_ticker(symbol)
        return MarketSnapshot(
            symbol=symbol,
            bid_price=payload["bid_price"],
            ask_price=payload["ask_price"],
            exchange_timestamp_ms=payload["exchange_timestamp_ms"],
            observed_at=utc_now(),
        )
