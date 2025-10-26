from __future__ import annotations

from typing import Dict, List, Optional, Any


# Sector-specific bucket weights (Sprint 7)
SECTOR_BUCKET_WEIGHTS = {
    "Technology": {
        "valuation": 0.15,
        "quality_profit": 0.20, 
        "growth": 0.25,          # Higher weight for growth
        "momentum_flow": 0.15,
        "solvency": 0.10,        # Lower weight (less debt-heavy)
        "shareholder_return": 0.10,
        "risk_flags": 0.05,
    },
    "Healthcare": {
        "valuation": 0.15,
        "quality_profit": 0.25,  # Higher weight for margins
        "growth": 0.20,
        "momentum_flow": 0.10,
        "solvency": 0.15,
        "shareholder_return": 0.10,
        "risk_flags": 0.05,
    },
    "Financials": {
        "valuation": 0.20,       # Book value important
        "quality_profit": 0.25,  # ROE/ROA critical
        "growth": 0.15,
        "momentum_flow": 0.15,
        "solvency": 0.20,        # Capital ratios crucial
        "shareholder_return": 0.05,
        "risk_flags": 0.00,      # Different risk metrics needed
    },
    "Consumer Discretionary": {
        "valuation": 0.15,
        "quality_profit": 0.20,
        "growth": 0.20,
        "momentum_flow": 0.20,   # Sentiment-driven
        "solvency": 0.15,
        "shareholder_return": 0.05,
        "risk_flags": 0.05,
    },
    "Consumer Staples": {
        "valuation": 0.20,       # Yield focus
        "quality_profit": 0.25,  # Stable margins
        "growth": 0.10,          # Lower growth expectations
        "momentum_flow": 0.10,
        "solvency": 0.15,
        "shareholder_return": 0.15, # Dividend focus
        "risk_flags": 0.05,
    },
    "Energy": {
        "valuation": 0.25,       # Commodity cycle driven
        "quality_profit": 0.20,
        "growth": 0.15,
        "momentum_flow": 0.15,   # Commodity price sensitivity
        "solvency": 0.20,        # Capital intensive
        "shareholder_return": 0.05,
        "risk_flags": 0.00,
    },
    "Industrials": {
        "valuation": 0.20,
        "quality_profit": 0.20,
        "growth": 0.20,
        "momentum_flow": 0.15,
        "solvency": 0.20,        # Capital intensive
        "shareholder_return": 0.05,
        "risk_flags": 0.00,
    },
    "Materials": {
        "valuation": 0.25,       # Cyclical valuation
        "quality_profit": 0.20,
        "growth": 0.15,
        "momentum_flow": 0.15,
        "solvency": 0.20,
        "shareholder_return": 0.05,
        "risk_flags": 0.00,
    },
    "Utilities": {
        "valuation": 0.20,
        "quality_profit": 0.25,  # Regulated returns
        "growth": 0.05,          # Low growth sector
        "momentum_flow": 0.10,
        "solvency": 0.15,
        "shareholder_return": 0.20, # Dividend yield focus
        "risk_flags": 0.05,
    },
    "Real Estate": {
        "valuation": 0.25,       # REITs - asset focused
        "quality_profit": 0.20,  # FFO margins
        "growth": 0.15,
        "momentum_flow": 0.10,
        "solvency": 0.15,
        "shareholder_return": 0.15, # Distribution yield
        "risk_flags": 0.00,
    },
}

# Default MVP weights for sectors not specified
DEFAULT_MVP_WEIGHTS = {
    "valuation": 0.15,
    "quality_profit": 0.20,
    "growth": 0.20,
    "momentum_flow": 0.15,
    "solvency": 0.15,
    "shareholder_return": 0.10,
    "risk_flags": 0.05,
}


def get_sector_weights(sector: str) -> Dict[str, float]:
    """Get sector-specific bucket weights (Sprint 7)"""
    # Normalize sector name
    sector_clean = sector.strip() if sector else ""
    
    # Return sector-specific weights or default
    weights = SECTOR_BUCKET_WEIGHTS.get(sector_clean, DEFAULT_MVP_WEIGHTS)
    
    # Ensure weights sum to 1.0
    total_weight = sum(weights.values())
    if total_weight > 0:
        normalized_weights = {k: v / total_weight for k, v in weights.items()}
    else:
        normalized_weights = DEFAULT_MVP_WEIGHTS
    
    return normalized_weights


def get_sector_specific_metrics(sector: str) -> Dict[str, Any]:
    """Get sector-specific metric preferences (Sprint 7)"""
    
    sector_metrics = {
        "Financials": {
            "preferred_metrics": ["roe", "roa", "book_value_multiple", "tier1_capital", "net_interest_margin"],
            "excluded_metrics": ["debt_to_ebitda"],  # Not applicable
            "special_ratios": {
                "efficiency_ratio": "lower_is_better",
                "loan_loss_provision": "lower_is_better"
            }
        },
        "Energy": {
            "preferred_metrics": ["enterprise_value_to_reserves", "finding_costs", "production_growth"],
            "commodity_sensitivity": True,
            "special_ratios": {
                "debt_to_ebitda": "energy_adjusted",  # Different thresholds
                "capex_intensity": "sector_relative"
            }
        },
        "Real Estate": {
            "preferred_metrics": ["ffo_multiple", "nav_discount", "occupancy_rate", "rent_growth"],
            "excluded_metrics": ["traditional_pe"],
            "special_ratios": {
                "debt_to_ebitda": "reit_adjusted",
                "distribution_coverage": "critical"
            }
        },
        "Utilities": {
            "preferred_metrics": ["regulated_returns", "rate_base_growth", "dividend_coverage"],
            "stability_focus": True,
            "special_ratios": {
                "regulatory_environment": "policy_dependent"
            }
        },
        "Technology": {
            "preferred_metrics": ["revenue_growth", "gross_margins", "r_and_d_intensity", "market_share"],
            "growth_focus": True,
            "special_ratios": {
                "rule_of_40": "growth_plus_profitability",
                "customer_acquisition_cost": "efficiency_metric"
            }
        }
    }
    
    return sector_metrics.get(sector, {
        "preferred_metrics": [],
        "excluded_metrics": [],
        "special_ratios": {}
    })


def calculate_sector_adjusted_score(
    bucket_scores: Dict[str, float], 
    sector: str, 
    use_sector_weights: bool = True
) -> float:
    """Calculate total score using sector-specific weights (Sprint 7)"""
    
    if not use_sector_weights:
        # Use default MVP weights
        weights = DEFAULT_MVP_WEIGHTS
    else:
        weights = get_sector_weights(sector)
    
    # Calculate weighted score
    total_score = 0.0
    weight_sum = 0.0
    
    for bucket, score in bucket_scores.items():
        if bucket in weights and score is not None:
            weight = weights[bucket]
            total_score += score * weight
            weight_sum += weight
    
    # Normalize by actual weight sum (in case some buckets are missing)
    if weight_sum > 0:
        final_score = total_score / weight_sum
    else:
        # Fallback to simple average
        valid_scores = [s for s in bucket_scores.values() if s is not None]
        final_score = sum(valid_scores) / len(valid_scores) if valid_scores else 0.0
    
    return max(0.0, min(100.0, final_score))


def get_sector_comparison_peers(sector: str, exclude_ticker: str = None) -> List[str]:
    """Get sector-specific comparison peers (Sprint 7)"""
    
    # Sector benchmark tickers for comparison
    sector_benchmarks = {
        "Technology": ["AAPL", "MSFT", "GOOGL", "AMZN", "META", "TSLA", "NVDA", "CRM"],
        "Healthcare": ["JNJ", "PFE", "UNH", "ABBV", "TMO", "DHR", "BMY", "MRK"],
        "Financials": ["JPM", "BAC", "WFC", "GS", "MS", "C", "USB", "PNC"],
        "Consumer Discretionary": ["AMZN", "HD", "MCD", "NKE", "SBUX", "LOW", "TJX", "F"],
        "Consumer Staples": ["PG", "KO", "PEP", "WMT", "COST", "CL", "GIS", "KMB"],
        "Energy": ["XOM", "CVX", "COP", "EOG", "SLB", "PSX", "VLO", "KMI"],
        "Industrials": ["BA", "HON", "UPS", "CAT", "GE", "MMM", "LMT", "RTX"],
        "Materials": ["LIN", "APD", "SHW", "DD", "ECL", "PPG", "NEM", "FCX"],
        "Utilities": ["NEE", "SO", "D", "DUK", "AEP", "EXC", "XEL", "ES"],
        "Real Estate": ["AMT", "PLD", "CCI", "EQIX", "PSA", "EQR", "AVB", "ESS"],
    }
    
    peers = sector_benchmarks.get(sector, [])
    
    # Remove the ticker itself from peers
    if exclude_ticker:
        peers = [p for p in peers if p != exclude_ticker.upper()]
    
    return peers[:10]  # Limit to top 10 peers


def get_sector_weight_explanation(sector: str) -> Dict[str, str]:
    """Get explanations for sector-specific weights (Sprint 7)"""
    
    explanations = {
        "Technology": {
            "growth": "Tech companies valued primarily on growth potential and market expansion",
            "quality_profit": "High margins essential for sustainable competitive advantage",
            "solvency": "Lower weight as tech companies typically have strong balance sheets"
        },
        "Financials": {
            "quality_profit": "ROE and efficiency ratios are core profitability measures",
            "solvency": "Capital adequacy and regulatory ratios are critical for banks",
            "risk_flags": "Traditional accruals less relevant; credit risk metrics more important"
        },
        "Utilities": {
            "shareholder_return": "Dividend yield and coverage are key investment drivers",
            "growth": "Lower growth expectations in regulated utility sector",
            "quality_profit": "Stable, regulated returns are valued over growth"
        },
        "Energy": {
            "valuation": "Commodity cycle drives valuation multiples significantly",
            "solvency": "Capital-intensive operations require strong balance sheets"
        }
    }
    
    return explanations.get(sector, {
        "default": "Standard weighting approach balancing growth, quality, and value factors"
    })
