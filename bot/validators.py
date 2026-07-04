"""
Input validation for order requests.

Keeping validation in one place means both the CLI and any future
UI (or automated tests) can reuse the exact same rules.
"""

import re

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP"}
# BTCUSDT, ETHUSDT, SOLUSDT, 1000PEPEUSDT, etc.
SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{5,20}$")


class ValidationError(Exception):
    """Raised when user-supplied order parameters fail validation."""


def validate_symbol(symbol: str) -> str:
    if not symbol:
        raise ValidationError("Symbol is required (e.g. BTCUSDT).")
    symbol = symbol.strip().upper()
    if not SYMBOL_PATTERN.match(symbol):
        raise ValidationError(
            f"Invalid symbol '{symbol}'. Expected uppercase alphanumeric, e.g. BTCUSDT."
        )
    return symbol


def validate_side(side: str) -> str:
    if not side:
        raise ValidationError("Side is required (BUY or SELL).")
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(f"Invalid side '{side}'. Must be one of {sorted(VALID_SIDES)}.")
    return side


def validate_order_type(order_type: str) -> str:
    if not order_type:
        raise ValidationError("Order type is required (MARKET, LIMIT or STOP).")
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type '{order_type}'. Must be one of {sorted(VALID_ORDER_TYPES)}."
        )
    return order_type


def validate_quantity(quantity: float) -> float:
    try:
        quantity = float(quantity)
    except (TypeError, ValueError):
        raise ValidationError(f"Quantity must be a number, got '{quantity}'.")
    if quantity <= 0:
        raise ValidationError("Quantity must be greater than 0.")
    return quantity


def validate_price(price, order_type: str, field_name: str = "price"):
    """Price is required for LIMIT orders, forbidden for MARKET and STOP
    (STOP is implemented as STOP_MARKET, which only needs a stop_price)."""
    if order_type in ("MARKET", "STOP"):
        if price is not None:
            raise ValidationError(f"Price must not be supplied for {order_type} orders.")
        return None

    if price is None:
        raise ValidationError(f"{field_name} is required for {order_type} orders.")
    try:
        price = float(price)
    except (TypeError, ValueError):
        raise ValidationError(f"{field_name} must be a number, got '{price}'.")
    if price <= 0:
        raise ValidationError(f"{field_name} must be greater than 0.")
    return price


def validate_stop_price(stop_price, order_type: str):
    """stop_price is required only for STOP orders (implemented as STOP_MARKET)."""
    if order_type != "STOP":
        return None

    if stop_price is None:
        raise ValidationError("stop_price is required for STOP orders.")
    try:
        stop_price = float(stop_price)
    except (TypeError, ValueError):
        raise ValidationError(f"stop_price must be a number, got '{stop_price}'.")
    if stop_price <= 0:
        raise ValidationError("stop_price must be greater than 0.")
    return stop_price


def validate_order_request(symbol, side, order_type, quantity, price=None, stop_price=None):
    """Run every validation rule and return a normalized dict, or raise ValidationError."""
    symbol = validate_symbol(symbol)
    side = validate_side(side)
    order_type = validate_order_type(order_type)
    quantity = validate_quantity(quantity)
    price = validate_price(price, order_type)
    stop_price = validate_stop_price(stop_price, order_type)

    return {
        "symbol": symbol,
        "side": side,
        "order_type": order_type,
        "quantity": quantity,
        "price": price,
        "stop_price": stop_price,
    }