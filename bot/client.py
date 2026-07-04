"""
Thin wrapper around python-binance's Client, pinned to Binance Futures
Demo Trading (USDT-M). This is the ONLY module that talks to the network,
which keeps the API/client layer cleanly separated from the CLI layer
(cli.py) and from order-building logic (orders.py).
"""

import logging

from binance import Client
from binance.exceptions import BinanceAPIException, BinanceOrderException, BinanceRequestException

from .logging_config import setup_logger

# NOTE: Binance merged the old Futures Testnet (testnet.binancefuture.com)
# into the new "Demo Trading" environment. The old URL now redirects here.
DEMO_FUTURES_BASE_URL = "https://demo-fapi.binance.com"

logger = setup_logger(__name__)


class BinanceClientError(Exception):
    """Raised when the Binance API call fails for any reason."""


class BasicBot:
    """
    Simplified trading bot client for Binance Futures Demo Trading
    (the successor to the old Futures Testnet).

    Wraps python-binance's futures order endpoints with logging and
    consistent error handling so the CLI layer never has to deal with
    raw exceptions from the underlying library.
    """

    def __init__(self, api_key: str, api_secret: str, testnet: bool = True):
        if not api_key or not api_secret:
            raise BinanceClientError("API key and secret are required.")

        self.client = Client(api_key, api_secret, testnet=testnet)

        if testnet:
            # python-binance's `testnet=True` points spot endpoints at the
            # spot testnet; futures endpoints need to be repointed
            # explicitly to Binance's Demo Trading futures base URL.
            self.client.FUTURES_URL = DEMO_FUTURES_BASE_URL + "/fapi"

        logger.info("BasicBot initialized (testnet=%s)", testnet)

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: float = None,
        stop_price: float = None,
    ) -> dict:
        """
        Place a MARKET, LIMIT, or STOP order on Binance Futures Demo Trading.

        Returns the parsed order response dict from Binance on success.
        Raises BinanceClientError on any API, order, network, or
        connectivity failure (the original exception is logged in full).
        """
        request_summary = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }
        if price is not None:
            request_summary["price"] = price
        if stop_price is not None:
            request_summary["stopPrice"] = stop_price

        logger.info("Sending order request: %s", request_summary)

        try:
            if order_type == "MARKET":
                response = self.client.futures_create_order(
                    symbol=symbol,
                    side=side,
                    type="MARKET",
                    quantity=quantity,
                )
            elif order_type == "LIMIT":
                response = self.client.futures_create_order(
                    symbol=symbol,
                    side=side,
                    type="LIMIT",
                    timeInForce="GTC",
                    quantity=quantity,
                    price=price,
                )
            elif order_type == "STOP":
                response = self.client.futures_create_order(
                    symbol=symbol,
                    side=side,
                    type="STOP_MARKET",
                    quantity=quantity,
                    stopPrice=stop_price,
                )
            else:
                # Should already be blocked by validators.py, but guard anyway.
                raise BinanceClientError(f"Unsupported order type: {order_type}")

            logger.info("Order response: %s", response)
            return response

        except (BinanceAPIException, BinanceOrderException) as exc:
            logger.error("Binance API rejected the order: %s", exc, exc_info=True)
            raise BinanceClientError(f"Binance API error: {exc}") from exc

        except BinanceRequestException as exc:
            logger.error("Malformed request sent to Binance: %s", exc, exc_info=True)
            raise BinanceClientError(f"Request error: {exc}") from exc

        except (ConnectionError, TimeoutError) as exc:
            logger.error("Network failure while contacting Binance: %s", exc, exc_info=True)
            raise BinanceClientError(f"Network error: {exc}") from exc

        except Exception as exc:  # noqa: BLE001 - last-resort safety net, always logged
            logger.error("Unexpected error placing order: %s", exc, exc_info=True)
            raise BinanceClientError(f"Unexpected error: {exc}") from exc

    def get_account_balance(self) -> list:
        """Convenience helper: fetch USDT-M futures account balances."""
        try:
            logger.info("Fetching futures account balance")
            balances = self.client.futures_account_balance()
            logger.info("Balance response: %s", balances)
            return balances
        except Exception as exc:  # noqa: BLE001
            logger.error("Failed to fetch account balance: %s", exc, exc_info=True)
            raise BinanceClientError(f"Failed to fetch balance: {exc}") from exc