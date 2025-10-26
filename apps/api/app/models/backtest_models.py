from __future__ import annotations

from typing import List, Optional, Dict, Any, Literal
from pydantic import BaseModel, Field
from datetime import datetime, date
from decimal import Decimal


class BacktestConfig(BaseModel):
    """백테스트 설정"""
    strategy_name: str
    start_date: date
    end_date: date
    rebalance_frequency: Literal["daily", "weekly", "monthly", "quarterly"] = "monthly"
    top_percentile: float = Field(..., ge=0.0, le=1.0)  # 상위 n% 롱 포지션
    bottom_percentile: float = Field(..., ge=0.0, le=1.0)  # 하위 n% 숏 포지션
    max_positions: int = Field(default=50, ge=1, le=200)
    transaction_cost_bps: float = Field(default=10.0, ge=0.0)  # 거래비용 (basis points)
    universe_filter: Optional[Dict[str, Any]] = None  # 유니버스 필터링


class PositionEntry(BaseModel):
    """포지션 엔트리"""
    ticker: str
    weight: float  # 포트폴리오 비중
    entry_date: date
    entry_price: float
    entry_score: float
    position_type: Literal["long", "short"]
    market_cap: Optional[float] = None
    sector: Optional[str] = None


class PortfolioSnapshot(BaseModel):
    """포트폴리오 스냅샷"""
    date: date
    positions: List[PositionEntry]
    total_value: float = 1000000.0  # 기본 100만 달러
    cash: float = 0.0
    gross_exposure: float  # 총 익스포저
    net_exposure: float   # 순 익스포저
    num_long: int
    num_short: int
    turnover: float = 0.0  # 회전율


class PerformanceMetrics(BaseModel):
    """성과 지표"""
    period_start: date
    period_end: date
    
    # 수익률 지표
    total_return: float
    annualized_return: float
    volatility: float
    sharpe_ratio: float
    sortino_ratio: float
    max_drawdown: float
    
    # 벤치마크 대비
    benchmark_return: float = 0.0
    alpha: float = 0.0
    beta: float = 1.0
    information_ratio: float = 0.0
    tracking_error: float = 0.0
    
    # 기타 지표
    calmar_ratio: float = 0.0
    win_rate: float = 0.0
    avg_win: float = 0.0
    avg_loss: float = 0.0
    profit_factor: float = 1.0
    
    # 거래 통계
    total_trades: int = 0
    avg_turnover: float = 0.0
    transaction_costs: float = 0.0


class BacktestResult(BaseModel):
    """백테스트 결과"""
    backtest_id: str
    config: BacktestConfig
    
    # 성과 요약
    performance: PerformanceMetrics
    
    # 시계열 데이터
    daily_returns: List[Dict[str, Any]]  # date, portfolio_return, benchmark_return
    portfolio_snapshots: List[PortfolioSnapshot]
    
    # 분석 결과
    sector_performance: Dict[str, float]  # 섹터별 기여도
    factor_attribution: Dict[str, float]  # 팩터별 기여도
    
    # 메타데이터
    created_at: datetime = Field(default_factory=datetime.now)
    computation_time_seconds: float = 0.0
    data_quality_score: float = 1.0


class OptimizationConfig(BaseModel):
    """가중치 최적화 설정"""
    optimization_id: str
    objective: Literal["sharpe", "return", "volatility", "calmar"] = "sharpe"
    lookback_months: int = Field(default=36, ge=12, le=120)
    min_weight: float = Field(default=0.0, ge=0.0, le=1.0)
    max_weight: float = Field(default=1.0, ge=0.0, le=1.0)
    
    # 제약조건
    bucket_constraints: Dict[str, Dict[str, float]] = Field(default_factory=dict)
    sector_constraints: Optional[Dict[str, float]] = None
    
    # 정규화
    l1_penalty: float = Field(default=0.0, ge=0.0)  # L1 regularization
    l2_penalty: float = Field(default=0.01, ge=0.0)  # L2 regularization


class OptimizedWeights(BaseModel):
    """최적화된 가중치"""
    optimization_id: str
    config: OptimizationConfig
    
    # 결과
    bucket_weights: Dict[str, float]  # 버킷별 가중치
    expected_return: float
    expected_volatility: float
    expected_sharpe: float
    
    # 검증 결과
    out_of_sample_performance: Optional[PerformanceMetrics] = None
    stability_score: float = 0.0  # 가중치 안정성 점수
    
    # 메타데이터
    optimization_date: datetime = Field(default_factory=datetime.now)
    convergence_status: str = "success"
    iterations: int = 0


class SentimentIndicator(BaseModel):
    """심리 지표"""
    date: date
    
    # Google Trends 기반
    search_volume_index: Optional[float] = None  # 검색량 지수
    search_trend_momentum: Optional[float] = None  # 검색량 모멘텀
    
    # 뉴스 기반
    news_volume: Optional[int] = None  # 뉴스 기사 수
    news_sentiment_score: Optional[float] = None  # 뉴스 감정 점수
    news_velocity: Optional[float] = None  # 뉴스량 가속도
    
    # 소셜미디어
    social_mentions: Optional[int] = None
    social_sentiment: Optional[float] = None
    
    # 종합 지표
    composite_sentiment_score: float = 0.0  # 종합 심리 점수


class SentimentAnalysisResult(BaseModel):
    """심리 분석 결과"""
    ticker: str
    analysis_date: date
    
    # 시계열 데이터
    sentiment_history: List[SentimentIndicator]
    
    # 분석 결과
    current_sentiment: float  # 현재 심리 점수
    sentiment_momentum: float  # 심리 모멘텀
    sentiment_zscore: float   # 역사적 대비 Z-점수
    
    # 예측
    sentiment_forecast_7d: Optional[float] = None
    sentiment_forecast_30d: Optional[float] = None
    
    # 메타데이터
    data_sources: List[str] = Field(default_factory=list)
    confidence_score: float = 0.0

