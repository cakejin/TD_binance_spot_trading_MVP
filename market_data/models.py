from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal


@dataclass(frozen=True)
class MarketSnapshot:
    symbol: str
    bid_price: Decimal
    ask_price: Decimal
    exchange_timestamp_ms: int
    observed_at: datetime

    @property
    def spread_bps(self) -> Decimal:
        if self.bid_price <= 0:
            return Decimal("0")
        return ((self.ask_price - self.bid_price) / self.bid_price) * Decimal("10000")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)
