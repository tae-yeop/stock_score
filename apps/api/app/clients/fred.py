from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional, List
import os
import asyncio
from datetime import datetime, timedelta

import httpx


FRED_BASE_URL = "https://api.stlouisfed.org/fred/series/observations"


@dataclass
class FredClientConfig:
    api_key: Optional[str]
    timeout_seconds: float = 10.0
    max_retries: int = 5
    backoff_base_seconds: float = 0.5
    backoff_factor: float = 2.0
    backoff_cap_seconds: float = 60.0


class FredClient:
    def __init__(self, config: Optional[FredClientConfig] = None):
        if config is None:
            config = FredClientConfig(api_key=os.getenv("FRED_API_KEY"))
        self.config = config
        self._client = httpx.AsyncClient(timeout=self.config.timeout_seconds)

    async def close(self):
        await self._client.aclose()

    async def get_series_last(self, series_id: str) -> Optional[float]:
        if not self.config.api_key:
            return None
        params = {
            "series_id": series_id,
            "api_key": self.config.api_key,
            "file_type": "json",
            "sort_order": "desc",
            "observation_start": "1900-01-01",
        }
        attempt = 0
        while True:
            try:
                r = await self._client.get(FRED_BASE_URL, params=params)
                if r.status_code == 429 or 500 <= r.status_code < 600:
                    raise httpx.HTTPStatusError("retryable", request=r.request, response=r)
                r.raise_for_status()
                data = r.json()
                obs = data.get("observations", [])
                for item in obs:
                    v = item.get("value")
                    try:
                        fv = float(v)
                        return fv
                    except Exception:
                        continue
                return None
            except httpx.HTTPStatusError:
                attempt += 1
                if attempt > self.config.max_retries:
                    return None
                delay = min(
                    self.config.backoff_cap_seconds,
                    self.config.backoff_base_seconds * (self.config.backoff_factor ** (attempt - 1)),
                )
                # full jitter (approx; not adding randomness to keep simple)
                await asyncio.sleep(delay)
            except Exception:
                return None


    async def get_series_values(self, series_id: str, start_date: Optional[str] = None) -> Optional[List[float]]:
        if not self.config.api_key:
            return None
        params = {
            "series_id": series_id,
            "api_key": self.config.api_key,
            "file_type": "json",
        }
        if start_date:
            params["observation_start"] = start_date
        attempt = 0
        while True:
            try:
                r = await self._client.get(FRED_BASE_URL, params=params)
                if r.status_code == 429 or 500 <= r.status_code < 600:
                    raise httpx.HTTPStatusError("retryable", request=r.request, response=r)
                r.raise_for_status()
                data = r.json()
                obs = data.get("observations", [])
                values: List[float] = []
                for item in obs:
                    v = item.get("value")
                    try:
                        fv = float(v)
                        values.append(fv)
                    except Exception:
                        continue
                return values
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


async def get_macro_snapshot_values(client: FredClient) -> Dict[str, Optional[float]]:
    # Map IDs to FRED series (approximate/common proxies)
    # - 10Y rate: DGS10
    # - USD index alternative (trade-weighted): DTWEXBGS (Broad)
    # - Oil proxy (Brent/WTI blended): DCOILBRENTEU (Brent) as proxy
    # - IG OAS: BAMLCC0A0CM (ICE BofA US Corporate Master Option-Adjusted Spread) if accessible, else None
    # - M2 YoY: M2SL YoY computed requires time series; with single point fallback to None
    series_map = {
        "rate10y": "DGS10",
        "dxy_like": "DTWEXBGS",
        "brent_wti": "DCOILBRENTEU",
        "ig_oas": "BAMLCC0A0CM",
        # M2 YoY cannot be derived from single point reliably here; set None for now
        "m2_yoy": None,
    }

    result: Dict[str, Optional[float]] = {k: None for k in series_map.keys()}
    for key, sid in series_map.items():
        if sid is None:
            result[key] = None
            continue
        # pull last 10 years of data to enable percentile calc in the API layer
        start_date = (datetime.utcnow() - timedelta(days=365 * 10)).strftime("%Y-%m-%d")
        values = await client.get_series_values(sid, start_date=start_date)
        if values and len(values) > 0:
            result[key] = float(values[-1])
        else:
            result[key] = None
    return result


