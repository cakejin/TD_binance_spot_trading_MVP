from __future__ import annotations

from market_data.models import MarketSnapshot
from state.enums import SystemEventType


class MarketDataValidator:
    def __init__(self, max_staleness_sec: int, system_event_repository) -> None:
        self._max_staleness_sec = max_staleness_sec
        self._system_event_repository = system_event_repository

    def validate(self, snapshot: MarketSnapshot, server_time_ms: int) -> None:
        staleness_ms = abs(server_time_ms - snapshot.exchange_timestamp_ms)
        if staleness_ms > self._max_staleness_sec * 1000:
            self._system_event_repository.insert_event(
                level="ERROR",
                event_type=SystemEventType.STALE_MARKET_DATA.value,
                message=f"market data stale by {staleness_ms} ms",
            )
            raise ValueError(f"stale market data: {staleness_ms} ms")

        if snapshot.ask_price <= 0 or snapshot.bid_price <= 0 or snapshot.ask_price < snapshot.bid_price:
            self._system_event_repository.insert_event(
                level="ERROR",
                event_type=SystemEventType.INVALID_MARKET_DATA.value,
                message="invalid bid/ask relationship",
            )
            raise ValueError("invalid bid/ask")
