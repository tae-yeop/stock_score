from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Dict, List, Tuple
import os
import asyncio

import httpx


AV_BASE = "https://www.alphavantage.co/query"


@dataclass
class AlphaVantageConfig:
    api_key: Optional[str]
    timeout_seconds: float = 6.0
    max_retries: int = 1
    backoff_base_seconds: float = 0.25
    backoff_factor: float = 2.0
    backoff_cap_seconds: float = 2.0


class AlphaVantageClient:
    def __init__(self, config: Optional[AlphaVantageConfig] = None):
        if config is None:
            config = AlphaVantageConfig(api_key=os.getenv("ALPHAVANTAGE_API_KEY"))
        self.config = config
        self._client = httpx.AsyncClient(timeout=self.config.timeout_seconds)

    async def close(self):
        await self._client.aclose()

    async def get_daily_adjusted(self, symbol: str, outputsize: str = "compact") -> Optional[List[Tuple[str, float]]]:
        if not self.config.api_key:
            raise Exception("ALPHAVANTAGE_API_KEY not configured")
        params = {
            "function": "TIME_SERIES_DAILY_ADJUSTED",
            "symbol": symbol,
            "outputsize": outputsize,
            "datatype": "json",
            "apikey": self.config.api_key,
        }
        attempt = 0
        while True:
            try:
                r = await self._client.get(AV_BASE, params=params)
                if r.status_code == 429 or 500 <= r.status_code < 600:
                    raise httpx.HTTPStatusError("retryable", request=r.request, response=r)
                r.raise_for_status()
                data = r.json()
                ts = data.get("Time Series (Daily)") or data.get("Time Series (Digital Currency Daily)")
                if not ts:
                    return None
                # Return sorted by date ascending
                items = []
                for date_str, row in ts.items():
                    close = row.get("5. adjusted close") or row.get("4a. close (USD)") or row.get("4. close")
                    try:
                        items.append((date_str, float(close)))
                    except Exception:
                        continue
                items.sort(key=lambda x: x[0])
                return items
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


def compute_rs_percent(prices: List[Tuple[str, float]], days: int) -> Optional[float]:
    if not prices or len(prices) < days + 1:
        return None
    # Approx trading days; pick last and n-days-ago
    last_price = prices[-1][1]
    idx = max(0, len(prices) - 1 - days)
    prev_price = prices[idx][1]
    if prev_price <= 0:
        return None
    return 100.0 * (last_price - prev_price) / prev_price




