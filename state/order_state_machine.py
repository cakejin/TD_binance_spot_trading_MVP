from __future__ import annotations

from state.enums import OrderStatus


class OrderStateMachine:
    _allowed = {
        None: {OrderStatus.NEW.value, OrderStatus.ACK.value},
        OrderStatus.NEW.value: {
            OrderStatus.ACK.value,
            OrderStatus.FILLED.value,
            OrderStatus.PARTIAL.value,
            OrderStatus.CANCELED.value,
            OrderStatus.REJECTED.value,
            OrderStatus.EXPIRED.value,
        },
        OrderStatus.ACK.value: {
            OrderStatus.PARTIAL.value,
            OrderStatus.FILLED.value,
            OrderStatus.CANCELED.value,
            OrderStatus.REJECTED.value,
            OrderStatus.EXPIRED.value,
        },
        OrderStatus.PARTIAL.value: {
            OrderStatus.PARTIAL.value,
            OrderStatus.FILLED.value,
            OrderStatus.CANCELED.value,
            OrderStatus.EXPIRED.value,
        },
        OrderStatus.FILLED.value: set(),
        OrderStatus.CANCELED.value: set(),
        OrderStatus.REJECTED.value: set(),
        OrderStatus.EXPIRED.value: set(),
    }

    def transition(self, current: str | None, incoming: str) -> str:
        if incoming not in self._allowed.get(current, set()):
            if current == incoming:
                return incoming
            raise ValueError(f"invalid transition: {current} -> {incoming}")
        return incoming

    def normalize(self, exchange_status: str | None) -> str:
        mapping = {
            "open": OrderStatus.ACK.value,
            "closed": OrderStatus.FILLED.value,
            "canceled": OrderStatus.CANCELED.value,
            "expired": OrderStatus.EXPIRED.value,
            "rejected": OrderStatus.REJECTED.value,
            None: OrderStatus.NEW.value,
        }
        key = str(exchange_status).lower() if exchange_status is not None else None
        return mapping.get(key, OrderStatus.PARTIAL.value)
