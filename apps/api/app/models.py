from __future__ import annotations

from enum import Enum
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field


QualityBadge = Literal["high", "med", "low"]


class BucketKey(str, Enum):
    macro = "macro"
    sector_policy = "sector_policy"
    quality_profit = "quality_profit"
    growth = "growth"
    solvency = "solvency"
    valuation = "valuation"
    earnings_guidance = "earnings_guidance"
    momentum_flow = "momentum_flow"
    shareholder_return = "shareholder_return"
    risk_flags = "risk_flags"


class LeadingIndicators(BaseModel):
    rpo: Optional[float] = None  # Remaining Performance Obligations
    backlog: Optional[float] = None  # Contract backlog (B)
    book_to_bill: Optional[float] = None  # Book-to-Bill ratio
    nrr: Optional[float] = None  # Net Revenue Retention %
    tcv: Optional[float] = None  # Total Contract Value (B)
    deferred_revenue: Optional[float] = None  # Deferred Revenue (B)
    last_updated: Optional[str] = None
    source: str = "manual_input"


class ScoreUplift(BaseModel):
    leading_contracts: Optional[float] = None
    leading_indicators: Optional[LeadingIndicators] = None


class ScoreBlock(BaseModel):
    total: float = Field(..., ge=0, le=100)
    buckets: Dict[str, float] = Field(default_factory=dict)
    uplift: Optional[ScoreUplift] = None


class DriverItem(BaseModel):
    label: str
    value: float
    contribution: Optional[float] = None


class MetricBreakdownItem(BaseModel):
    name: str
    raw_value: Optional[float] = None
    z: Optional[float] = None
    score_0_100: Optional[float] = None
    metric_weight: Optional[float] = None
    bucket: Optional[str] = None
    source: Optional[str] = None
    last_updated: Optional[str] = None


class EarningsEvent(BaseModel):
    date: str
    period: str  # Q1 2024, Q2 2024, etc.
    eps_actual: Optional[float] = None
    eps_estimate: Optional[float] = None
    revenue_actual: Optional[float] = None
    revenue_estimate: Optional[float] = None
    surprise_percent: Optional[float] = None


class TimelineEvent(BaseModel):
    event_id: str
    date: str
    type: Literal["earnings", "guidance", "policy", "buyback", "dividend", "deal"]
    label: str
    delta: Optional[float] = None  # score change
    note: Optional[str] = None


class TimelineDTO(BaseModel):
    schema_version: str = "1.0"
    ticker: str
    as_of_date: str
    events: List[TimelineEvent] = Field(default_factory=list)


class ROICWACCMetrics(BaseModel):
    roic: Optional[float] = None  # Return on Invested Capital %
    wacc: Optional[float] = None  # Weighted Average Cost of Capital %
    roic_wacc_spread: Optional[float] = None  # ROIC - WACC
    invested_capital: Optional[float] = None  # B
    nopat: Optional[float] = None  # Net Operating Profit After Tax
    assumptions: Optional[str] = None  # Calculation assumptions for tooltip


class AlertEvent(BaseModel):
    alert_id: str
    ticker: str
    alert_type: Literal["score_breakout", "kill_switch", "earnings_change"]
    message: str
    score_before: Optional[float] = None
    score_after: Optional[float] = None
    timestamp: str
    is_read: bool = False


class AlertsDTO(BaseModel):
    schema_version: str = "1.0"
    alerts: List[AlertEvent] = Field(default_factory=list)
    unread_count: int = 0


class DriverContribution(BaseModel):
    label: str
    value: float
    contribution: float
    direction: Optional[Literal['positive', 'negative']] = None
    reason: Optional[str] = None
    metric_breakdown: Optional[List[MetricBreakdownItem]] = None


class PeersetMeta(BaseModel):
    basis: Optional[str] = None
    size: Optional[int] = None


class SnapshotDTO(BaseModel):
    schema_version: str
    ticker: str
    as_of_date: str
    currency: str
    source: str
    quality_badge: QualityBadge
    score: ScoreBlock
    drivers: Optional[List[DriverContribution]] = None
    metric_breakdown: Optional[List[MetricBreakdownItem]] = None
    peerset: Optional[PeersetMeta] = None


class PeerItem(BaseModel):
    ticker: str
    name: Optional[str] = None
    market_cap: Optional[float] = None
    sector: Optional[str] = None
    industry: Optional[str] = None


class PeersDTO(BaseModel):
    schema_version: str
    ticker: str
    as_of_date: str
    peers: List[PeerItem]
    criteria: Optional[Dict[str, str]] = None


class MacroSeriesItem(BaseModel):
    id: str
    label: str
    value: Optional[float] = None
    percentile10y: Optional[float] = None
    score: Optional[float] = None


class MacroSnapshotDTO(BaseModel):
    schema_version: str
    as_of_date: str
    series: List[MacroSeriesItem]
    headwind_tailwind: Optional[str] = None


class TimelineType(str, Enum):
    earnings = "earnings"
    guidance = "guidance"
    policy = "policy"
    buyback = "buyback"
    dividend = "dividend"
    large_deal = "large_deal"


class TimelineEvent(BaseModel):
    event_id: str
    date: str
    type: TimelineType
    label: Optional[str] = None
    delta: Optional[float] = None
    note: Optional[str] = None


class TimelineDTO(BaseModel):
    schema_version: str
    ticker: str
    events: List[TimelineEvent]


class DataQualityBucket(BaseModel):
    bucket: BucketKey
    required: int
    observed: int
    pct: float


class DataQualityDTO(BaseModel):
    schema_version: str
    ticker: str
    as_of_date: str
    completeness_percent: float
    bucket_breakdown: Optional[List[DataQualityBucket]] = None


MVP_BUCKET_WEIGHTS: Dict[str, int] = {
    "macro": 10,
    "sector_policy": 10,
    "quality_profit": 15,
    "growth": 10,
    "solvency": 10,
    "valuation": 15,
    "earnings_guidance": 10,
    "momentum_flow": 10,
    "shareholder_return": 5,
    "risk_flags": 5,
}
