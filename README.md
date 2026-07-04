# Simplified Trading Bot — Binance Futures Testnet (USDT-M)

A small, structured Python CLI application that places **Market**, **Limit**,
and **Stop** orders on **Binance Futures Testnet (USDT-M)**, with input
validation, structured logging, and clean error handling.

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance API client wrapper (testnet, order placement)
│   ├── orders.py          # Order execution logic (validate -> call client -> format result)
│   ├── validators.py       # Input validation rules
│   └── logging_config.py  # Shared rotating-file + console logger
├── cli.py                 # CLI entry point (argparse)
├── logs/                  # Log files written here at runtime
├── requirements.txt
└── README.md
```

## Setup

### 1. Create a Binance Futures Testnet account
1. Go to https://testnet.binancefuture.com
2. Log in with a GitHub account (this is how the testnet portal authenticates).
3. Once logged in, go to **API Key** and generate a new API key/secret pair.
4. The testnet account is pre-loaded with test USDT — no real funds are involved.

### 2. Install dependencies
```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Set your API credentials
Either export them as environment variables:
```bash
export BINANCE_API_KEY="your_testnet_api_key"
export BINANCE_API_SECRET="your_testnet_api_secret"
```
or pass them directly on the command line with `--api-key` / `--api-secret`.

## How to Run

### Place a MARKET order
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Place a LIMIT order
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 70000
```

### Place a STOP order (bonus order type)
```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP --quantity 0.01 --price 65000 --stop-price 65500
```

### Interactive mode (enhanced CLI UX, bonus)
```bash
python cli.py --interactive
```
This walks you through symbol, side, order type, quantity, and price/stop-price
prompts, shows an order summary, and asks for confirmation before submitting.

### Example output
```
--- Order Request Summary ---
  Symbol      : BTCUSDT
  Side        : BUY
  Type        : MARKET
  Quantity    : 0.01
------------------------------

--- Order Response ---
  Order ID      : 123456789
  Status        : FILLED
  Executed Qty  : 0.01
  Avg Price     : 65000.10

✅ SUCCESS: Order placed successfully (orderId=123456789).
-----------------------
```

## Logging

Every request, response, and error is written to `logs/trading_bot.log`
(rotating at 2MB, 3 backups kept), and a concise version is also printed
to the console. Each log line includes a timestamp, level, and module
name, e.g.:

```
2026-07-04 10:15:03 | INFO  | bot.client | Sending order request: {'symbol': 'BTCUSDT', 'side': 'BUY', 'type': 'MARKET', 'quantity': 0.01}
2026-07-04 10:15:04 | INFO  | bot.client | Order response: {'orderId': 123456789, 'status': 'FILLED', ...}
```

Log files from at least one MARKET order and one LIMIT order run are
included in `logs/` as part of this submission.

## Error Handling

- **Invalid input** (bad symbol, side, order type, missing price for
  LIMIT/STOP, non-numeric quantity, etc.) is caught by `validators.py`
  before any network call is made, and reported as a clear
  `Validation error: ...` message.
- **Binance API errors** (e.g. insufficient testnet balance, invalid
  symbol on the exchange, rate limits) are caught and re-raised as a
  single `BinanceClientError` with the original exception logged in full.
- **Network failures** (timeouts, connection drops) are caught
  separately and logged, so they're easy to distinguish from API
  rejections in the log file.
- The CLI never crashes with a raw traceback — all failure paths return
  a clean `❌ FAILED: ...` message and exit code `1`.

## Assumptions

- Only **USDT-M Futures** are in scope (as required); Coin-M and Spot
  are out of scope.
- `python-binance`'s `testnet=True` flag handles Spot testnet endpoints
  automatically; Futures endpoints are re-pointed explicitly to
  `https://testnet.binancefuture.com/fapi` in `client.py`, since that
  repointing is not automatic in the library version used here.
- `TIME_IN_FORCE` for LIMIT and STOP orders defaults to `GTC`
  (Good-Till-Cancelled), since the task spec didn't require exposing it
  as a CLI flag.
- Quantities/prices are passed through as provided — this bot does not
  auto-round to each symbol's exchange-defined lot size / tick size
  (Binance will reject requests that violate those filters; on a
  production system this would be handled via the `exchangeInfo`
  endpoint).
- The **Stop** order type (bonus) is implemented as a STOP order
  (limit order placement upon a stop trigger) rather than
  Stop-Market, since it's the closer analogue to a manual "stop-limit"
  order.

## Bonus Features Implemented

- ✅ Third order type: **STOP** (stop-limit style)
- ✅ Enhanced CLI UX: `--interactive` guided mode with input prompts,
  an order summary + confirmation step before submission, and clear
  validation messages
