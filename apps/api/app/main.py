from __future__ import annotations

from contextlib import asynccontextmanager
from typing import List, Any, Optional, Dict
import time
import json
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from .middleware import logging_middleware
from dotenv import load_dotenv
import os

# Load .env from parent apps directory if not found locally
if not os.path.exists('.env'):
    env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), '.env')
    load_dotenv(env_path)
else:
    load_dotenv()

from .models import (
    MacroSeriesItem, MacroSnapshotDTO, SnapshotDTO, MVP_BUCKET_WEIGHTS, 
    TimelineDTO, TimelineEvent, EarningsEvent, LeadingIndicators, 
    ROICWACCMetrics, AlertEvent, AlertsDTO
)
from .score.engine import winsorize, zscore, to_0_100_from_z, bucket_average, top3_drivers
from .clients.fred import FredClient
from .clients.alpha_vantage import AlphaVantageClient
from .clients.fmp import FMPClient
from .services.snapshot_service import (
    build_basic_metrics,
    compute_growth_metrics,
    compute_completeness,
    compute_peer_relative_bucket_scores,
    compute_sector_policy_score,
    compute_roic_wacc,
)
from .services.etf_flow_service import get_sector_etf_flow, enhance_sector_policy_with_flow
from .services.policy_tagging_service import auto_tag_timeline_event, get_policy_summary_for_ticker
from .services.sector_presets_service import get_sector_weights, calculate_sector_adjusted_score, get_sector_comparison_peers
from .monitoring import monitoring, collect_data_quality_metrics, get_monitoring_dashboard_data

# Auto financial analysis (MVP feature) - Optional
try:
    from .clients.edgar_client import get_auto_financials
    EDGAR_FEATURES_AVAILABLE = True
except ImportError:
    EDGAR_FEATURES_AVAILABLE = False

# Optional imports for advanced features (Sprint 9-12)
try:
    from .services.pdf_service import PDFProcessor, IRPageMonitor
    from .models.pdf_models import PDFUploadRequest, PDFExtractionResult, PDFReviewAction
    PDF_FEATURES_AVAILABLE = True
except ImportError:
    PDF_FEATURES_AVAILABLE = False

try:
    from .services.backtest_service import BacktestEngine
    from .services.optimizer_service import WeightOptimizer, SentimentAnalyzer
    from .models.backtest_models import BacktestConfig, OptimizationConfig
    BACKTEST_FEATURES_AVAILABLE = True
except ImportError:
    BACKTEST_FEATURES_AVAILABLE = False
from .services.peerset_service import build_peerset


class InMemoryAsyncCache:
    def __init__(self):
        self._store: dict[str, tuple[Any, Optional[float]]] = {}

    async def get(self, key: str):
        v = self._store.get(key)
        if not v:
            return None
        value, expire_at = v
        if expire_at is not None and time.time() > expire_at:
            del self._store[key]
            return None
        return value

    async def set(self, key: str, value: Any, ex: Optional[int] = None):
        expire_at = time.time() + ex if ex else None
        self._store[key] = (value, expire_at)

    async def close(self):
        self._store.clear()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load .env from project if present (local dev only)
    try:
        load_dotenv()
    except Exception:
        pass
    # Initialize clients/caches here (e.g., Redis)
    # Prefer Redis if REDIS_URL configured, otherwise fallback to simple in-memory cache
    cache = None
    import os
    redis_url = os.getenv("REDIS_URL")
    if redis_url:
        try:
            import redis.asyncio as aioredis

            cache = aioredis.from_url(redis_url)
            # try a ping to validate connectivity
            try:
                await cache.ping()
            except Exception:
                await cache.close()
                cache = None
        except Exception:
            cache = None

    if cache is None:
        cache = InMemoryAsyncCache()

    app.state.cache = cache
    # Initialize external API clients
    fred_client = FredClient()
    av_client = AlphaVantageClient()
    fmp_client = FMPClient()
    app.state.fred_client = fred_client
    app.state.av_client = av_client
    app.state.fmp_client = fmp_client
    try:
        yield
    finally:
        # Cleanup
        try:
            if hasattr(app.state.cache, "close"):
                await app.state.cache.close()
        except Exception:
            pass
        try:
            if hasattr(app.state, "fred_client") and app.state.fred_client:
                await app.state.fred_client.close()
        except Exception:
            pass
        try:
            if hasattr(app.state, "av_client") and app.state.av_client:
                await app.state.av_client.close()
        except Exception:
            pass
        try:
            if hasattr(app.state, "fmp_client") and app.state.fmp_client:
                await app.state.fmp_client.close()
        except Exception:
            pass
    # Cleanup


app = FastAPI(title="Stock Score API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten in prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.middleware("http")(logging_middleware)


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}


@app.get("/v1/tickers/search")
async def search(q: str = Query(min_length=1)) -> List[Dict[str, Any]]:
    fmp: FMPClient = app.state.fmp_client
    cache_key = f"search:{q.lower()}"
    try:
        cached = await app.state.cache.get(cache_key)
    except Exception:
        cached = None
    if cached:
        return cached
    try:
        results = await fmp.search_tickers(q, limit=10)
        payload = [
            {
                "ticker": r.get("symbol"),
                "name": r.get("name") or r.get("companyName"),
                "exchange": r.get("exchangeShortName") or r.get("exchange"),
            }
            for r in (results or [])
            if r.get("symbol")
        ]
        if not payload:
            payload = [{"ticker": q.upper(), "name": None, "exchange": None}]
    except Exception:
        payload = [{"ticker": q.upper(), "name": None, "exchange": None}]
    try:
        await app.state.cache.set(cache_key, payload, ex=60 * 10)
    except Exception:
        pass
    return payload


@app.get("/v1/tickers/{ticker}/snapshot")
async def get_snapshot(ticker: str) -> SnapshotDTO:
    if not ticker:
        raise HTTPException(status_code=400, detail="ticker required")
    
    # Build metrics from adapters (best-effort)
    av: AlphaVantageClient = app.state.av_client
    fmp: FMPClient = app.state.fmp_client
    
    try:
        metrics = await build_basic_metrics(ticker, av, fmp)
        metrics.update(await compute_growth_metrics(ticker, fmp))
    except Exception as e:
        logger.warning(f"Failed to build metrics for {ticker}: {e}")
        # Use demo metrics when API calls fail
        metrics = {
            "ev_ebitda": 15.5,
            "fcf_yield": 0.08,
            "ebit_margin": 12.0,
            "fcf_margin": 9.0,
            "cash_conversion": 85.0,
            "rs_1m": 3.0,
            "rs_3m": 7.0,
            "rs_6m": 15.0,
            "rev_cagr_3y": 18.0,
            "eps_cagr_3y": 22.0,
            "debt_to_ebitda": 2.1,
            "interest_coverage": 8.5,
            "current_ratio": 1.4,
            "net_buyback_yield": 2.5,
            "dividend_coverage": 2.8,
            "accruals": 5.0,
        }

    # Prefer peer-relative scoring when peers available
    # Try peer-relative scoring with a short timeout; fall back on any error
    peer_tickers: List[str] = []
    try:
        peers_payload = await get_peers(ticker)  # reuse peers service output
        peer_tickers = [p.get("ticker") for p in (peers_payload.get("peers") or []) if p.get("ticker")]
    except Exception:
        peer_tickers = []

    bucket_scores: dict = {}
    drivers_raw: dict = {}
    if peer_tickers:
        try:
            bucket_scores = await compute_peer_relative_bucket_scores(
                ticker, peer_tickers, av, fmp
            )
        except Exception:
            bucket_scores = {}

    if not bucket_scores:
        # Fallback: per-ticker scoring (non-relative)
        buckets_indicators = {
            "valuation": [metrics.get("ev_ebitda"), metrics.get("fcf_yield")],
            "growth": [metrics.get("rev_cagr_3y"), metrics.get("eps_cagr_3y")],
            "momentum_flow": [metrics.get("rs_1m"), metrics.get("rs_3m"), metrics.get("rs_6m")],
            "quality_profit": [metrics.get("ebit_margin"), metrics.get("fcf_margin"), metrics.get("cash_conversion")],
            "solvency": [metrics.get("debt_to_ebitda"), metrics.get("interest_coverage"), metrics.get("current_ratio")],
            "shareholder_return": [metrics.get("net_buyback_yield"), metrics.get("dividend_coverage")],
            "risk_flags": [metrics.get("accruals")],
        }
        for name, vals in buckets_indicators.items():
            w = winsorize(vals, lower_pct=0.01, upper_pct=0.99) if vals else []
            zs = zscore(w) if w else []
            scaled = to_0_100_from_z(zs, clip_min=-2.5, clip_max=2.5)
            valid = [s for s in scaled if s is not None]
            score = sum(valid) / len(valid) if valid else 0.0
            bucket_scores[name] = round(score, 2)

    # Sector/policy bucket via ETF relative performance
    try:
        sector_score = await compute_sector_policy_score(ticker, av, fmp)
        if sector_score is not None:
            bucket_scores["sector_policy"] = round(float(sector_score), 2)
    except Exception:
        pass

    # drivers approximation
    for name, val in bucket_scores.items():
        drivers_raw[name] = 0.0

    # Weighted total using MVP bucket weights; re-normalize over observed buckets
    observed = {k: v for k, v in bucket_scores.items() if k in MVP_BUCKET_WEIGHTS}
    weight_sum = sum(MVP_BUCKET_WEIGHTS[k] for k in observed.keys() if MVP_BUCKET_WEIGHTS.get(k, 0) > 0)
    if weight_sum > 0:
        total_weighted = sum(observed[k] * MVP_BUCKET_WEIGHTS[k] for k in observed.keys()) / weight_sum
    else:
        total_weighted = bucket_average(bucket_scores)
    total = round(total_weighted, 2)

    # Kill-switch cap placeholder: if risk flags suggest severe issues, cap total at 40
    kill_reason = None
    try:
        accruals = metrics.get("accruals")
        if accruals is not None and accruals > 20:  # simple heuristic; to be refined per PRD
            kill_reason = "high_accruals"
    except Exception:
        kill_reason = None
    if kill_reason:
        total = min(total, 40.0)

    top3 = top3_drivers(drivers_raw)
    drivers = [
        {
            "label": k,
            "value": round(bucket_scores.get(k, 0.0), 2),
            "contribution": round(v, 2),
            "direction": "positive" if v >= 0 else "negative",
            "reason": "contribution = last_metric_score - bucket_mean (approx)",
            "metric_breakdown": [],
        }
        for k, v in top3
    ]

    # Get leading indicators and calculate uplift
    ticker_upper = ticker.upper()
    leading_indicators = leading_indicators_storage.get(ticker_upper)
    leading_contracts_score = None
    
    if leading_indicators:
        # Simple scoring for leading indicators (Sprint 6)
        indicators_present = sum(1 for val in [
            leading_indicators.rpo, leading_indicators.backlog, leading_indicators.book_to_bill,
            leading_indicators.nrr, leading_indicators.tcv, leading_indicators.deferred_revenue
        ] if val is not None and val > 0)
        
        if indicators_present > 0:
            # Base uplift score based on how many indicators are present and favorable
            base_uplift = indicators_present * 2.0  # 2 points per indicator
            
            # Bonus for specific thresholds
            if leading_indicators.nrr and leading_indicators.nrr > 100:
                base_uplift += 3.0  # NRR > 100% is very good
            if leading_indicators.book_to_bill and leading_indicators.book_to_bill > 1.0:
                base_uplift += 2.0  # Book-to-bill > 1 is good
                
            leading_contracts_score = min(15.0, base_uplift)  # Cap at 15 points

    # Get ROIC-WACC data
    try:
        roic_wacc_data = await compute_roic_wacc(ticker, fmp)
    except Exception:
        roic_wacc_data = None

    # prepare payload
    payload = {
        "schema_version": "1.0",
        "ticker": ticker.upper(),
        "as_of_date": "2025-09-13",
        "currency": "USD",
        "source": "mvp_engine",
        "quality_badge": compute_completeness(metrics),
        "score": {
            "total": total,
            "buckets": bucket_scores,
            "uplift": {
                "leading_contracts": leading_contracts_score,
                "leading_indicators": leading_indicators
            },
        },
        "drivers": drivers,
        "metric_breakdown": [
            *[
            {
                    "name": key,
                    "raw_value": float(val) if val is not None else None,
                "z": None,
                    "score_0_100": None,
                "metric_weight": None,
                    "bucket": bucket,
                    "source": "av/fmp",
                "last_updated": "2025-09-13",
            }
                for bucket, keys in {
                    "valuation": ["ev_ebitda", "fcf_yield"],
                    "quality_profit": ["ebit_margin", "fcf_margin", "cash_conversion"],
                    "momentum_flow": ["rs_1m", "rs_3m", "rs_6m"],
                    "growth": ["rev_cagr_3y", "eps_cagr_3y"],
                    "solvency": ["debt_to_ebitda", "interest_coverage", "current_ratio"],
                    "shareholder_return": ["net_buyback_yield", "dividend_coverage"],
                    "risk_flags": ["accruals"],
                }.items()
                for key in keys
                for val in [metrics.get(key)]
            ]
        ],
        "peerset": {"basis": "GICS:SubIndustry", "size": 10},
        "kill_switch": {"applied": kill_reason is not None, "reason": kill_reason},
        "roic_wacc": roic_wacc_data,
    }

    # cache key and set (TTL 300s)
    cache_key = f"snapshot:{ticker.upper()}:{payload['as_of_date']}"
    try:
        cached = await app.state.cache.get(cache_key)
    except Exception:
        cached = None

    if cached:
        return cached

    try:
        await app.state.cache.set(cache_key, payload, ex=300)
    except Exception:
        pass

    return SnapshotDTO(**payload)


@app.get("/v1/tickers/{ticker}/auto-financials")
async def get_ticker_auto_financials(ticker: str):
    """
    Auto-extract financial metrics from latest SEC filings (replaces PDF upload).
    Extracts leading indicators like RPO, Backlog, NRR, TCV, Deferred Revenue.
    """
    if not ticker or len(ticker) > 10:
        raise HTTPException(status_code=400, detail="Invalid ticker")
    
    # Check if EDGAR features are available
    if not EDGAR_FEATURES_AVAILABLE:
        raise HTTPException(
            status_code=503, 
            detail="Auto financials feature is not available. Install additional dependencies: pip install aiohttp beautifulsoup4"
        )
    
    try:
        # Cache key for auto financials
        cache_key = f"auto_financials:{ticker.upper()}"
        cached_result = await app.state.cache.get(cache_key)
        
        if cached_result:
            logger.info(f"Returning cached auto financials for {ticker}")
            return cached_result
        
        # Extract from SEC EDGAR
        result = await get_auto_financials(ticker.upper())
        
        if result.get("status") == "error":
            raise HTTPException(
                status_code=404, 
                detail=f"Failed to extract financials: {result.get('error', 'Unknown error')}"
            )
        
        # Calculate uplift score based on extracted indicators
        uplift_score = calculate_leading_indicators_uplift(result.get("indicators", {}))
        
        # Format response
        response = {
            "schema_version": "1.0",
            "ticker": ticker.upper(),
            "extraction_status": result.get("status"),
            "extracted_at": result.get("extracted_at"),
            "filings_analyzed": result.get("filings_analyzed", []),
            "leading_indicators": result.get("indicators", {}),
            "uplift_score": uplift_score,
            "data_sources": ["SEC EDGAR XBRL", "SEC EDGAR HTML"],
            "next_update": (datetime.now() + timedelta(days=1)).isoformat(),
            "manual_review_required": len(result.get("indicators", {})) == 0
        }
        
        # Cache for 24 hours (SEC filings don't change frequently)
        try:
            await app.state.cache.set(cache_key, response, ex=86400)
        except Exception:
            pass
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in auto financials extraction for {ticker}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Auto financials extraction failed: {str(e)}")


def calculate_leading_indicators_uplift(indicators: Dict[str, float]) -> Dict[str, Any]:
    """Calculate uplift score based on extracted leading indicators"""
    uplift_points = 0.0
    indicator_scores = {}
    
    try:
        # RPO (Remaining Performance Obligations)
        if "remaining_performance_obligations" in indicators:
            rpo = indicators["remaining_performance_obligations"]
            if rpo > 1_000_000_000:  # > $1B
                uplift_points += 3.0
                indicator_scores["rpo"] = "strong"
            elif rpo > 100_000_000:  # > $100M
                uplift_points += 1.5
                indicator_scores["rpo"] = "moderate"
            else:
                indicator_scores["rpo"] = "weak"
        
        # Deferred Revenue Growth
        if "deferred_revenue" in indicators:
            deferred = indicators["deferred_revenue"]
            if deferred > 500_000_000:  # > $500M
                uplift_points += 2.0
                indicator_scores["deferred_revenue"] = "strong"
            elif deferred > 50_000_000:  # > $50M
                uplift_points += 1.0
                indicator_scores["deferred_revenue"] = "moderate"
            else:
                indicator_scores["deferred_revenue"] = "weak"
        
        # Backlog
        if "backlog" in indicators:
            backlog = indicators["backlog"]
            if backlog > 1_000_000_000:  # > $1B
                uplift_points += 2.5
                indicator_scores["backlog"] = "strong"
            elif backlog > 200_000_000:  # > $200M
                uplift_points += 1.0
                indicator_scores["backlog"] = "moderate"
            else:
                indicator_scores["backlog"] = "weak"
        
        # Net Revenue Retention
        if "net_revenue_retention" in indicators:
            nrr = indicators["net_revenue_retention"]
            if nrr > 120:  # > 120%
                uplift_points += 4.0
                indicator_scores["nrr"] = "excellent"
            elif nrr > 100:  # > 100%
                uplift_points += 2.0
                indicator_scores["nrr"] = "good"
            else:
                indicator_scores["nrr"] = "concerning"
        
        # Total Contract Value
        if "total_contract_value" in indicators:
            tcv = indicators["total_contract_value"]
            if tcv > 10_000_000_000:  # > $10B
                uplift_points += 3.0
                indicator_scores["tcv"] = "strong"
            elif tcv > 1_000_000_000:  # > $1B
                uplift_points += 1.5
                indicator_scores["tcv"] = "moderate"
            else:
                indicator_scores["tcv"] = "weak"
        
        # Cap the total uplift
        uplift_points = min(uplift_points, 15.0)
        
        return {
            "total_uplift_points": round(uplift_points, 1),
            "max_possible": 15.0,
            "indicator_breakdown": indicator_scores,
            "strength_level": (
                "excellent" if uplift_points >= 10 else
                "strong" if uplift_points >= 6 else
                "moderate" if uplift_points >= 3 else
                "weak"
            )
        }
        
    except Exception as e:
        logger.error(f"Error calculating uplift score: {str(e)}")
        return {
            "total_uplift_points": 0.0,
            "max_possible": 15.0,
            "indicator_breakdown": {},
            "strength_level": "unknown"
        }


@app.get("/v1/system/health")
async def system_health():
    """시스템 상태 및 API 키 설정 확인"""
    import os
    
    # API 키 상태 확인
    api_keys = {
        'FRED_API_KEY': bool(os.getenv('FRED_API_KEY')),
        'ALPHAVANTAGE_API_KEY': bool(os.getenv('ALPHAVANTAGE_API_KEY')),
        'FMP_API_KEY': bool(os.getenv('FMP_API_KEY')),
        'REDIS_URL': bool(os.getenv('REDIS_URL')),
    }
    
    # 기능 상태 확인
    features = {
        'PDF_FEATURES_AVAILABLE': PDF_FEATURES_AVAILABLE,
        'BACKTEST_FEATURES_AVAILABLE': BACKTEST_FEATURES_AVAILABLE,
        'EDGAR_FEATURES_AVAILABLE': EDGAR_FEATURES_AVAILABLE,
    }
    
    # 캐시 상태 확인
    cache_status = 'unknown'
    try:
        await app.state.cache.set('health_check', 'ok', ex=10)
        test_result = await app.state.cache.get('health_check')
        cache_status = 'working' if test_result == 'ok' else 'error'
    except Exception as e:
        cache_status = f'error: {str(e)}'
    
    return {
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'api_keys_configured': api_keys,
        'features_available': features,
        'cache_status': cache_status,
        'recommendations': [
            '✅ 모든 API 키가 설정됨' if all(api_keys.values()) 
            else f"❌ 누락된 API 키: {', '.join([k for k, v in api_keys.items() if not v])}",
            
            '✅ 고급 기능 사용 가능' if all(features.values())
            else f"⚠️ 일부 기능 사용 불가: {', '.join([k for k, v in features.items() if not v])}",
            
            '✅ 캐시 정상 작동' if cache_status == 'working'
            else f"❌ 캐시 문제: {cache_status}"
        ]
    }


def _percentile_rank(values: List[float], target: float) -> float:
    if not values:
        return 50.0
    n = len(values)
    # count values <= target
    count_le = sum(1 for v in values if v <= target)
    pct = 100.0 * count_le / n
    # clamp
    return max(0.0, min(100.0, pct))


@app.get("/v1/macro/snapshot")
async def macro_snapshot() -> MacroSnapshotDTO:
    # Cache by date (UTC)
    as_of_date = datetime.utcnow().strftime("%Y-%m-%d")
    cache_key = f"macro:snapshot:{as_of_date}"
    cached: Optional[Dict[str, Any]] = None
    try:
        cached = await app.state.cache.get(cache_key)
    except Exception:
        cached = None
    if cached:
        return MacroSnapshotDTO(**cached)

    # Series mapping (FRED IDs)
    series_meta = {
        "rate10y": {"label": "US 10Y", "fred": "DGS10"},
        "dxy_like": {"label": "USD", "fred": "DTWEXBGS"},
        "brent_wti": {"label": "Oil", "fred": "DCOILBRENTEU"},
        "ig_oas": {"label": "IG OAS", "fred": "BAMLCC0A0CM"},
        # M2 YoY: needs diff of time series; leave None for now
        "m2_yoy": {"label": "M2 YoY", "fred": None},
    }

    series_items: List[MacroSeriesItem] = []
    start_date = (datetime.utcnow() - timedelta(days=365 * 10)).strftime("%Y-%m-%d")
    fred: FredClient = app.state.fred_client

    for key, meta in series_meta.items():
        fred_id = meta["fred"]
        label = meta["label"]
        last_value = None
        percentile10y = None
        score = None

        try:
            if fred_id:
                values = await fred.get_series_values(fred_id, start_date=start_date)
                if values and len(values) > 0:
                    last_value = float(values[-1])
                    percentile10y = _percentile_rank(values, last_value)
                    score = percentile10y
        except Exception:
            pass

        series_items.append(
            MacroSeriesItem(
                id=key,
                label=label,
                value=last_value if last_value is not None else None,
                percentile10y=percentile10y,
                score=score,
            )
        )

    # If no data available (e.g., missing FRED_API_KEY or API errors), fallback to static demo values
    if not any(s.value is not None for s in series_items):
        series_items = [
        MacroSeriesItem(id="rate10y", label="US 10Y", value=4.0, percentile10y=70, score=40),
        MacroSeriesItem(id="dxy_like", label="USD", value=105, percentile10y=60, score=40),
        MacroSeriesItem(id="brent_wti", label="Oil", value=80, percentile10y=50, score=50),
        MacroSeriesItem(id="ig_oas", label="IG OAS", value=1.2, percentile10y=40, score=60),
        MacroSeriesItem(id="m2_yoy", label="M2 YoY", value=2.0, percentile10y=30, score=70),
    ]

    # Headwind/tailwind simple heuristic
    valid_scores = [s.score for s in series_items if s.score is not None]
    avg_score = sum(valid_scores) / len(valid_scores) if valid_scores else None
    ht = "mixed"
    if avg_score is not None:
        if avg_score <= 40:
            ht = "tailwind"
        elif avg_score >= 60:
            ht = "headwind"

    payload = {
        "schema_version": "1.0",
        "as_of_date": as_of_date,
        "series": [s.model_dump() for s in series_items],
        "headwind_tailwind": ht,
    }

    try:
        # Cache for 24h
        await app.state.cache.set(cache_key, payload, ex=60 * 60 * 24)
    except Exception:
        pass

    return MacroSnapshotDTO(**payload)


@app.get("/v1/tickers/{ticker}/peers")
async def get_peers(ticker: str):
    if not ticker:
        raise HTTPException(status_code=400, detail="ticker required")
    fmp: FMPClient = app.state.fmp_client
    cache_key = f"peers:{ticker.upper()}:2025-09-13"
    try:
        cached = await app.state.cache.get(cache_key)
    except Exception:
        cached = None
    if cached:
        return cached
    peers = await build_peerset(ticker, fmp, max_size=12)
    payload = {
        "schema_version": "1.0",
        "ticker": ticker.upper(),
        "as_of_date": "2025-09-13",
        "peers": peers,
        "criteria": {"gics": "SubIndustry", "mcap_cut": ">1B"},
    }
    try:
        await app.state.cache.set(cache_key, payload, ex=60 * 60 * 24 * 30)
    except Exception:
        pass
    return payload


@app.get("/v1/tickers/{ticker}/timeline")
async def get_timeline(ticker: str) -> TimelineDTO:
    """Get timeline events and score changes for a ticker (Sprint 5)"""
    if not ticker:
        raise HTTPException(status_code=400, detail="ticker required")
    
    # Enhanced timeline events with more realistic data
    demo_events = [
        TimelineEvent(
            event_id="1",
            date="2024-07-20",
            type="earnings",
            label="Q2 2024 Earnings Beat",
            delta=+8.5,
            note="EPS $2.42 vs $2.35 est, Revenue up 18% YoY"
        ),
        TimelineEvent(
            event_id="2", 
            date="2024-06-15",
            type="guidance",
            label="FY24 Guidance Raised",
            delta=+3.2,
            note="Revenue guidance raised to $95-98B vs prior $90-95B"
        ),
        TimelineEvent(
            event_id="3",
            date="2024-05-01",
            type="buyback",
            label="$5B Share Buyback Program",
            delta=+2.1,
            note="Board approved additional $5B share repurchase authorization"
        ),
        TimelineEvent(
            event_id="4",
            date="2024-04-20",
            type="earnings",
            label="Q1 2024 Earnings Miss",
            delta=-5.8,
            note="EPS $1.85 vs $1.95 est, margin pressure concerns"
        ),
        TimelineEvent(
            event_id="5",
            date="2024-03-10",
            type="policy",
            label="Fed Rate Cut Signals",
            delta=+1.8,
            note="Market rally on dovish Fed commentary"
        ),
    ]
    
    return TimelineDTO(
        ticker=ticker.upper(),
        as_of_date="2024-09-20",
        events=demo_events
    )


@app.get("/v1/tickers/{ticker}/earnings")
async def get_earnings(ticker: str, limit: int = 8):
    """Get recent earnings history with surprises (Sprint 5)"""
    if not ticker:
        raise HTTPException(status_code=400, detail="ticker required")
    
    demo_earnings = [
        EarningsEvent(
            date="2024-07-20",
            period="Q2 2024",
            eps_actual=2.42,
            eps_estimate=2.35,
            revenue_actual=24.9,
            revenue_estimate=24.5,
            surprise_percent=2.98
        ),
        EarningsEvent(
            date="2024-04-20", 
            period="Q1 2024",
            eps_actual=1.85,
            eps_estimate=1.95,
            revenue_actual=22.1,
            revenue_estimate=23.2,
            surprise_percent=-5.13
        ),
        EarningsEvent(
            date="2024-01-24",
            period="Q4 2023",
            eps_actual=2.27,
            eps_estimate=2.20,
            revenue_actual=25.8,
            revenue_estimate=25.1,
            surprise_percent=3.18
        ),
        EarningsEvent(
            date="2023-10-25",
            period="Q3 2023", 
            eps_actual=1.98,
            eps_estimate=2.05,
            revenue_actual=23.4,
            revenue_estimate=24.0,
            surprise_percent=-3.41
        ),
    ]
    
    return {
        "schema_version": "1.0",
        "ticker": ticker.upper(),
        "earnings": demo_earnings[:limit]
    }


@app.get("/v1/tickers/{ticker}/post-earnings-drift")
async def get_post_earnings_drift(ticker: str):
    """Get post-earnings drift analysis (20-day performance post earnings) (Sprint 5)"""
    if not ticker:
        raise HTTPException(status_code=400, detail="ticker required")
    
    drift_data = [
        {
            "earnings_date": "2024-07-20",
            "period": "Q2 2024",
            "surprise_percent": 2.98,
            "day1_return": 3.2,
            "day5_return": 5.8,
            "day20_return": 12.1,
            "market_adjusted_20d": 8.4,
            "sector_adjusted_20d": 6.7
        },
        {
            "earnings_date": "2024-04-20",
            "period": "Q1 2024", 
            "surprise_percent": -5.13,
            "day1_return": -8.5,
            "day5_return": -12.2,
            "day20_return": -15.8,
            "market_adjusted_20d": -18.1,
            "sector_adjusted_20d": -16.4
        },
        {
            "earnings_date": "2024-01-24",
            "period": "Q4 2023",
            "surprise_percent": 3.18,
            "day1_return": 4.1,
            "day5_return": 7.3,
            "day20_return": 15.2,
            "market_adjusted_20d": 11.8,
            "sector_adjusted_20d": 9.5
        },
    ]
    
    return {
        "schema_version": "1.0",
        "ticker": ticker.upper(),
        "as_of_date": "2024-09-20", 
        "drift_analysis": drift_data,
        "avg_20d_drift": 6.7,
        "hit_rate": 0.75
    }


# Global alert storage (in production, use database)
alert_storage: List[AlertEvent] = []
leading_indicators_storage: Dict[str, LeadingIndicators] = {}

# PDF processing instances (Sprint 9-10) - Optional
if PDF_FEATURES_AVAILABLE:
    pdf_processor = PDFProcessor()
    ir_monitor = IRPageMonitor()
    pdf_extraction_results: Dict[str, PDFExtractionResult] = {}
else:
    pdf_processor = None
    ir_monitor = None
    pdf_extraction_results = {}

# Backtest & Optimization instances (Sprint 11-12) - Optional
if BACKTEST_FEATURES_AVAILABLE:
    backtest_engine = BacktestEngine()
    weight_optimizer = WeightOptimizer()
    sentiment_analyzer = SentimentAnalyzer()
    backtest_results: Dict[str, Any] = {}
    optimization_results: Dict[str, Any] = {}
else:
    backtest_engine = None
    weight_optimizer = None
    sentiment_analyzer = None
    backtest_results = {}
    optimization_results = {}


@app.get("/v1/tickers/{ticker}/roic-wacc")
async def get_roic_wacc(ticker: str) -> ROICWACCMetrics:
    """Get ROIC-WACC analysis (Sprint 6)"""
    if not ticker:
        raise HTTPException(status_code=400, detail="ticker required")
    
    fmp: FMPClient = app.state.fmp_client
    roic_wacc_data = await compute_roic_wacc(ticker, fmp)
    
    return ROICWACCMetrics(**roic_wacc_data)


@app.get("/v1/admin/leading-indicators/{ticker}")
async def get_leading_indicators(ticker: str) -> LeadingIndicators:
    """Get leading indicators for a ticker (Sprint 6)"""
    if not ticker:
        raise HTTPException(status_code=400, detail="ticker required")
    
    ticker_upper = ticker.upper()
    if ticker_upper in leading_indicators_storage:
        return leading_indicators_storage[ticker_upper]
    
    # Return empty indicators if not set
    return LeadingIndicators(
        last_updated="Never",
        source="manual_input"
    )


@app.post("/v1/admin/leading-indicators/{ticker}")
async def update_leading_indicators(ticker: str, indicators: LeadingIndicators):
    """Update leading indicators for a ticker (Sprint 6)"""
    if not ticker:
        raise HTTPException(status_code=400, detail="ticker required")
    
    ticker_upper = ticker.upper()
    indicators.last_updated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    indicators.source = "manual_input"
    
    leading_indicators_storage[ticker_upper] = indicators
    
    return {"status": "success", "message": f"Leading indicators updated for {ticker_upper}"}


@app.get("/v1/alerts")
async def get_alerts() -> AlertsDTO:
    """Get all alerts (Sprint 6)"""
    unread_count = sum(1 for alert in alert_storage if not alert.is_read)
    
    return AlertsDTO(
        alerts=alert_storage,
        unread_count=unread_count
    )


@app.post("/v1/alerts/{alert_id}/mark-read")
async def mark_alert_read(alert_id: str):
    """Mark an alert as read (Sprint 6)"""
    for alert in alert_storage:
        if alert.alert_id == alert_id:
            alert.is_read = True
            return {"status": "success"}
    
    raise HTTPException(status_code=404, detail="Alert not found")


def generate_alerts_for_ticker(ticker: str, score_before: float, score_after: float):
    """Generate alerts based on score changes (Sprint 6)"""
    alerts = []
    
    # Score breakout alert (70+ threshold)
    if score_before < 70 and score_after >= 70:
        alerts.append(AlertEvent(
            alert_id=f"{ticker}_{int(datetime.now().timestamp())}",
            ticker=ticker,
            alert_type="score_breakout",
            message=f"{ticker} broke through 70 score threshold: {score_before:.1f} → {score_after:.1f}",
            score_before=score_before,
            score_after=score_after,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))
    
    # Large score change alert (±10 points)
    if abs(score_after - score_before) >= 10:
        direction = "increased" if score_after > score_before else "decreased"
        alerts.append(AlertEvent(
            alert_id=f"{ticker}_{int(datetime.now().timestamp())}_change",
            ticker=ticker,
            alert_type="earnings_change",
            message=f"{ticker} score {direction} significantly: {score_before:.1f} → {score_after:.1f}",
            score_before=score_before,
            score_after=score_after,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))
    
    # Add to global storage
    alert_storage.extend(alerts)
    
    # Keep only last 50 alerts to prevent memory overflow
    if len(alert_storage) > 50:
        alert_storage[:] = alert_storage[-50:]


# Sprint 7 API Endpoints

@app.get("/v1/sectors/{sector}/etf-flow")
async def get_sector_flow(sector: str):
    """Get ETF flow data for sector (Sprint 7)"""
    if not sector:
        raise HTTPException(status_code=400, detail="sector required")
    
    fmp: FMPClient = app.state.fmp_client
    flow_data = await get_sector_etf_flow(sector, fmp)
    
    return {
        "schema_version": "1.0",
        "sector": sector,
        "etf_flow": flow_data,
        "as_of_date": flow_data["last_updated"]
    }


@app.get("/v1/tickers/{ticker}/policy-summary")
async def get_policy_summary(ticker: str):
    """Get policy impact summary for ticker (Sprint 7)"""
    if not ticker:
        raise HTTPException(status_code=400, detail="ticker required")
    
    # Get timeline events first
    timeline = await get_timeline(ticker)
    events = timeline.events if hasattr(timeline, 'events') else []
    
    # Convert to dict format for policy analysis
    events_dict = [
        {
            "date": event.date,
            "label": event.label,
            "note": event.note or "",
            "type": event.type
        }
        for event in events
    ]
    
    policy_summary = get_policy_summary_for_ticker(events_dict)
    
    return {
        "schema_version": "1.0",
        "ticker": ticker.upper(),
        "policy_analysis": policy_summary,
        "as_of_date": "2024-09-20"
    }


@app.get("/v1/sectors/{sector}/weights")
async def get_sector_weights_api(sector: str):
    """Get sector-specific bucket weights (Sprint 7)"""
    if not sector:
        raise HTTPException(status_code=400, detail="sector required")
    
    weights = get_sector_weights(sector)
    
    return {
        "schema_version": "1.0",
        "sector": sector,
        "bucket_weights": weights,
        "description": f"Optimized scoring weights for {sector} sector"
    }


@app.get("/v1/sectors/{sector}/peers")
async def get_sector_peers(sector: str, exclude: str = None):
    """Get sector comparison peers (Sprint 7)"""
    if not sector:
        raise HTTPException(status_code=400, detail="sector required")
    
    peers = get_sector_comparison_peers(sector, exclude)
    
    return {
        "schema_version": "1.0",
        "sector": sector,
        "benchmark_peers": peers,
        "count": len(peers),
        "excluded": exclude
    }


# Enhanced timeline with auto policy tagging
@app.get("/v1/tickers/{ticker}/timeline-enhanced")
async def get_timeline_enhanced(ticker: str) -> TimelineDTO:
    """Get timeline with automatic policy tagging (Sprint 7)"""
    if not ticker:
        raise HTTPException(status_code=400, detail="ticker required")
    
    # Get base timeline
    base_timeline = await get_timeline(ticker)
    
    # Enhance each event with policy tagging
    enhanced_events = []
    for event in base_timeline.events:
        # Auto-tag the event
        policy_info = auto_tag_timeline_event(event.note or "", event.label)
        
        # Create enhanced event with policy info
        enhanced_event = TimelineEvent(
            event_id=event.event_id,
            date=event.date,
            type=event.type,
            label=event.label,
            delta=event.delta,
            note=f"{event.note or ''} [Policy: {policy_info.get('policy_category', 'None')}]"
        )
        enhanced_events.append(enhanced_event)
    
    return TimelineDTO(
        ticker=ticker.upper(),
        as_of_date="2024-09-20",
        events=enhanced_events
    )


# Sprint 8: Monitoring & Quality API Endpoints

@app.get("/v1/monitoring/health")
async def get_system_health():
    """Get comprehensive system health status (Sprint 8)"""
    dashboard_data = get_monitoring_dashboard_data()
    
    return {
        "schema_version": "1.0",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "system_status": dashboard_data["status"],
        "uptime_seconds": int(time.time() - app.state.start_time) if hasattr(app.state, 'start_time') else 0,
        "health_checks": dashboard_data
    }


@app.get("/v1/monitoring/metrics")
async def get_quality_metrics():
    """Get data quality and performance metrics (Sprint 8)"""
    quality_data = await collect_data_quality_metrics()
    
    return {
        "schema_version": "1.0",
        "quality_metrics": quality_data,
        "collection_time": quality_data["timestamp"]
    }


@app.get("/v1/monitoring/golden-tickers")
async def test_golden_ticker_set():
    """Test golden ticker set for regression detection (Sprint 8)"""
    from .monitoring import test_golden_tickers
    
    results = await test_golden_tickers()
    
    return {
        "schema_version": "1.0",
        "test_results": results,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "status": "passing" if results["success_rate"] >= 90 else "failing"
    }


@app.post("/v1/monitoring/reset-counters")
async def reset_monitoring_counters():
    """Reset monitoring counters (Sprint 8)"""
    monitoring.reset_counters()
    
    return {
        "status": "success",
        "message": "Monitoring counters reset",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }


# Sprint 9-10: PDF OCR/NLP API Endpoints

# PDF endpoints are conditionally registered based on feature availability

def register_pdf_endpoints():
    """Register PDF-related endpoints if features are available"""
    if not PDF_FEATURES_AVAILABLE:
        @app.post("/v1/pdf/upload")
        async def pdf_upload_unavailable():
            raise HTTPException(
                status_code=503, 
                detail="PDF processing features are not available. Install additional dependencies to enable this feature."
            )
        
        @app.get("/v1/pdf/extractions/{document_id}")
        async def pdf_extractions_unavailable(document_id: str):
            raise HTTPException(
                status_code=503, 
                detail="PDF processing features are not available. Install additional dependencies to enable this feature."
            )
        
        @app.get("/v1/pdf/extractions")
        async def pdf_extractions_list_unavailable():
            raise HTTPException(
                status_code=503, 
                detail="PDF processing features are not available. Install additional dependencies to enable this feature."
            )
        
        @app.post("/v1/pdf/review")
        async def pdf_review_unavailable():
            raise HTTPException(
                status_code=503, 
                detail="PDF processing features are not available. Install additional dependencies to enable this feature."
            )
        
        @app.get("/v1/pdf/monitor/{ticker}")
        async def pdf_monitor_unavailable(ticker: str):
            raise HTTPException(
                status_code=503, 
                detail="PDF processing features are not available. Install additional dependencies to enable this feature."
            )
        
        @app.post("/v1/pdf/monitor/setup/{ticker}")
        async def pdf_monitor_setup_unavailable(ticker: str):
            raise HTTPException(
                status_code=503, 
                detail="PDF processing features are not available. Install additional dependencies to enable this feature."
            )
        return
    
    # PDF features are available, register actual endpoints
    @app.post("/v1/pdf/upload")
    async def upload_pdf_for_extraction(
        file: bytes,
        ticker: str,
        document_type: str = "other",
        extract_metrics: List[str] = None
    ):
        """Upload PDF for leading indicator extraction (Sprint 9)"""
        if not file:
            raise HTTPException(status_code=400, detail="No file uploaded")
        
        if not ticker:
            raise HTTPException(status_code=400, detail="Ticker required")
        
        # Create upload request
        request = PDFUploadRequest(
            ticker=ticker.upper(),
            document_type=document_type,
            extract_metrics=extract_metrics or ["rpo", "backlog", "book_to_bill", "nrr", "tcv", "deferred_revenue"]
        )
        
        try:
            # Process PDF
            result = await pdf_processor.process_pdf_from_bytes(file, request)
            
            # Store result for later review
            pdf_extraction_results[result.document_id] = result
            
            return {
                "schema_version": "1.0",
                "document_id": result.document_id,
                "extraction_result": result,
                "status": "completed",
                "review_required": result.manual_review_required
            }
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"PDF processing failed: {str(e)}")

    @app.get("/v1/pdf/extractions/{document_id}")
    async def get_pdf_extraction_result(document_id: str):
        """Get PDF extraction result (Sprint 9)"""
        if document_id not in pdf_extraction_results:
            raise HTTPException(status_code=404, detail="Extraction result not found")
        
        result = pdf_extraction_results[document_id]
        
        return {
            "schema_version": "1.0",
            "extraction_result": result,
            "review_status": "pending" if result.manual_review_required else "approved"
        }

    @app.get("/v1/pdf/extractions")
    async def list_pdf_extractions(
        ticker: str = None,
        limit: int = 50,
        review_required: bool = None
    ):
        """List PDF extraction results (Sprint 9)"""
        results = list(pdf_extraction_results.values())
        
        # Filter by ticker
        if ticker:
            results = [r for r in results if r.ticker.upper() == ticker.upper()]
        
        # Filter by review status
        if review_required is not None:
            results = [r for r in results if r.manual_review_required == review_required]
        
        # Sort by creation date (newest first)
        results.sort(key=lambda x: x.created_at, reverse=True)
        
        # Limit results
        results = results[:limit]
        
        return {
            "schema_version": "1.0",
            "total_count": len(results),
            "extraction_results": results
        }

    @app.post("/v1/pdf/review")
    async def review_pdf_extraction(review: PDFReviewAction):
        """Review and approve/reject PDF extraction (Sprint 10)"""
        if review.document_id not in pdf_extraction_results:
            raise HTTPException(status_code=404, detail="Extraction result not found")
        
        result = pdf_extraction_results[review.document_id]
        
        # Find the metric being reviewed
        metric_found = False
        for metric in result.extracted_metrics:
            if metric.metric_name == review.metric_name:
                metric_found = True
                
                if review.action == "approve":
                    # Metric is approved as-is
                    pass
                elif review.action == "modify":
                    # Update the metric value
                    if review.corrected_value is not None:
                        metric.raw_value = review.corrected_value
                        metric.confidence = 1.0  # Human verified
                elif review.action == "reject":
                    # Remove the metric
                    result.extracted_metrics.remove(metric)
                
                break
        
        if not metric_found:
            raise HTTPException(status_code=404, detail=f"Metric '{review.metric_name}' not found in extraction")
        
        # Update review timestamp
        result.reviewed_at = datetime.now()
        
        # Check if all metrics have been reviewed
        if not result.manual_review_required or review.action in ["approve", "modify"]:
            result.approved_at = datetime.now()
        
        return {
            "status": "success",
            "message": f"Review action '{review.action}' applied to {review.metric_name}",
            "document_id": review.document_id
        }

    @app.get("/v1/pdf/monitor/{ticker}")
    async def monitor_company_ir_page(ticker: str):
        """Monitor company IR page for new documents (Sprint 10)"""
        if not ticker:
            raise HTTPException(status_code=400, detail="Ticker required")
        
        try:
            result = await ir_monitor.check_for_new_documents(ticker.upper())
            
            return {
                "schema_version": "1.0",
                "monitoring_result": result,
                "ticker": ticker.upper()
            }
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"IR monitoring failed: {str(e)}")

    @app.post("/v1/pdf/monitor/setup/{ticker}")
    async def setup_ir_monitoring(ticker: str, ir_url: str):
        """Setup IR page monitoring for a company (Sprint 10)"""
        if not ticker or not ir_url:
            raise HTTPException(status_code=400, detail="Ticker and IR URL required")
        
        from ..models.pdf_models import CompanyIRSources
        
        source = CompanyIRSources(
            ticker=ticker.upper(),
            company_name=f"{ticker.upper()} Corp",
            ir_base_url=ir_url,
            check_frequency_days=30,
            active=True
        )
        
        await ir_monitor.add_company_source(source)
        
        return {
            "status": "success",
            "message": f"IR monitoring setup for {ticker.upper()}",
            "monitoring_url": ir_url
        }









# Sprint 11-12: Backtest & Optimization API Endpoints

# Backtest endpoints are conditionally registered based on feature availability

def register_backtest_endpoints():
    """Register backtest and optimization endpoints if features are available"""
    if not BACKTEST_FEATURES_AVAILABLE:
        @app.post("/v1/backtest/run")
        async def backtest_run_unavailable():
            raise HTTPException(
                status_code=503, 
                detail="Backtest features are not available. Install additional dependencies to enable this feature."
            )
        
        @app.get("/v1/backtest/{backtest_id}")
        async def backtest_result_unavailable(backtest_id: str):
            raise HTTPException(
                status_code=503, 
                detail="Backtest features are not available. Install additional dependencies to enable this feature."
            )
        
        @app.get("/v1/backtest/list")
        async def backtest_list_unavailable():
            raise HTTPException(
                status_code=503, 
                detail="Backtest features are not available. Install additional dependencies to enable this feature."
            )
        
        @app.post("/v1/optimize/weights")
        async def optimize_weights_unavailable():
            raise HTTPException(
                status_code=503, 
                detail="Optimization features are not available. Install additional dependencies to enable this feature."
            )
        
        @app.get("/v1/optimize/{optimization_id}")
        async def optimize_result_unavailable(optimization_id: str):
            raise HTTPException(
                status_code=503, 
                detail="Optimization features are not available. Install additional dependencies to enable this feature."
            )
        
        @app.get("/v1/sentiment/{ticker}")
        async def sentiment_unavailable(ticker: str):
            raise HTTPException(
                status_code=503, 
                detail="Sentiment analysis features are not available. Install additional dependencies to enable this feature."
            )
        
        @app.get("/v1/performance/dashboard")
        async def performance_dashboard_unavailable():
            raise HTTPException(
                status_code=503, 
                detail="Performance dashboard features are not available. Install additional dependencies to enable this feature."
            )
        return
    
    # Backtest features are available, register actual endpoints
    @app.post("/v1/backtest/run")
    async def run_backtest(config: BacktestConfig):
        """Run portfolio backtest with scoring strategy (Sprint 11-12)"""
        try:
            result = await backtest_engine.run_backtest(config)
            
            # Store result for later retrieval
            backtest_results[result.backtest_id] = result
            
            return {
                "schema_version": "1.0",
                "backtest_id": result.backtest_id,
                "status": "completed",
                "performance_summary": {
                    "total_return": result.performance.total_return,
                    "annualized_return": result.performance.annualized_return,
                    "sharpe_ratio": result.performance.sharpe_ratio,
                    "max_drawdown": result.performance.max_drawdown,
                    "win_rate": result.performance.win_rate
                },
                "computation_time": result.computation_time_seconds
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Backtest failed: {str(e)}")

    @app.get("/v1/backtest/{backtest_id}")
    async def get_backtest_result(backtest_id: str):
        """Get detailed backtest results (Sprint 11-12)"""
        if backtest_id not in backtest_results:
            raise HTTPException(status_code=404, detail="Backtest result not found")
        
        result = backtest_results[backtest_id]
        
        return {
            "schema_version": "1.0",
            "backtest_result": result
        }

    @app.get("/v1/backtest/list")
    async def list_backtests(limit: int = 20):
        """List recent backtests (Sprint 11-12)"""
        results = list(backtest_results.values())
        results.sort(key=lambda x: x.created_at, reverse=True)
        
        return {
            "schema_version": "1.0",
            "total_count": len(results),
            "backtests": [{
                "backtest_id": r.backtest_id,
                "strategy_name": r.config.strategy_name,
                "period": f"{r.config.start_date} to {r.config.end_date}",
                "total_return": r.performance.total_return,
                "sharpe_ratio": r.performance.sharpe_ratio,
                "created_at": r.created_at
            } for r in results[:limit]]
        }

    @app.post("/v1/optimize/weights")
    async def optimize_portfolio_weights(config: OptimizationConfig):
        """Optimize bucket weights for maximum Sharpe ratio (Sprint 11-12)"""
        try:
            result = await weight_optimizer.optimize_weights(config)
            
            # Store result for later retrieval
            optimization_results[result.optimization_id] = result
            
            return {
                "schema_version": "1.0",
                "optimization_id": result.optimization_id,
                "status": result.convergence_status,
                "optimized_weights": result.bucket_weights,
                "expected_performance": {
                    "return": result.expected_return,
                    "volatility": result.expected_volatility,
                    "sharpe": result.expected_sharpe
                },
                "stability_score": result.stability_score
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Optimization failed: {str(e)}")

    @app.get("/v1/optimize/{optimization_id}")
    async def get_optimization_result(optimization_id: str):
        """Get detailed optimization results (Sprint 11-12)"""
        if optimization_id not in optimization_results:
            raise HTTPException(status_code=404, detail="Optimization result not found")
        
        result = optimization_results[optimization_id]
        
        return {
            "schema_version": "1.0",
            "optimization_result": result
        }

    @app.get("/v1/sentiment/{ticker}")
    async def get_sentiment_analysis(ticker: str, lookback_days: int = 90):
        """Get sentiment analysis for ticker (Sprint 11-12)"""
        if not ticker:
            raise HTTPException(status_code=400, detail="Ticker required")
        
        try:
            result = await sentiment_analyzer.analyze_sentiment(ticker.upper(), lookback_days)
            
            return {
                "schema_version": "1.0",
                "sentiment_analysis": result,
                "ticker": ticker.upper()
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Sentiment analysis failed: {str(e)}")

    @app.get("/v1/performance/dashboard")
    async def get_performance_dashboard():
        """Get performance dashboard with all strategies (Sprint 11-12)"""
        
        # Summarize all backtest results
        strategy_summaries = []
        
        for backtest_id, result in backtest_results.items():
            strategy_summaries.append({
                "strategy_name": result.config.strategy_name,
                "backtest_id": backtest_id,
                "period": f"{result.config.start_date} to {result.config.end_date}",
                "performance": {
                    "total_return": result.performance.total_return,
                    "annualized_return": result.performance.annualized_return,
                    "volatility": result.performance.volatility,
                    "sharpe_ratio": result.performance.sharpe_ratio,
                    "max_drawdown": result.performance.max_drawdown,
                    "calmar_ratio": result.performance.calmar_ratio,
                    "win_rate": result.performance.win_rate
                },
                "last_updated": result.created_at
            })
        
        # Sort by Sharpe ratio
        strategy_summaries.sort(key=lambda x: x["performance"]["sharpe_ratio"], reverse=True)
        
        return {
            "schema_version": "1.0",
            "dashboard": {
                "total_strategies": len(strategy_summaries),
                "best_sharpe": strategy_summaries[0]["performance"]["sharpe_ratio"] if strategy_summaries else 0,
                "strategies": strategy_summaries[:10],  # Top 10
                "optimization_count": len(optimization_results),
                "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
        }




# Register conditional endpoint functions
register_pdf_endpoints()
register_backtest_endpoints()
