import hashlib
import hmac
import time
import urllib.parse
from typing import Any

import requests
from binance.client import Client as BinanceApiClient

from .logging_config import get_logger

logger = get_logger()


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error."""


class BinanceFuturesClient:
    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = "https://testnet.binancefuture.com",
    ):
        if not api_key or not api_secret:
            raise ValueError("API key and secret are required")

        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.api_secret = api_secret
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})
        self._binance_client: BinanceApiClient | None = None

    def _get_binance_client(self) -> BinanceApiClient:
        if self._binance_client is None:
            try:
                self._binance_client = BinanceApiClient(
                    api_key=self.api_key,
                    api_secret=self.api_secret,
                    testnet="testnet" in self.base_url.lower(),
                    ping=False,
                )
            except Exception as exc:
                logger.error(
                    "Failed to initialize python-binance client: %s",
                    exc,
                    exc_info=True,
                )
                raise BinanceAPIError(
                    f"Failed to initialize python-binance client: {exc}"
                ) from exc

        return self._binance_client

    def _sign(self, params: dict[str, Any]) -> str:
        query_string = urllib.parse.urlencode(params, doseq=True)
        # FIX: was hmac.new() — correct call is hmac.new(key, msg, digestmod)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return signature

    def _send_request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        signed: bool = True,
    ) -> dict[str, Any]:
        params = params or {}
        if signed:
            params["timestamp"] = int(time.time() * 1000)
            # FIX: add recvWindow to tolerate testnet clock skew
            params["recvWindow"] = 5000
            params["signature"] = self._sign(params)

        url = f"{self.base_url}{path}"
        # Never log the signature
        safe_params = {k: v for k, v in params.items() if k != "signature"}

        logger.info("Request: %s %s | params=%s", method, url, safe_params)

        try:
            if method.upper() == "POST":
                response = self.session.post(url, params=params, timeout=15)
            elif method.upper() == "GET":
                response = self.session.get(url, params=params, timeout=15)
            else:
                raise ValueError("Unsupported HTTP method: %s" % method)
        except requests.RequestException as exc:
            logger.error("Network error during request to %s: %s", url, exc)
            raise

        # FIX: guard against NameError — assign payload before any use of it.
        # If JSON parsing fails we raise immediately instead of falling through
        # to a logger.info call that references an undefined variable.
        try:
            payload = response.json()
        except ValueError as exc:
            logger.error(
                "Invalid JSON response from %s (status=%s): %s",
                url,
                response.status_code,
                exc,
            )
            raise BinanceAPIError(
                f"Non-JSON response from {url} (HTTP {response.status_code})"
            ) from exc

        logger.info(
            "Response: %s %s | status=%s payload=%s",
            method,
            url,
            response.status_code,
            payload,
        )

        if response.status_code >= 400 or (
            isinstance(payload, dict)
            and payload.get("code") is not None
            and payload.get("code") != 0
        ):
            message = payload.get("msg") or payload.get("message") or response.text
            raise BinanceAPIError(
                f"Binance API error {response.status_code}: {message}"
            )

        return payload

    def create_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str,
        price: str | None = None,
        stop_price: str | None = None,
        time_in_force: str = "GTC",
    ) -> dict[str, Any]:
        path = "/fapi/v1/order"
        payload: dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "quantity": quantity,
        }

        if order_type == "MARKET":
            # MARKET order: price and stopPrice must not be sent.
            payload["type"] = "MARKET"
        elif order_type == "LIMIT":
            payload["type"] = "LIMIT"
            if price is None:
                raise ValueError("Price is required for LIMIT orders")
            payload["price"] = price
            payload["timeInForce"] = time_in_force
        else:
            raise ValueError("Unsupported order type: %s" % order_type)

        return self._send_request("POST", path, params=payload, signed=True)

    def create_stop_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: str,
        price: str,
        stop_price: str,
        time_in_force: str = "GTC",
    ) -> dict[str, Any]:
        """Create a STOP_LIMIT futures conditional order using python-binance."""
        if price is None:
            raise ValueError("Price is required for STOP_LIMIT orders")
        if stop_price is None:
            raise ValueError("Stop price is required for STOP_LIMIT orders")

        request_params: dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": "STOP",
            "quantity": quantity,
            "price": price,
            "stopPrice": stop_price,
            "timeInForce": time_in_force,
        }

        logger.info("STOP_LIMIT Request: %s", request_params)

        try:
            response = self._get_binance_client().futures_create_order(**request_params)
        except BinanceAPIError:
            raise
        except Exception as exc:
            logger.error("STOP_LIMIT error: %s", exc, exc_info=True)
            raise BinanceAPIError(
                f"python-binance STOP_LIMIT error: {exc}"
            ) from exc

        algo_id = None
        algo_status = None
        trigger_price = None
        limit_price = None
        if isinstance(response, dict):
            algo_id = response.get("algoId")
            algo_status = response.get("algoStatus")
            trigger_price = response.get("triggerPrice")
            limit_price = response.get("price")

        logger.info(
            "STOP_LIMIT Response: algoId=%s algoStatus=%s price=%s triggerPrice=%s payload=%s",
            algo_id,
            algo_status,
            limit_price,
            trigger_price,
            response,
        )

        if isinstance(response, dict) and response.get("code") is not None and response.get("code") != 0:
            message = response.get("msg") or response.get("message") or str(response)
            raise BinanceAPIError(f"Binance API error: {message}")

        return response
