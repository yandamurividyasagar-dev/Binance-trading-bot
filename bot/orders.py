"""
Order placement logic: validates input, calls the client layer, and
formats output for the CLI. Keeping this separate from cli.py means
the same logic could be reused by a future UI or test suite.
"""

import logging

from .client import BasicBot, BinanceClientError
from .logging_config import setup_logger
from .validators import ValidationError, validate_order_request

logger = setup_logger(__name__)


class OrderResult:
    """Simple container so the CLI layer can format success/failure uniformly."""

    def __init__(self, success: bool, message: str, data: dict = None):
        self.success = success
        self.message = message
        self.data = data or {}


def execute_order(
    bot: BasicBot,
    symbol: str,
    side: str,
    order_type: str,
    quantity,
    price=None,
    stop_price=None,
) -> OrderResult:
    """
    Validate the requested order, submit it via the bot client, and
    return a normalized OrderResult. Never raises -- all failure modes
    (bad input, API errors, network errors) are captured and returned
    as a failed OrderResult so the CLI can print a clean message.
    """
    try:
        order = validate_order_request(symbol, side, order_type, quantity, price, stop_price)
    except ValidationError as exc:
        logger.warning("Validation failed: %s", exc)
        return OrderResult(success=False, message=f"Validation error: {exc}")

    logger.info(
        "Order request summary -> symbol=%s side=%s type=%s qty=%s price=%s stop_price=%s",
        order["symbol"], order["side"], order["order_type"],
        order["quantity"], order["price"], order["stop_price"],
    )

    try:
        response = bot.place_order(
            symbol=order["symbol"],
            side=order["side"],
            order_type=order["order_type"],
            quantity=order["quantity"],
            price=order["price"],
            stop_price=order["stop_price"],
        )
    except BinanceClientError as exc:
        logger.error("Order failed: %s", exc)
        return OrderResult(success=False, message=str(exc), data={"request": order})

    result_data = {
        "request": order,
        "orderId": response.get("orderId"),
        "status": response.get("status"),
        "executedQty": response.get("executedQty"),
        "avgPrice": response.get("avgPrice"),
        "raw": response,
    }

    return OrderResult(
        success=True,
        message=f"Order placed successfully (orderId={response.get('orderId')}).",
        data=result_data,
    )
