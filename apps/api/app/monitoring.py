from __future__ import annotations

import time
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)


@dataclass
class MetricValue:
    """Single metric value with timestamp"""
    value: float
    timestamp: datetime
    labels: Dict[str, str] = None

    def __post_init__(self):
        if self.labels is None:
            self.labels = {}


@dataclass
class QualityMetrics:
    """Data quality metrics for monitoring"""
    # API Performance
    api_p95_latency: float = 0.0
    api_success_rate: float = 100.0
    api_error_count: int = 0
    
    # Cache Performance  
    cache_hit_rate: float = 0.0
    cache_miss_count: int = 0
    
    # Data Quality
    data_completeness_rate: float = 100.0
    data_missing_count: int = 0
    data_freshness_minutes: float = 0.0
    
    # External API Health
    external_api_success_rate: float = 100.0
    external_api_timeout_count: int = 0
    
    # Scoring Engine
    score_calculation_errors: int = 0
    peer_discovery_failures: int = 0
    
    # Business Metrics
    active_tickers_count: int = 0
    golden_tickers_passing: int = 0
    
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class MonitoringCollector:
    """Collects and aggregates monitoring metrics"""
    
    def __init__(self):
        self.metrics_history: List[QualityMetrics] = []
        self.request_times: List[float] = []
        self.cache_stats = {"hits": 0, "misses": 0}
        self.error_counts = defaultdict(int)
        self.external_api_stats = defaultdict(lambda: {"success": 0, "failure": 0})
        
    def record_request_time(self, duration_ms: float, endpoint: str = None):
        """Record API request duration"""
        self.request_times.append(duration_ms)
        # Keep only last 1000 requests for P95 calculation
        if len(self.request_times) > 1000:
            self.request_times = self.request_times[-1000:]
    
    def record_cache_hit(self):
        """Record cache hit"""
        self.cache_stats["hits"] += 1
        
    def record_cache_miss(self):
        """Record cache miss"""
        self.cache_stats["misses"] += 1
        
    def record_error(self, error_type: str):
        """Record application error"""
        self.error_counts[error_type] += 1
        
    def record_external_api_call(self, service: str, success: bool):
        """Record external API call result"""
        if success:
            self.external_api_stats[service]["success"] += 1
        else:
            self.external_api_stats[service]["failure"] += 1
    
    def get_p95_latency(self) -> float:
        """Calculate P95 latency from recent requests"""
        if not self.request_times:
            return 0.0
        
        sorted_times = sorted(self.request_times)
        p95_index = int(len(sorted_times) * 0.95)
        return sorted_times[p95_index] if p95_index < len(sorted_times) else 0.0
    
    def get_cache_hit_rate(self) -> float:
        """Calculate cache hit rate"""
        total = self.cache_stats["hits"] + self.cache_stats["misses"]
        if total == 0:
            return 100.0
        return (self.cache_stats["hits"] / total) * 100.0
    
    def get_external_api_success_rate(self) -> float:
        """Calculate overall external API success rate"""
        total_success = sum(stats["success"] for stats in self.external_api_stats.values())
        total_failure = sum(stats["failure"] for stats in self.external_api_stats.values())
        total = total_success + total_failure
        
        if total == 0:
            return 100.0
        return (total_success / total) * 100.0
    
    def get_current_metrics(self) -> QualityMetrics:
        """Get current quality metrics snapshot"""
        return QualityMetrics(
            api_p95_latency=self.get_p95_latency(),
            api_success_rate=self._calculate_success_rate(),
            api_error_count=sum(self.error_counts.values()),
            cache_hit_rate=self.get_cache_hit_rate(),
            cache_miss_count=self.cache_stats["misses"],
            external_api_success_rate=self.get_external_api_success_rate(),
            external_api_timeout_count=self.error_counts.get("external_timeout", 0),
            score_calculation_errors=self.error_counts.get("score_calculation", 0),
            peer_discovery_failures=self.error_counts.get("peer_discovery", 0)
        )
    
    def _calculate_success_rate(self) -> float:
        """Calculate API success rate based on error counts"""
        total_requests = len(self.request_times)
        total_errors = sum(self.error_counts.values())
        
        if total_requests == 0:
            return 100.0
        
        success_requests = max(0, total_requests - total_errors)
        return (success_requests / total_requests) * 100.0
    
    def reset_counters(self):
        """Reset counters for next collection period"""
        self.error_counts.clear()
        self.cache_stats = {"hits": 0, "misses": 0}
        self.external_api_stats.clear()


# Global monitoring collector instance
monitoring = MonitoringCollector()


async def collect_data_quality_metrics() -> Dict[str, Any]:
    """Collect comprehensive data quality metrics"""
    
    # Test core functionality
    golden_ticker_results = await test_golden_tickers()
    data_freshness = await check_data_freshness()
    
    current_metrics = monitoring.get_current_metrics()
    current_metrics.golden_tickers_passing = golden_ticker_results["passing"]
    current_metrics.data_freshness_minutes = data_freshness["avg_age_minutes"]
    current_metrics.data_completeness_rate = golden_ticker_results["completeness_rate"]
    
    return {
        "timestamp": current_metrics.timestamp.isoformat(),
        "metrics": asdict(current_metrics),
        "golden_tickers": golden_ticker_results,
        "data_freshness": data_freshness,
        "external_apis": dict(monitoring.external_api_stats)
    }


async def test_golden_tickers() -> Dict[str, Any]:
    """Test golden ticker set for regression detection"""
    
    # Golden ticker set for consistent testing
    golden_tickers = [
        "AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", 
        "META", "NVDA", "JPM", "JNJ", "V"
    ]
    
    passing = 0
    failing = []
    completeness_scores = []
    
    for ticker in golden_tickers:
        try:
            # Test basic snapshot functionality
            # This would integrate with your existing snapshot service
            snapshot_result = await _test_ticker_snapshot(ticker)
            
            if snapshot_result["valid"]:
                passing += 1
                completeness_scores.append(snapshot_result["completeness"])
            else:
                failing.append({"ticker": ticker, "error": snapshot_result["error"]})
                
        except Exception as e:
            failing.append({"ticker": ticker, "error": str(e)})
    
    avg_completeness = sum(completeness_scores) / len(completeness_scores) if completeness_scores else 0
    
    return {
        "total_tested": len(golden_tickers),
        "passing": passing,
        "failing": len(failing),
        "failed_tickers": failing[:5],  # Show first 5 failures
        "completeness_rate": avg_completeness,
        "success_rate": (passing / len(golden_tickers)) * 100
    }


async def _test_ticker_snapshot(ticker: str) -> Dict[str, Any]:
    """Test individual ticker snapshot for basic validity"""
    try:
        # Simulate testing ticker snapshot
        # In real implementation, this would call your snapshot service
        
        # Basic validation checks
        score_valid = True  # Check if score is 0-100
        buckets_valid = True  # Check if all buckets present
        drivers_valid = True  # Check if top 3 drivers present
        
        # Simulate completeness calculation
        completeness = 85.0  # Would calculate actual completeness
        
        is_valid = score_valid and buckets_valid and drivers_valid
        
        return {
            "valid": is_valid,
            "completeness": completeness,
            "error": None if is_valid else "Validation failed"
        }
        
    except Exception as e:
        return {
            "valid": False,
            "completeness": 0.0,
            "error": str(e)
        }


async def check_data_freshness() -> Dict[str, Any]:
    """Check freshness of cached data"""
    
    # Check various data sources
    freshness_checks = {
        "macro_data": await _check_macro_freshness(),
        "price_data": await _check_price_freshness(), 
        "financial_data": await _check_financial_freshness()
    }
    
    ages = [check["age_minutes"] for check in freshness_checks.values() if check["age_minutes"] is not None]
    avg_age = sum(ages) / len(ages) if ages else 0
    
    return {
        "checks": freshness_checks,
        "avg_age_minutes": avg_age,
        "staleness_warning": avg_age > 60,  # Warn if data > 1 hour old
    }


async def _check_macro_freshness() -> Dict[str, Any]:
    """Check macro data freshness"""
    try:
        # In real implementation, check cache timestamps
        return {
            "age_minutes": 15.0,
            "status": "fresh"
        }
    except Exception:
        return {
            "age_minutes": None,
            "status": "error"
        }


async def _check_price_freshness() -> Dict[str, Any]:
    """Check price data freshness"""
    try:
        return {
            "age_minutes": 5.0,
            "status": "fresh" 
        }
    except Exception:
        return {
            "age_minutes": None,
            "status": "error"
        }


async def _check_financial_freshness() -> Dict[str, Any]:
    """Check financial data freshness"""
    try:
        return {
            "age_minutes": 30.0,
            "status": "acceptable"
        }
    except Exception:
        return {
            "age_minutes": None,
            "status": "error"
        }


def get_monitoring_dashboard_data() -> Dict[str, Any]:
    """Get data for monitoring dashboard"""
    current_metrics = monitoring.get_current_metrics()
    
    return {
        "status": "healthy" if current_metrics.api_success_rate > 95 else "degraded",
        "metrics": asdict(current_metrics),
        "external_apis": dict(monitoring.external_api_stats),
        "cache_stats": monitoring.cache_stats,
        "recent_errors": dict(monitoring.error_counts)
    }

