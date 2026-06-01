# Binance Futures Testnet Trading Bot

A small Python application that places orders on Binance Futures Testnet (USDT-M) with structured code, CLI validation, logging, and error handling.

## Features

- Place `MARKET`, `LIMIT`, and `STOP_LIMIT` orders
- Support `BUY` and `SELL` sides
- Two modes: CLI flags or interactive prompts
- Validates all input before sending any request
- Logs API requests, responses, and errors to a file
- Handles invalid input, API errors, and network failures gracefully

## Project structure

```
trading_bot/
  bot/
    __init__.py
    client.py          # Binance Futures REST wrapper (signing, request, error handling)
    orders.py          # Order placement logic
    validators.py      # Input validators (symbol, side, type, quantity, price)
    logging_config.py  # Logger setup (file + console)
  cli.py               # CLI entry point (argparse + interactive mode)
  requirements.txt
  logs/                # Example log files from testnet runs
```

## Setup
1. Python 3.10 or newer

2. Install dependencies:

```bash
python -m pip install -r requirements.txt
```

3. Create a Binance Futures Testnet account and generate API credentials at  
   https://testnet.binancefuture.com

4. Create a `.env` file in the project root:

```text
BINANCE_API_KEY=your_api_key
BINANCE_API_SECRET=your_api_secret
```

The CLI reads these before parsing arguments and exits with a clear message if either is missing.

## Usage

### CLI mode

Market order:

```bash
python cli.py --symbol BTCUSDT --side BUY --order-type MARKET --quantity 0.01
```

Limit order:

```bash
python cli.py --symbol BTCUSDT --side SELL --order-type LIMIT --quantity 0.01 --price 150000
```

Stop-limit order:

```bash
python cli.py --symbol BTCUSDT --side BUY --order-type STOP_LIMIT --quantity 0.01 --price 30000 --stop-price 29500
```

### Interactive mode

Run with no arguments to be prompted for each field with inline validation:

```bash
python cli.py
```

### Optional flags

| Flag | Default | Description |
|------|---------|-------------|
| `--base-url` | `https://testnet.binancefuture.com` | Override the testnet URL |
| `--log-file` | `logs/trading_bot.log` | Override the log file path |

## Output

The CLI prints:

1. Order request summary (symbol, side, type, quantity, price, and stop price when applicable)
2. Response details:

   * MARKET/LIMIT orders: `orderId`, `status`, `executedQty`, `avgPrice`
   * STOP_LIMIT orders: `algoId`, `algoStatus`, `price`, `triggerPrice`
3. Success or failure message

Logs are written to `logs/trading_bot.log` by default and include API requests, responses, and errors. Warnings and errors may also appear in the terminal.

## Assumptions

- The app targets Binance Futures Testnet (`https://testnet.binancefuture.com`).
- `LIMIT` orders require `--price`.
- `MARKET` orders must not include a price (the Binance API rejects it).
- `STOP_LIMIT` orders require both `--price` and `--stop-price`.
- `recvWindow` is set to 5000 ms to tolerate testnet clock skew.

## Notes on STOP_LIMIT

STOP_LIMIT orders are implemented through `python-binance` using the Futures conditional/algo order route. MARKET and LIMIT orders still use the direct REST client in `bot/client.py`, while STOP_LIMIT orders are sent via `BinanceApiClient.futures_create_order(...)` with `type=STOP`, `price`, and `stopPrice`.
