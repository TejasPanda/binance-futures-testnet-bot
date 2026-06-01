import argparse
import os
import requests
from typing import Any

from dotenv import load_dotenv
from bot.client import BinanceFuturesClient, BinanceAPIError
from bot.logging_config import setup_logging
from bot.orders import place_order
from bot.validators import (
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Binance Futures Testnet trading bot CLI",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    parser.add_argument("--symbol", type=str, help="Trading symbol, e.g. BTCUSDT")
    parser.add_argument("--side", type=str, choices=["BUY", "SELL"], help="BUY or SELL")
    parser.add_argument(
        "--order-type",
        type=str,
        choices=["MARKET", "LIMIT", "STOP_LIMIT"],
        help="Order type",
    )
    parser.add_argument("--quantity", type=str, help="Order quantity")
    parser.add_argument("--price", type=str, help="Price for LIMIT and STOP_LIMIT orders")
    parser.add_argument("--stop-price", type=str, help="Trigger price for STOP_LIMIT orders")
    parser.add_argument(
        "--base-url",
        type=str,
        default="https://testnet.binancefuture.com",
        help="Binance Futures testnet base URL",
    )
    parser.add_argument(
        "--log-file",
        type=str,
        default="logs/trading_bot.log",
        help="Path to the log file",
    )

    return parser.parse_args()


def interactive_mode() -> tuple[str, str, str, str, str | None, str | None]:
    """Prompt user for order details interactively and return validated values."""
    print("\n=== Binance Futures Testnet Trading Bot (Interactive Mode) ===\n")

    # Symbol
    while True:
        symbol = input("Enter trading symbol (e.g., BTCUSDT): ").strip()
        try:
            symbol = validate_symbol(symbol)
            break
        except ValueError as exc:
            print(f"Invalid symbol: {exc}")

    # Side
    while True:
        side = input("Enter side (BUY/SELL): ").strip().upper()
        try:
            side = validate_side(side)
            break
        except ValueError as exc:
            print(f"Invalid side: {exc}")

    # Order type
    while True:
        order_type = input("Enter order type (MARKET/LIMIT/STOP_LIMIT): ").strip().upper()
        try:
            order_type = validate_order_type(order_type)
            break
        except ValueError as exc:
            print(f"Invalid order type: {exc}")

    # Quantity
    while True:
        quantity = input("Enter quantity: ").strip()
        try:
            quantity = validate_quantity(quantity)
            break
        except ValueError as exc:
            print(f"Invalid quantity: {exc}")

    # Price — required for LIMIT and STOP_LIMIT
    price = None
    if order_type in ("LIMIT", "STOP_LIMIT"):
        while True:
            price = input("Enter price: ").strip()
            try:
                price = validate_price(price, order_type)
                break
            except ValueError as exc:
                print(f"Invalid price: {exc}")

    # Stop price — required for STOP_LIMIT
    stop_price = None
    if order_type == "STOP_LIMIT":
        while True:
            stop_price = input("Enter stop price (trigger price): ").strip()
            try:
                stop_price = validate_stop_price(stop_price, order_type)
                break
            except ValueError as exc:
                print(f"Invalid stop price: {exc}")

    return symbol, side, order_type, quantity, price, stop_price


def ask_confirmation() -> bool:
    """Ask for order confirmation before placing."""
    while True:
        response = input("Proceed? (y/n): ").strip().lower()
        if response in ("y", "yes"):
            return True
        if response in ("n", "no"):
            return False
        print("Please enter 'y' or 'n'.")


def print_order_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: str | None,
    stop_price: str | None = None,
    base_url: str | None = None,
) -> None:
    """Print a human-readable order request summary."""
    print("\n" + "=" * 50)
    print("Order request summary:")
    print(f"  symbol:     {symbol}")
    print(f"  side:       {side}")
    print(f"  order type: {order_type}")
    print(f"  quantity:   {quantity}")
    print(f"  price:      {price if price is not None else 'N/A (market order)'}")
    if stop_price is not None:
        print(f"  stop price: {stop_price}")
    if base_url:
        print(f"  base URL:   {base_url}")
    print("=" * 50)


def format_response(response: dict[str, Any]) -> str:
    """Format the key fields from an order response for display."""
    lines = []
    details = {
        "orderId": response.get("orderId"),
        "status": response.get("status"),
        "algoId": response.get("algoId"),
        "algoStatus": response.get("algoStatus"),
        "price": response.get("price"),
        "triggerPrice": response.get("triggerPrice"),
        "executedQty": response.get("executedQty"),
        "avgPrice": response.get("avgPrice"),
    }

    for name, value in details.items():
        if value is not None:
            lines.append(f"  {name}: {value}")

    if not lines:
        lines.append("  (no standard order details returned)")

    return "\n".join(lines)


def execute_order(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: str | None,
    api_key: str,
    api_secret: str,
    base_url: str,
    stop_price: str | None = None,
) -> int:
    """Place the order and print the result. Returns an exit code (0 = success)."""
    try:
        client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret, base_url=base_url)
        response = place_order(client, symbol, side, order_type, quantity, price, stop_price)
    except BinanceAPIError as exc:
        print(f"\nAPI error: {exc}")
        return 1
    except requests.RequestException as exc:
        print(f"\nNetwork error: {exc}")
        return 1
    except Exception as exc:
        print(f"\nUnexpected error: {exc}")
        return 1

    print("\nOrder response details:")
    print(format_response(response))
    print("\nOrder placed successfully.")
    return 0


def main() -> int:
    # Load .env before argument parsing so defaults can reference env vars.
    load_dotenv()
    args = parse_args()
    setup_logging(args.log_file)

    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_API_SECRET")

    if not api_key or not api_secret:
        print(
            "Missing API credentials. "
            "Set BINANCE_API_KEY and BINANCE_API_SECRET in a .env file or environment."
        )
        return 1

    # If no order arguments are supplied at all, enter interactive mode.
    has_order_args = any(
        [args.symbol, args.side, args.order_type, args.quantity, args.price, args.stop_price]
    )

    if not has_order_args:
        symbol, side, order_type, quantity, price, stop_price = interactive_mode()
        print_order_summary(symbol, side, order_type, quantity, price, stop_price, args.base_url)

        if not ask_confirmation():
            print("\nOrder cancelled.")
            return 0

        return execute_order(
            symbol, side, order_type, quantity, price,
            api_key, api_secret, args.base_url, stop_price,
        )

    # FIX: was mis-indented — else body at 8-space, else keyword at 0-space.
    # Rewritten as a straight fall-through after the interactive branch above.
    required_args = {
        "--symbol": args.symbol,
        "--side": args.side,
        "--order-type": args.order_type,
        "--quantity": args.quantity,
    }
    missing = [name for name, value in required_args.items() if value is None]
    if missing:
        print("Missing required arguments for CLI mode:")
        for arg in missing:
            print(f"  {arg}")
        return 1

    try:
        symbol = validate_symbol(args.symbol)
        side = validate_side(args.side)
        order_type = validate_order_type(args.order_type)
        quantity = validate_quantity(args.quantity)
        price = validate_price(args.price, order_type)
        stop_price = validate_stop_price(args.stop_price, order_type)
    except ValueError as exc:
        print(f"Invalid input: {exc}")
        return 1

    print_order_summary(symbol, side, order_type, quantity, price, stop_price, args.base_url)
    return execute_order(
        symbol, side, order_type, quantity, price,
        api_key, api_secret, args.base_url, stop_price,
    )


if __name__ == "__main__":
    raise SystemExit(main())
