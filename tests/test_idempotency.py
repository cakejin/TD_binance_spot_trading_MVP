from execution.idempotency import ClientOrderIdProvider


def test_client_order_id_has_prefix():
    provider = ClientOrderIdProvider()
    order_id = provider.build_limit_buy_once("BTC/USDT", "BTC/USDT:buy_once")
    assert order_id.startswith("mvp-BTCUSDT-")
