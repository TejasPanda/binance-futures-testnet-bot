from __future__ import annotations

from decimal import Decimal, InvalidOperation


VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}


def _parse_positive_decimal(raw_value: str | None, field_name: str) -> Decimal:
    try:
        value = Decimal(raw_value)
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(f"{field_name} must be a positive number")

    if not value.is_finite():
        raise ValueError(f"{field_name} must be a finite positive number")

    if value <= 0:
        raise ValueError(f"{field_name} must be greater than zero")

    return value


def validate_symbol(symbol: str) -> str:
    if not symbol:
        raise ValueError(
            "Symbol must be a non-empty USDT-M futures symbol, e.g. BTCUSDT"
        )

    symbol = symbol.upper()
    if not symbol.isalnum() or not symbol.endswith("USDT"):
        raise ValueError(
            "Symbol must be an alphanumeric USDT-M futures symbol, e.g. BTCUSDT"
        )

    return symbol


def validate_side(side: str) -> str:
    side = side.upper()
    if side not in VALID_SIDES:
        raise ValueError("Side must be BUY or SELL")
    return side


def validate_order_type(order_type: str) -> str:
    order_type = order_type.upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError("Order type must be MARKET, LIMIT, or STOP_LIMIT")
    return order_type


def validate_quantity(quantity: str) -> str:
    return str(_parse_positive_decimal(quantity, "Quantity"))


def validate_price(price: str | None, order_type: str) -> str | None:
    if order_type in ("LIMIT", "STOP_LIMIT"):
        if price is None:
            raise ValueError(f"Price is required for {order_type} orders")
        value = _parse_positive_decimal(price, "Price")
        return str(value)

    return None


def validate_stop_price(stop_price: str | None, order_type: str) -> str | None:
    if order_type == "STOP_LIMIT":
        if stop_price is None:
            raise ValueError("Stop price is required for STOP_LIMIT orders")
        value = _parse_positive_decimal(stop_price, "Stop price")
        return str(value)

    return None
