from __future__ import annotations


def initialize_database(connection_factory) -> None:
    statements = [
        """
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            client_order_id TEXT NOT NULL UNIQUE,
            exchange_order_id TEXT,
            side TEXT NOT NULL,
            order_type TEXT NOT NULL,
            intent_key TEXT NOT NULL,
            price TEXT NOT NULL,
            quantity TEXT NOT NULL,
            quote_quantity TEXT NOT NULL,
            ttl_seconds INTEGER NOT NULL,
            status TEXT NOT NULL,
            exchange_status TEXT,
            transact_time_ms INTEGER,
            filled_quantity TEXT,
            remaining_quantity TEXT,
            source TEXT NOT NULL DEFAULT 'strategy',
            is_dry_run INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now')),
            updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now'))
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS order_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_order_id TEXT NOT NULL,
            exchange_order_id TEXT,
            status TEXT NOT NULL,
            raw_payload TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now'))
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS fill_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_order_id TEXT NOT NULL,
            exchange_order_id TEXT NOT NULL,
            price TEXT NOT NULL,
            quantity TEXT NOT NULL,
            quote_quantity TEXT NOT NULL,
            fee TEXT,
            fee_asset TEXT,
            raw_payload TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now'))
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS balance_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            base_asset TEXT NOT NULL,
            base_free TEXT NOT NULL,
            base_used TEXT NOT NULL,
            quote_asset TEXT NOT NULL,
            quote_free TEXT NOT NULL,
            quote_used TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now'))
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS system_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            level TEXT NOT NULL,
            event_type TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now'))
        )
        """,
    ]
    with connection_factory.connect() as connection:
        cursor = connection.cursor()
        for statement in statements:
            cursor.execute(statement)
