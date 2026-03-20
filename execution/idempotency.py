from __future__ import annotations

import hashlib


class ClientOrderIdProvider:
    def build_limit_buy_once(self, symbol: str, intent_key: str) -> str:
        compact_symbol = symbol.replace("/", "").upper()
        digest = hashlib.sha1(intent_key.encode("utf-8")).hexdigest()[:20]
        return f"mvp-{compact_symbol}-{digest}"
