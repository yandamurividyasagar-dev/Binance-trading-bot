"""
CLI entry point for the simplified Binance Futures Testnet trading bot.

Usage examples
--------------
Market order:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

Limit order:
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 70000

Stop order (bonus order type):
    python cli.py --symbol BTCUSDT --side SELL --type STOP --quantity 0.01 \
        --price 65000 --stop-price 65500

Interactive mode (enhanced CLI UX, bonus):
    python cli.py --interactive

API credentials are read from BINANCE_API_KEY / BINANCE_API_SECRET
environment variables, or from --api-key / --api-secret flags.
"""

import argparse
import os
import sys

from bot.client import BasicBot, BinanceClientError
from bot.logging_config import setup_logger
from bot.orders import execute_order
from bot.validators import VALID_ORDER_TYPES, VALID_SIDES

logger = setup_logger("cli")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place MARKET / LIMIT / STOP orders on Binance Futures Testnet (USDT-M).",
    )
    parser.add_argument("--symbol", help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", choices=sorted(VALID_SIDES), help="BUY or SELL")
    parser.add_argument(
        "--type", dest="order_type", choices=sorted(VALID_ORDER_TYPES),
        help="MARKET, LIMIT, or STOP",
    )
    parser.add_argument("--quantity", type=float, help="Order quantity")
    parser.add_argument("--price", type=float, default=None, help="Required for LIMIT/STOP")
    parser.add_argument(
        "--stop-price", type=float, default=None, dest="stop_price",
        help="Required for STOP orders",
    )
    parser.add_argument("--api-key", default=os.environ.get("BINANCE_API_KEY"))
    parser.add_argument("--api-secret", default=os.environ.get("BINANCE_API_SECRET"))
    parser.add_argument(
        "--interactive", action="store_true",
        help="Launch a guided, prompt-based mode instead of passing flags",
    )
    return parser


def print_summary(symbol, side, order_type, quantity, price, stop_price):
    print("\n--- Order Request Summary ---")
    print(f"  Symbol      : {symbol}")
    print(f"  Side        : {side}")
    print(f"  Type        : {order_type}")
    print(f"  Quantity    : {quantity}")
    if price is not None:
        print(f"  Price       : {price}")
    if stop_price is not None:
        print(f"  Stop Price  : {stop_price}")
    print("------------------------------\n")


def print_result(result):
    print("--- Order Response ---")
    if result.success:
        data = result.data
        print(f"  Order ID      : {data.get('orderId')}")
        print(f"  Status        : {data.get('status')}")
        print(f"  Executed Qty  : {data.get('executedQty')}")
        print(f"  Avg Price     : {data.get('avgPrice')}")
        print(f"\n✅ SUCCESS: {result.message}")
    else:
        print(f"\n❌ FAILED: {result.message}")
    print("-----------------------\n")


def prompt_non_empty(label: str) -> str:
    value = input(label).strip()
    while not value:
        value = input(f"{label}(required) ").strip()
    return value


def run_interactive(bot: BasicBot):
    print("=== Binance Futures Testnet Trading Bot (interactive mode) ===")
    symbol = prompt_non_empty("Symbol (e.g. BTCUSDT): ").upper()
    side = prompt_non_empty("Side (BUY/SELL): ").upper()
    order_type = prompt_non_empty("Order type (MARKET/LIMIT/STOP): ").upper()
    quantity = prompt_non_empty("Quantity: ")

    price = None
    stop_price = None
    if order_type in ("LIMIT", "STOP"):
        price = prompt_non_empty("Price: ")
    if order_type == "STOP":
        stop_price = prompt_non_empty("Stop price (trigger): ")

    print_summary(symbol, side, order_type, quantity, price, stop_price)
    confirm = input("Submit this order? (y/n): ").strip().lower()
    if confirm != "y":
        print("Cancelled.")
        return

    result = execute_order(bot, symbol, side, order_type, quantity, price, stop_price)
    print_result(result)


def main():
    parser = build_parser()
    args = parser.parse_args()

    if not args.api_key or not args.api_secret:
        print(
            "❌ Missing API credentials. Set BINANCE_API_KEY / BINANCE_API_SECRET "
            "environment variables, or pass --api-key / --api-secret."
        )
        sys.exit(1)

    try:
        bot = BasicBot(args.api_key, args.api_secret, testnet=True)
    except BinanceClientError as exc:
        print(f"❌ Failed to initialize client: {exc}")
        sys.exit(1)

    if args.interactive:
        run_interactive(bot)
        return

    missing = [
        name for name, val in
        [("--symbol", args.symbol), ("--side", args.side),
         ("--type", args.order_type), ("--quantity", args.quantity)]
        if val is None
    ]
    if missing:
        print(f"❌ Missing required arguments: {', '.join(missing)}")
        print("   Run with --interactive for a guided prompt, or --help for usage.")
        sys.exit(1)

    print_summary(
        args.symbol, args.side, args.order_type, args.quantity, args.price, args.stop_price
    )

    result = execute_order(
        bot, args.symbol, args.side, args.order_type,
        args.quantity, args.price, args.stop_price,
    )
    print_result(result)

    sys.exit(0 if result.success else 1)


if __name__ == "__main__":
    main()
