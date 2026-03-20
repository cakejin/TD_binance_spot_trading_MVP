from __future__ import annotations

import argparse
import logging
import time

from bootstrap import build_app
from state.enums import SystemEventType


logger = logging.getLogger(__name__)


def execute_cycle(app) -> None:
    settings = app.settings

    snapshot = app.market_data_provider.get_snapshot(settings.symbol)
    server_time_ms = app.order_service.get_server_time()
    app.market_data_validator.validate(snapshot, server_time_ms)

    open_orders = app.state_service.get_open_orders(settings.symbol)
    has_open_order = bool(open_orders)
    has_filled_buy = app.state_service.has_filled_buy(settings.symbol)
    balance_ok = app.balance_service.has_sufficient_quote_balance(
        settings.quote_asset,
        settings.quote_order_qty,
    )

    logger.info(
        "cycle state symbol=%s bid=%s ask=%s spread_bps=%s has_open_order=%s has_filled_buy=%s balance_ok=%s",
        settings.symbol,
        snapshot.bid_price,
        snapshot.ask_price,
        snapshot.spread_bps,
        has_open_order,
        has_filled_buy,
        balance_ok,
    )

    intent = app.strategy.decide(
        snapshot=snapshot,
        has_open_order=has_open_order,
        has_filled_buy=has_filled_buy,
        balance_ok=balance_ok,
    )

    if intent is not None:
        result = app.order_service.submit_limit_buy(intent=intent, best_bid=snapshot.bid_price)
        logger.info("order submission result: %s", result)
    else:
        logger.info("no order intent generated in this cycle")

    latest_open_orders = app.state_service.get_open_orders(settings.symbol)
    for order in latest_open_orders:
        refreshed = app.order_query_service.refresh_order(settings.symbol, order["client_order_id"])
        if refreshed:
            logger.info("order refresh result: %s", refreshed)
        canceled = app.order_service.cancel_expired_order(
            symbol=settings.symbol,
            client_order_id=order["client_order_id"],
            ttl_seconds=settings.order_ttl_sec,
        )
        if canceled:
            logger.info("order cancel result: %s", canceled)

    app.balance_service.capture_snapshot(
        quote_asset=settings.quote_asset,
        base_asset=settings.base_asset,
    )
    app.kill_switch.record_success()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--loop",
        action="store_true",
        help="Run continuously instead of a single execution cycle.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    app = build_app()
    settings = app.settings

    app.recovery_service.run_startup_recovery(settings.symbol)

    if not args.loop:
        logger.info("starting one-shot execution for %s", settings.symbol)
        try:
            execute_cycle(app)
        except Exception as exc:
            logger.exception("one-shot execution failure: %s", exc)
            app.kill_switch.record_failure(
                reason=f"{SystemEventType.LOOP_FAILURE.value}: {exc}"
            )
        return

    logger.info("starting trading loop for %s", settings.symbol)
    while True:
        if app.kill_switch.is_blocked():
            logger.error("kill switch active; stopping loop")
            break

        try:
            execute_cycle(app)
        except Exception as exc:
            logger.exception("loop failure: %s", exc)
            app.kill_switch.record_failure(
                reason=f"{SystemEventType.LOOP_FAILURE.value}: {exc}"
            )

        time.sleep(settings.poll_interval_sec)


if __name__ == "__main__":
    main()
