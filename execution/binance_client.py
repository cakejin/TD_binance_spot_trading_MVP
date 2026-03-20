from __future__ import annotations

from decimal import Decimal
from typing import Any

import ccxt


class BinanceSpotClient:
    def __init__(self, settings) -> None:
        options: dict[str, Any] = {
            "apiKey": settings.api_key,
            "secret": settings.api_secret,
            "enableRateLimit": True,
            "options": {"defaultType": "spot"},
        }
        self._exchange = ccxt.binance(options)
        if settings.base_url:
            self._exchange.urls["api"] = settings.base_url
        self._exchange.load_markets()

    def get_server_time(self) -> int:
        return int(self._exchange.fetch_time())

    def get_book_ticker(self, symbol: str) -> dict[str, Any]:
        ticker = self._exchange.fetch_ticker(symbol)
        timestamp = ticker["timestamp"] or self.get_server_time()
        return {
            "bid_price": Decimal(str(ticker["bid"])),
            "ask_price": Decimal(str(ticker["ask"])),
            "exchange_timestamp_ms": int(timestamp),
        }

    def get_market(self, symbol: str) -> dict[str, Any]:
        return self._exchange.market(symbol)

    def fetch_balance(self) -> dict[str, Any]:
        return self._exchange.fetch_balance()

    def create_limit_buy_order(
        self,
        symbol: str,
        amount: Decimal,
        price: Decimal,
        client_order_id: str,
    ) -> dict[str, Any]:
        return self._exchange.create_order(
            symbol=symbol,
            type="limit",
            side="buy",
            amount=float(amount),
            price=float(price),
            params={"newClientOrderId": client_order_id},
        )

    def create_market_buy_order(
        self,
        symbol: str,
        quote_order_qty: Decimal,
        client_order_id: str,
    ) -> dict[str, Any]:
        return self._exchange.create_order(
            symbol=symbol,
            type="market",
            side="buy",
            amount=None,
            price=None,
            params={
                "newClientOrderId": client_order_id,
                "quoteOrderQty": float(quote_order_qty),
            },
        )

    def cancel_order(self, order_id: str, symbol: str) -> dict[str, Any]:
        return self._exchange.cancel_order(id=order_id, symbol=symbol)

    def fetch_order(self, symbol: str, order_id: str | None = None) -> dict[str, Any]:
        if order_id is None:
            raise ValueError("order_id is required for fetch_order")
        return self._exchange.fetch_order(id=order_id, symbol=symbol)

    def fetch_open_orders(self, symbol: str) -> list[dict[str, Any]]:
        return self._exchange.fetch_open_orders(symbol=symbol)

    def parse_order(self, order: dict[str, Any], market: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._exchange.parse_order(order, market)
