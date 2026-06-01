from __future__ import annotations

from typing import Any

from .client import BinanceFuturesClient


def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: str | None = None,
    stop_price: str | None = None,
) -> dict[str, Any]:
    """Place an order on Binance Futures.

    Inputs are expected to be pre-validated by the caller (cli.py or tests).
    Validation is intentionally not repeated here to avoid masking the original
    error message with a confusing secondary failure, and to keep this layer a
    thin delegation to the client.
    """
    if order_type == "STOP_LIMIT":
        return client.create_stop_limit_order(
            symbol=symbol,
            side=side,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )

    return client.create_order(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
        stop_price=stop_price,
    )