from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Dict, Any
import os
import asyncio

import httpx


FMP_BASE = "https://financialmodelingprep.com/api/v3"


@dataclass
class FMPConfig:
    api_key: Optional[str]
    timeout_seconds: float = 6.0
    max_retries: int = 1
    backoff_base_seconds: float = 0.25
    backoff_factor: float = 2.0
    backoff_cap_seconds: float = 2.0


class FMPClient:
    def __init__(self, config: Optional[FMPConfig] = None):
        if config is None:
            config = FMPConfig(api_key=os.getenv("FMP_API_KEY"))
        self.config = config
        self._client = httpx.AsyncClient(timeout=self.config.timeout_seconds)

    async def close(self):
        await self._client.aclose()

    async def _get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        if not self.config.api_key:
            raise Exception("FMP_API_KEY not configured")
        url = f"{FMP_BASE}/{path}"
        p = {"apikey": self.config.api_key}
        if params:
            p.update(params)
        attempt = 0
        while True:
            try:
                r = await self._client.get(url, params=p)
                if r.status_code == 429 or 500 <= r.status_code < 600:
                    raise httpx.HTTPStatusError("retryable", request=r.request, response=r)
                r.raise_for_status()
                return r.json()
            except httpx.HTTPStatusError:
                attempt += 1
                if attempt > self.config.max_retries:
                    return None
                delay = min(
                    self.config.backoff_cap_seconds,
                    self.config.backoff_base_seconds * (self.config.backoff_factor ** (attempt - 1)),
                )
                await asyncio.sleep(delay)
            except Exception:
                return None

    async def get_key_metrics_ttm(self, symbol: str) -> Optional[Dict[str, Any]]:
        # e.g., /key-metrics-ttm/AAPL?limit=1
        data = await self._get(f"key-metrics-ttm/{symbol}", {"limit": 1})
        if isinstance(data, list) and data:
            return data[0]
        return None

    async def get_income_statement_ttm(self, symbol: str) -> Optional[Dict[str, Any]]:
        data = await self._get(f"income-statement-ttm/{symbol}")
        if isinstance(data, list) and data:
            return data[0]
        return None

    async def get_income_statement_annual(self, symbol: str, limit: int = 5) -> Optional[Any]:
        data = await self._get(f"income-statement/{symbol}", {"period": "annual", "limit": limit})
        if isinstance(data, list) and data:
            return data
        return None

    async def get_cashflow_ttm(self, symbol: str) -> Optional[Dict[str, Any]]:
        data = await self._get(f"cash-flow-statement-ttm/{symbol}")
        if isinstance(data, list) and data:
            return data[0]
        return None

    async def get_balance_sheet_ttm(self, symbol: str) -> Optional[Dict[str, Any]]:
        data = await self._get(f"balance-sheet-statement-ttm/{symbol}")
        if isinstance(data, list) and data:
            return data[0]
        return None

    async def get_profile(self, symbol: str) -> Optional[Dict[str, Any]]:
        data = await self._get(f"profile/{symbol}")
        if isinstance(data, list) and data:
            return data[0]
        return None

    async def stock_screener(self, **params: Any) -> Optional[Any]:
        data = await self._get("stock-screener", params)
        if isinstance(data, list):
            return data
        return None

    async def search_tickers(self, query: str, limit: int = 10, exchange: Optional[str] = None) -> Optional[Any]:
        params: Dict[str, Any] = {"query": query, "limit": limit}
        if exchange:
            params["exchange"] = exchange
        data = await self._get("search", params)
        if isinstance(data, list):
            return data
        return None


