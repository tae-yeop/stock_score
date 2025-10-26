from __future__ import annotations

from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta

from ..clients.fmp import FMPClient


# Sector ETF mapping (Sprint 7)
SECTOR_ETF_MAP = {
    "Technology": "XLK",
    "Healthcare": "XLV", 
    "Financials": "XLF",
    "Consumer Discretionary": "XLY",
    "Communication Services": "XLC",
    "Industrials": "XLI",
    "Consumer Staples": "XLP",
    "Energy": "XLE",
    "Utilities": "XLU",
    "Real Estate": "XLRE",
    "Materials": "XLB",
}


async def get_sector_etf_flow(sector: str, fmp: FMPClient) -> Dict[str, Any]:
    """Get ETF flow data for sector analysis (Sprint 7)"""
    etf_symbol = SECTOR_ETF_MAP.get(sector, "SPY")  # Default to SPY
    
    try:
        # Get ETF price data for flow approximation
        # In real implementation, would use actual flow data from providers
        profile = await fmp.get_company_profile(etf_symbol)
        
        if profile:
            # Approximate flow based on volume and price changes
            # This is a simplified approach - real implementation would need actual flow data
            volume_ma = 50000000  # Placeholder average volume
            current_volume = profile.get('volAvg', volume_ma)
            
            flow_z_score = (current_volume - volume_ma) / (volume_ma * 0.3) if volume_ma > 0 else 0
            flow_z_score = max(-3, min(3, flow_z_score))  # Clip to reasonable range
            
            # Convert to 0-100 score
            flow_score = 50 + (flow_z_score * 16.67)  # -3 -> 0, +3 -> 100
            
            return {
                "etf_symbol": etf_symbol,
                "sector": sector,
                "flow_score": round(flow_score, 1),
                "flow_z_score": round(flow_z_score, 2),
                "volume_vs_avg": round((current_volume / volume_ma - 1) * 100, 1) if volume_ma > 0 else 0,
                "interpretation": get_flow_interpretation(flow_score),
                "last_updated": datetime.now().strftime("%Y-%m-%d")
            }
    except Exception:
        pass
    
    # Fallback demo values
    demo_scores = {
        "Technology": 72.5,
        "Healthcare": 58.3,
        "Financials": 45.2,
        "Consumer Discretionary": 67.8,
        "Communication Services": 54.1,
        "Industrials": 61.4,
        "Consumer Staples": 39.7,
        "Energy": 78.9,
        "Utilities": 42.3,
        "Real Estate": 51.6,
        "Materials": 69.2,
    }
    
    flow_score = demo_scores.get(sector, 50.0)
    flow_z_score = (flow_score - 50) / 16.67
    
    return {
        "etf_symbol": etf_symbol,
        "sector": sector,
        "flow_score": flow_score,
        "flow_z_score": round(flow_z_score, 2),
        "volume_vs_avg": round(flow_z_score * 30, 1),  # Approximate volume change
        "interpretation": get_flow_interpretation(flow_score),
        "last_updated": datetime.now().strftime("%Y-%m-%d")
    }


def get_flow_interpretation(score: float) -> str:
    """Interpret ETF flow score"""
    if score >= 70:
        return "Strong Inflows"
    elif score >= 55:
        return "Moderate Inflows"
    elif score >= 45:
        return "Neutral"
    elif score >= 30:
        return "Moderate Outflows"
    else:
        return "Strong Outflows"


async def enhance_sector_policy_with_flow(ticker: str, sector: str, fmp: FMPClient) -> float:
    """Enhanced sector policy scoring with ETF flow (Sprint 7)"""
    try:
        # Get basic sector relative performance (existing logic)
        base_score = 50.0  # Placeholder - would use existing sector relative logic
        
        # Get ETF flow data
        flow_data = await get_sector_etf_flow(sector, fmp)
        flow_score = flow_data["flow_score"]
        
        # Combine base sector performance with flow
        # Flow gets 40% weight, sector performance gets 60%
        combined_score = (base_score * 0.6) + (flow_score * 0.4)
        
        return max(0, min(100, combined_score))
        
    except Exception:
        return 50.0  # Neutral fallback
