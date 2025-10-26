from __future__ import annotations

from typing import Any, Dict, List

from ..clients.fmp import FMPClient


async def build_peerset(ticker: str, fmp: FMPClient, max_size: int = 12) -> List[Dict[str, Any]]:
    profile = await fmp.get_profile(ticker)
    industry = (profile or {}).get("industry")
    sector = (profile or {}).get("sector")

    # Try by industry first, fallback to sector
    peers = await fmp.stock_screener(industry=industry, limit=max_size + 1) if industry else None
    if not peers and sector:
        peers = await fmp.stock_screener(sector=sector, limit=max_size + 1)
    peers = peers or []

    # Filter out self and trim
    result: List[Dict[str, Any]] = []
    for p in peers:
        if p.get("symbol") and p["symbol"].upper() != ticker.upper():
            result.append({
                "ticker": p["symbol"],
                "name": p.get("companyName"),
                "market_cap": p.get("marketCap"),
                "sector": p.get("sector"),
                "industry": p.get("industry"),
            })
        if len(result) >= max_size:
            break
    return result




