from __future__ import annotations

from state.enums import OrderStatus


class OrderRepository:
    def __init__(self, connection_factory) -> None:
        self._connection_factory = connection_factory

    def create_order(
        self,
        *,
        symbol: str,
        client_order_id: str,
        side: str,
        order_type: str,
        intent_key: str,
        price: str,
        quantity: str,
        quote_quantity: str,
        ttl_seconds: int,
        status: str,
        exchange_order_id: str | None,
        exchange_status: str,
        transact_time_ms: int,
        filled_quantity: str,
        remaining_quantity: str,
        raw_payload: str,
        source: str,
        is_dry_run: bool,
    ) -> None:
        with self._connection_factory.connect() as connection:
            connection.execute(
                """
                INSERT INTO orders (
                    symbol, client_order_id, side, order_type, intent_key,
                    price, quantity, quote_quantity, ttl_seconds, status,
                    exchange_order_id, exchange_status, transact_time_ms,
                    filled_quantity, remaining_quantity, source, is_dry_run
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    symbol,
                    client_order_id,
                    side,
                    order_type,
                    intent_key,
                    price,
                    quantity,
                    quote_quantity,
                    ttl_seconds,
                    status,
                    exchange_order_id,
                    exchange_status,
                    transact_time_ms,
                    filled_quantity,
                    remaining_quantity,
                    source,
                    int(is_dry_run),
                ),
            )
            connection.execute(
                """
                INSERT INTO order_events (client_order_id, status, raw_payload)
                VALUES (?, ?, ?)
                """,
                (client_order_id, status, raw_payload),
            )

    def update_order_status(
        self,
        *,
        client_order_id: str,
        exchange_order_id: str,
        status: str,
        exchange_status: str,
        transact_time_ms: int,
        filled_quantity: str,
        remaining_quantity: str,
        raw_payload: str,
    ) -> None:
        with self._connection_factory.connect() as connection:
            connection.execute(
                """
                UPDATE orders
                SET exchange_order_id = ?, status = ?, exchange_status = ?,
                    transact_time_ms = ?, filled_quantity = ?, remaining_quantity = ?,
                    updated_at = strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now')
                WHERE client_order_id = ?
                """,
                (
                    exchange_order_id,
                    status,
                    exchange_status,
                    transact_time_ms,
                    filled_quantity,
                    remaining_quantity,
                    client_order_id,
                ),
            )
            connection.execute(
                """
                INSERT INTO order_events (client_order_id, exchange_order_id, status, raw_payload)
                VALUES (?, ?, ?, ?)
                """,
                (client_order_id, exchange_order_id, status, raw_payload),
            )

    def insert_fill_event(
        self,
        *,
        client_order_id: str,
        exchange_order_id: str,
        price: str,
        quantity: str,
        quote_quantity: str,
        fee: str,
        fee_asset: str,
        raw_payload: str,
    ) -> None:
        with self._connection_factory.connect() as connection:
            connection.execute(
                """
                INSERT INTO fill_events (
                    client_order_id, exchange_order_id, price, quantity,
                    quote_quantity, fee, fee_asset, raw_payload
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    client_order_id,
                    exchange_order_id,
                    price,
                    quantity,
                    quote_quantity,
                    fee,
                    fee_asset,
                    raw_payload,
                ),
            )

    def get_order_by_client_order_id(self, client_order_id: str) -> dict | None:
        with self._connection_factory.connect() as connection:
            row = connection.execute(
                "SELECT * FROM orders WHERE client_order_id = ?",
                (client_order_id,),
            ).fetchone()
            return dict(row) if row else None

    def get_open_orders(self, symbol: str) -> list[dict]:
        with self._connection_factory.connect() as connection:
            rows = connection.execute(
                """
                SELECT * FROM orders
                WHERE symbol = ? AND status IN (?, ?, ?)
                ORDER BY id ASC
                """,
                (symbol, OrderStatus.NEW.value, OrderStatus.ACK.value, OrderStatus.PARTIAL.value),
            ).fetchall()
            return [dict(row) for row in rows]

    def has_live_order_for_symbol(self, symbol: str) -> bool:
        return bool(self.get_open_orders(symbol))

    def has_filled_buy(self, symbol: str) -> bool:
        with self._connection_factory.connect() as connection:
            row = connection.execute(
                """
                SELECT 1
                FROM orders
                WHERE symbol = ? AND side = 'buy' AND status = ?
                LIMIT 1
                """,
                (symbol, OrderStatus.FILLED.value),
            ).fetchone()
            return row is not None

    def has_order_for_intent_key(self, intent_key: str) -> bool:
        with self._connection_factory.connect() as connection:
            row = connection.execute(
                """
                SELECT 1
                FROM orders
                WHERE intent_key = ? AND status NOT IN (?, ?, ?)
                LIMIT 1
                """,
                (
                    intent_key,
                    OrderStatus.CANCELED.value,
                    OrderStatus.REJECTED.value,
                    OrderStatus.EXPIRED.value,
                ),
            ).fetchone()
            return row is not None


class BalanceRepository:
    def __init__(self, connection_factory) -> None:
        self._connection_factory = connection_factory

    def insert_snapshot(
        self,
        *,
        base_asset: str,
        base_free: str,
        base_used: str,
        quote_asset: str,
        quote_free: str,
        quote_used: str,
    ) -> None:
        with self._connection_factory.connect() as connection:
            connection.execute(
                """
                INSERT INTO balance_snapshots (
                    base_asset, base_free, base_used, quote_asset, quote_free, quote_used
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (base_asset, base_free, base_used, quote_asset, quote_free, quote_used),
            )


class SystemEventRepository:
    def __init__(self, connection_factory) -> None:
        self._connection_factory = connection_factory

    def insert_event(self, *, level: str, event_type: str, message: str) -> None:
        with self._connection_factory.connect() as connection:
            connection.execute(
                """
                INSERT INTO system_events (level, event_type, message)
                VALUES (?, ?, ?)
                """,
                (level, event_type, message),
            )
