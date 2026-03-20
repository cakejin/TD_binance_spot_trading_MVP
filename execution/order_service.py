from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from execution.filters import parse_symbol_rules, passes_min_notional, quantize_amount, quantize_price
from execution.idempotency import ClientOrderIdProvider
from state.enums import OrderStatus
from util.exceptions import DuplicateOrderError, RiskCheckError


class OrderService:
    def __init__(self, settings, client, order_repository, state_machine) -> None:
        self._settings = settings
        self._client = client
        self._order_repository = order_repository
        self._state_machine = state_machine
        self._client_order_id_provider = ClientOrderIdProvider()

    def get_server_time(self) -> int:
        return self._client.get_server_time()

    def _insert_fill_events_from_payload(self, client_order_id: str, payload: dict) -> None:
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

    def submit_limit_buy(self, intent, best_bid: Decimal) -> dict:
        if self._order_repository.has_live_order_for_symbol(intent.symbol):
            raise DuplicateOrderError(f"live order exists for {intent.symbol}")

        market = self._client.get_market(intent.symbol)
        rules = parse_symbol_rules(market)
        if not rules["market_active"]:
            raise RiskCheckError("market is not active")
        if self._settings.max_open_orders <= len(self._order_repository.get_open_orders(intent.symbol)):
            raise RiskCheckError("max open orders reached")

        raw_amount = intent.quote_order_qty / best_bid
        amount = quantize_amount(raw_amount, rules["step_size"])
        price = quantize_price(best_bid, rules["tick_size"])

        if intent.order_type == "market":
            if intent.quote_order_qty < rules["min_notional"]:
                raise RiskCheckError("market order does not pass min notional")
        else:
            if amount <= 0:
                raise RiskCheckError("rounded amount is zero")
            if rules["min_qty"] > 0 and amount < rules["min_qty"]:
                raise RiskCheckError("order quantity does not pass min qty")
            if not passes_min_notional(price, amount, rules["min_notional"]):
                raise RiskCheckError("order does not pass min notional")

        client_order_id = self._client_order_id_provider.build_limit_buy_once(intent.symbol, intent.intent_key)
        existing_order = self._order_repository.get_order_by_client_order_id(client_order_id)
        if existing_order is not None:
            return {
                "clientOrderId": client_order_id,
                "status": existing_order["status"],
                "skipped": True,
                "reason": "existing intent already recorded",
            }

        if self._order_repository.has_order_for_intent_key(intent.intent_key):
            return {
                "clientOrderId": client_order_id,
                "status": "SKIPPED",
                "skipped": True,
                "reason": "intent already used",
            }

        self._order_repository.create_order(
            symbol=intent.symbol,
            client_order_id=client_order_id,
            side="buy",
            order_type=intent.order_type,
            intent_key=intent.intent_key,
            price=str(price if intent.order_type == "limit" else best_bid),
            quantity=str(amount),
            quote_quantity=str(intent.quote_order_qty),
            ttl_seconds=intent.ttl_seconds,
            status=OrderStatus.NEW.value,
            exchange_order_id=None,
            exchange_status="NEW",
            transact_time_ms=0,
            filled_quantity="0",
            remaining_quantity=str(amount),
            raw_payload="{'event':'pre_trade_validated'}",
            source="strategy",
            is_dry_run=self._settings.dry_run,
        )

        if self._settings.dry_run:
            self._order_repository.update_order_status(
                client_order_id=client_order_id,
                exchange_order_id="DRYRUN",
                status=OrderStatus.ACK.value,
                exchange_status="DRY_RUN_ACK",
                transact_time_ms=0,
                filled_quantity="0",
                remaining_quantity=str(amount),
                raw_payload="{'dry_run': true}",
            )
            return {"clientOrderId": client_order_id, "status": "ACK", "dry_run": True}

        if intent.order_type == "market":
            payload = self._client.create_market_buy_order(
                symbol=intent.symbol,
                quote_order_qty=intent.quote_order_qty,
                client_order_id=client_order_id,
            )
        else:
            payload = self._client.create_limit_buy_order(
                symbol=intent.symbol,
                amount=amount,
                price=price,
                client_order_id=client_order_id,
            )
        normalized_status = self._state_machine.normalize(payload["status"])
        next_status = self._state_machine.transition(OrderStatus.NEW.value, normalized_status)
        self._order_repository.update_order_status(
            client_order_id=client_order_id,
            exchange_order_id=str(payload["id"]),
            status=next_status,
            exchange_status=str(payload.get("status") or ""),
            transact_time_ms=int(payload.get("timestamp") or 0),
            filled_quantity=str(payload.get("filled") or "0"),
            remaining_quantity=str(payload.get("remaining") or amount),
            raw_payload=str(payload),
        )
        if next_status in {OrderStatus.PARTIAL.value, OrderStatus.FILLED.value}:
            self._insert_fill_events_from_payload(client_order_id, payload)
        return payload

    def cancel_expired_order(self, symbol: str, client_order_id: str, ttl_seconds: int) -> dict:
        order = self._order_repository.get_order_by_client_order_id(client_order_id)
        if order is None or order["status"] in {
            OrderStatus.FILLED.value,
            OrderStatus.CANCELED.value,
            OrderStatus.REJECTED.value,
            OrderStatus.EXPIRED.value,
        }:
            return {}

        created_at = datetime.fromisoformat(order["created_at"])
        age = datetime.now(timezone.utc) - created_at
        if age.total_seconds() < ttl_seconds:
            return {}

        exchange_order_id = order.get("exchange_order_id")
        has_real_exchange_order_id = bool(exchange_order_id) and str(exchange_order_id).isdigit()

        if exchange_order_id == "DRYRUN":
            self._order_repository.update_order_status(
                client_order_id=client_order_id,
                exchange_order_id=str(exchange_order_id),
                status=OrderStatus.CANCELED.value,
                exchange_status="DRY_RUN_CANCELED",
                transact_time_ms=0,
                filled_quantity=str(order.get("filled_quantity") or "0"),
                remaining_quantity=str(order.get("remaining_quantity") or "0"),
                raw_payload="{'dry_run_cancel': true}",
            )
            return {"clientOrderId": client_order_id, "status": "CANCELED", "dry_run": True}

        if not has_real_exchange_order_id:
            self._order_repository.update_order_status(
                client_order_id=client_order_id,
                exchange_order_id=str(exchange_order_id or ""),
                status=OrderStatus.CANCELED.value,
                exchange_status="LOCAL_ONLY_CANCELED",
                transact_time_ms=0,
                filled_quantity=str(order.get("filled_quantity") or "0"),
                remaining_quantity=str(order.get("remaining_quantity") or "0"),
                raw_payload="{'local_cancel': true, 'reason': 'missing_exchange_order_id'}",
            )
            return {
                "clientOrderId": client_order_id,
                "status": "CANCELED",
                "skipped": True,
                "reason": "missing exchange_order_id; canceled locally",
            }

        if has_real_exchange_order_id:
            refreshed = self._client.fetch_order(symbol=symbol, order_id=str(exchange_order_id))
            refreshed_status = self._state_machine.normalize(refreshed["status"])
            next_status = self._state_machine.transition(order["status"], refreshed_status)
            self._order_repository.update_order_status(
                client_order_id=client_order_id,
                exchange_order_id=str(refreshed["id"]),
                status=next_status,
                exchange_status=str(refreshed.get("status") or ""),
                transact_time_ms=int(refreshed.get("timestamp") or 0),
                filled_quantity=str(refreshed.get("filled") or ""),
                remaining_quantity=str(refreshed.get("remaining") or ""),
                raw_payload=str(refreshed),
            )
            if next_status in {
                OrderStatus.FILLED.value,
                OrderStatus.CANCELED.value,
                OrderStatus.REJECTED.value,
                OrderStatus.EXPIRED.value,
            }:
                return refreshed

        payload = self._client.cancel_order(order_id=str(exchange_order_id), symbol=symbol)
        normalized_status = self._state_machine.normalize(payload["status"])
        next_status = self._state_machine.transition(order["status"], normalized_status)
        self._order_repository.update_order_status(
            client_order_id=client_order_id,
            exchange_order_id=str(payload["id"]),
            status=next_status,
            exchange_status=str(payload.get("status") or ""),
            transact_time_ms=int(payload.get("timestamp") or 0),
            filled_quantity=str(payload.get("filled") or ""),
            remaining_quantity=str(payload.get("remaining") or ""),
            raw_payload=str(payload),
        )
        return payload
