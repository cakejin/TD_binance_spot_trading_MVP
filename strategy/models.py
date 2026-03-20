from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class OrderIntent:
    symbol: str
    side: str
    order_type: str
    quote_order_qty: Decimal
    ttl_seconds: int
    intent_key: str
    reason: str
