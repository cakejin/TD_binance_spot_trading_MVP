from __future__ import annotations

import os
from dataclasses import dataclass
from decimal import Decimal

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    api_key: str
    api_secret: str
    base_url: str | None
    symbol: str
    quote_asset: str
    base_asset: str
    quote_order_qty: Decimal
    db_path: str
    poll_interval_sec: float
    order_ttl_sec: int
    max_consecutive_failures: int
    max_data_staleness_sec: int
    max_open_orders: int
    min_spread_bps: Decimal
    dry_run: bool


def _get_bool(name: str, default: str) -> bool:
    value = os.getenv(name, default).strip().lower()
    return value in {"1", "true", "yes", "on"}


def load_settings() -> Settings:
    load_dotenv()
    return Settings(
        api_key=os.getenv("BINANCE_API_KEY", ""),
        api_secret=os.getenv("BINANCE_API_SECRET", ""),
        base_url=os.getenv("BINANCE_BASE_URL") or None,
        symbol=os.getenv("TRADING_SYMBOL", "BTCUSDT"),
        quote_asset=os.getenv("QUOTE_ASSET", "USDT"),
        base_asset=os.getenv("BASE_ASSET", "BTC"),
        quote_order_qty=Decimal(os.getenv("QUOTE_ORDER_QTY", "12")),
        db_path=os.getenv("DB_PATH", "state_store.sqlite3"),
        poll_interval_sec=float(os.getenv("POLL_INTERVAL_SEC", "1.0")),
        order_ttl_sec=int(os.getenv("ORDER_TTL_SEC", "3")),
        max_consecutive_failures=int(os.getenv("MAX_CONSECUTIVE_FAILURES", "3")),
        max_data_staleness_sec=int(os.getenv("MAX_DATA_STALENESS_SEC", "5")),
        max_open_orders=int(os.getenv("MAX_OPEN_ORDERS", "1")),
        min_spread_bps=Decimal(os.getenv("MIN_SPREAD_BPS", "0.5")),
        dry_run=_get_bool("DRY_RUN", "true"),
    )
