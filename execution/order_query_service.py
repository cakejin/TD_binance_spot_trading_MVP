from __future__ import annotations

from state.enums import OrderStatus


class OrderQueryService:
    def __init__(self, client, order_repository, state_machine) -> None:
        self._client = client
        self._order_repository = order_repository
        self._state_machine = state_machine

    def refresh_order(self, symbol: str, client_order_id: str) -> dict:
        order = self._order_repository.get_order_by_client_order_id(client_order_id)
        exchange_order_id = None if order is None else order.get("exchange_order_id")
        has_real_exchange_order_id = bool(exchange_order_id) and str(exchange_order_id).isdigit()
        if order is None or not has_real_exchange_order_id:
            return {}

        payload = self._client.fetch_order(symbol=symbol, order_id=str(exchange_order_id))
        normalized_status = self._state_machine.normalize(payload["status"])
        next_status = self._state_machine.transition(order["status"], normalized_status)
        filled_quantity = str(payload.get("filled") or "")
        remaining_quantity = str(payload.get("remaining") or "")
        self._order_repository.update_order_status(
            client_order_id=client_order_id,
            exchange_order_id=str(payload["id"]),
            status=next_status,
            exchange_status=str(payload.get("status")),
            transact_time_ms=int(payload.get("timestamp") or 0),
            filled_quantity=filled_quantity,
            remaining_quantity=remaining_quantity,
            raw_payload=str(payload),
        )
        if next_status in {OrderStatus.PARTIAL.value, OrderStatus.FILLED.value}:
            for fill in payload.get("trades", []) or []:
                self._order_repository.insert_fill_event(
                    client_order_id=client_order_id,
                    exchange_order_id=str(payload["id"]),
                    price=str(fill.get("price", "")),
                    quantity=str(fill.get("amount", "")),
                    quote_quantity=str(fill.get("cost", "")),
                    fee=str((fill.get("fee") or {}).get("cost", "")),
                    fee_asset=str((fill.get("fee") or {}).get("currency", "")),
                    raw_payload=str(fill),
                )
        return payload

    def sync_exchange_open_orders(self, symbol: str) -> list[dict]:
        payloads = self._client.fetch_open_orders(symbol=symbol)
        synced: list[dict] = []
        for payload in payloads:
            normalized = self._client.parse_order(payload)
            client_order_id = normalized.get("clientOrderId") or f"recovered-{normalized['id']}"
            current = self._order_repository.get_order_by_client_order_id(client_order_id)
            status = self._state_machine.normalize(normalized.get("status"))
            if current is None:
                self._order_repository.create_order(
                    symbol=symbol,
                    client_order_id=client_order_id,
                    side=str(normalized.get("side") or "buy"),
                    order_type=str(normalized.get("type") or "limit"),
                    intent_key=f"recovered:{symbol}:{client_order_id}",
                    price=str(normalized.get("price") or ""),
                    quantity=str(normalized.get("amount") or ""),
                    quote_quantity=str(normalized.get("cost") or ""),
                    ttl_seconds=0,
                    status=status,
                    exchange_order_id=str(normalized["id"]),
                    exchange_status=str(normalized.get("status") or ""),
                    transact_time_ms=int(normalized.get("timestamp") or 0),
                    filled_quantity=str(normalized.get("filled") or ""),
                    remaining_quantity=str(normalized.get("remaining") or ""),
                    raw_payload=str(normalized),
                    source="recovery",
                    is_dry_run=False,
                )
            else:
                next_status = self._state_machine.transition(current["status"], status)
                self._order_repository.update_order_status(
                    client_order_id=client_order_id,
                    exchange_order_id=str(normalized["id"]),
                    status=next_status,
                    exchange_status=str(normalized.get("status") or ""),
                    transact_time_ms=int(normalized.get("timestamp") or 0),
                    filled_quantity=str(normalized.get("filled") or ""),
                    remaining_quantity=str(normalized.get("remaining") or ""),
                    raw_payload=str(normalized),
                )
            synced.append(normalized)
        return synced
