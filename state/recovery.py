from __future__ import annotations

from state.enums import SystemEventType


class RecoveryService:
    def __init__(
        self,
        settings,
        order_query_service,
        balance_service,
        state_service,
        system_event_repository,
    ) -> None:
        self._settings = settings
        self._order_query_service = order_query_service
        self._balance_service = balance_service
        self._state_service = state_service
        self._system_event_repository = system_event_repository

    def run_startup_recovery(self, symbol: str) -> None:
        self._order_query_service.sync_exchange_open_orders(symbol)
        for order in self._state_service.get_open_orders(symbol):
            self._order_query_service.refresh_order(symbol, order["client_order_id"])
        self._balance_service.capture_snapshot(
            quote_asset=self._settings.quote_asset,
            base_asset=self._settings.base_asset,
        )
        self._system_event_repository.insert_event(
            level="INFO",
            event_type=SystemEventType.RECOVERY.value,
            message=f"startup recovery finished for {symbol}",
        )
