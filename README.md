# TD Binance Spot Trading MVP

Single-symbol Binance Spot trading MVP for the assignment.

## Scope

- Exchange: Binance Spot
- Symbol: `BTCUSDT` or `BTCUSDC`
- Language: Python
- Execution: CCXT
- Market data: polling provider by default, WS adapter can replace it later

## Current MVP

- Best bid/ask polling
- Single limit buy intent
- TTL-based cancel for unfilled order
- Client order id based duplicate prevention
- Order state machine
- SQLite event logging
- Restart recovery for open orders and balances
- Kill switch for repeated failures and stale data

## Quick Start

1. Create and activate a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Copy `.env.example` to `.env` and fill in API keys.
4. Run one execution cycle:

```bash
python run.py
```

5. Optional: run continuously like a bot:

```bash
python run.py --loop
```

## Notes

- This project is intentionally conservative and optimized for safe first live execution.
- Default market data is polling based so the code is runnable now. Replace `PollingMarketDataProvider` with a WS adapter later if needed.
- Use a very small quote amount that still satisfies the assignment and Binance minimum notional requirements.
