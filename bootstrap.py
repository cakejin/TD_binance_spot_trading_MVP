from __future__ import annotations

from dataclasses import dataclass

from config import Settings, load_settings
from db.repositories import BalanceRepository, OrderRepository, SystemEventRepository
from db.schema import initialize_database
from db.sqlite import SqliteConnectionFactory
from execution.balance_service import BalanceService
from execution.binance_client import BinanceSpotClient
from execution.order_query_service import OrderQueryService
from execution.order_service import OrderService
from market_data.service import PollingMarketDataProvider
from market_data.validator import MarketDataValidator
from state.kill_switch import KillSwitch
from state.order_state_machine import OrderStateMachine
from state.recovery import RecoveryService
from state.services import TradingStateService
from strategy.buy_once_strategy import BuyOnceStrategy
from util.logging import configure_logging


@dataclass
class AppContainer:
    settings: Settings
    market_data_provider: PollingMarketDataProvider
    market_data_validator: MarketDataValidator
    order_service: OrderService
    order_query_service: OrderQueryService
    balance_service: BalanceService
    strategy: BuyOnceStrategy
    recovery_service: RecoveryService
    state_service: TradingStateService
    kill_switch: KillSwitch


def build_app() -> AppContainer:
    settings = load_settings()
    configure_logging()

    connection_factory = SqliteConnectionFactory(settings.db_path)
    initialize_database(connection_factory)

    order_repository = OrderRepository(connection_factory)
    balance_repository = BalanceRepository(connection_factory)
    system_event_repository = SystemEventRepository(connection_factory)

    client = BinanceSpotClient(settings)
    state_machine = OrderStateMachine()
    kill_switch = KillSwitch(system_event_repository)
    kill_switch.configure(settings.max_consecutive_failures)

    market_data_provider = PollingMarketDataProvider(client=client)
    market_data_validator = MarketDataValidator(
        max_staleness_sec=settings.max_data_staleness_sec,
        system_event_repository=system_event_repository,
    )
    order_query_service = OrderQueryService(
        client=client,
        order_repository=order_repository,
        state_machine=state_machine,
    )
    balance_service = BalanceService(
        client=client,
        balance_repository=balance_repository,
    )
    order_service = OrderService(
        settings=settings,
        client=client,
        order_repository=order_repository,
        state_machine=state_machine,
    )
    strategy = BuyOnceStrategy(settings=settings)
    state_service = TradingStateService(
        order_repository=order_repository,
        balance_repository=balance_repository,
    )
    recovery_service = RecoveryService(
        settings=settings,
        order_query_service=order_query_service,
        balance_service=balance_service,
        state_service=state_service,
        system_event_repository=system_event_repository,
    )
    return AppContainer(
        settings=settings,
        market_data_provider=market_data_provider,
        market_data_validator=market_data_validator,
        order_service=order_service,
        order_query_service=order_query_service,
        balance_service=balance_service,
        strategy=strategy,
        recovery_service=recovery_service,
        state_service=state_service,
        kill_switch=kill_switch,
    )
