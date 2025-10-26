from __future__ import annotations

import asyncio
import logging
import uuid
from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime, date, timedelta
from decimal import Decimal
import pandas as pd
import numpy as np

from ..models.backtest_models import (
    BacktestConfig, BacktestResult, PortfolioSnapshot, PositionEntry,
    PerformanceMetrics, OptimizationConfig, OptimizedWeights
)

logger = logging.getLogger(__name__)


class BacktestEngine:
    """백테스트 엔진"""
    
    def __init__(self):
        self.price_cache: Dict[str, pd.DataFrame] = {}
        self.score_cache: Dict[str, pd.DataFrame] = {}
        
    async def run_backtest(self, config: BacktestConfig) -> BacktestResult:
        """백테스트 실행"""
        start_time = datetime.now()
        backtest_id = str(uuid.uuid4())
        
        try:
            # 1. 데이터 준비
            universe_tickers = await self._prepare_universe(config)
            price_data = await self._fetch_price_data(universe_tickers, config.start_date, config.end_date)
            score_data = await self._fetch_score_data(universe_tickers, config.start_date, config.end_date)
            
            # 2. 리밸런싱 일정 생성
            rebalance_dates = self._generate_rebalance_dates(config.start_date, config.end_date, config.rebalance_frequency)
            
            # 3. 포트폴리오 시뮬레이션
            portfolio_snapshots = []
            daily_returns = []
            
            current_portfolio = None
            
            for i, rebal_date in enumerate(rebalance_dates):
                # 포트폴리오 구성
                new_portfolio = await self._construct_portfolio(
                    score_data, price_data, rebal_date, config, current_portfolio
                )
                portfolio_snapshots.append(new_portfolio)
                
                # 다음 리밸런싱까지 수익률 계산
                if i < len(rebalance_dates) - 1:
                    next_rebal_date = rebalance_dates[i + 1]
                    period_returns = await self._calculate_period_returns(
                        new_portfolio, price_data, rebal_date, next_rebal_date
                    )
                    daily_returns.extend(period_returns)
                
                current_portfolio = new_portfolio
            
            # 4. 성과 지표 계산
            performance = self._calculate_performance_metrics(daily_returns, config)
            
            # 5. 추가 분석
            sector_performance = self._analyze_sector_performance(portfolio_snapshots, daily_returns)
            factor_attribution = self._analyze_factor_attribution(portfolio_snapshots, score_data)
            
            computation_time = (datetime.now() - start_time).total_seconds()
            
            return BacktestResult(
                backtest_id=backtest_id,
                config=config,
                performance=performance,
                daily_returns=daily_returns,
                portfolio_snapshots=portfolio_snapshots,
                sector_performance=sector_performance,
                factor_attribution=factor_attribution,
                computation_time_seconds=computation_time,
                data_quality_score=self._assess_data_quality(price_data, score_data)
            )
            
        except Exception as e:
            logger.error(f"Backtest failed: {e}")
            raise Exception(f"Backtest execution failed: {str(e)}")
    
    async def _prepare_universe(self, config: BacktestConfig) -> List[str]:
        """투자 유니버스 준비"""
        # 데모 구현: S&P 500 주요 종목
        demo_universe = [
            "AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "META", "NVDA", "JPM", "JNJ", "V",
            "WMT", "PG", "UNH", "HD", "DIS", "MA", "BAC", "ADBE", "CRM", "NFLX",
            "XOM", "CVX", "KO", "PEP", "ABT", "COST", "TMO", "DHR", "ACN", "VZ",
            "CMCSA", "NKE", "INTC", "CSCO", "T", "COP", "MDT", "TXN", "HON", "QCOM"
        ]
        
        # 필터 적용 (실제 구현에서는 시가총액, 유동성 등으로 필터링)
        if config.universe_filter:
            # 필터링 로직 구현
            pass
        
        return demo_universe[:config.max_positions]
    
    async def _fetch_price_data(self, tickers: List[str], start_date: date, end_date: date) -> pd.DataFrame:
        """가격 데이터 수집"""
        # 데모 구현: 시뮬레이션된 가격 데이터
        date_range = pd.date_range(start=start_date, end=end_date, freq='D')
        
        price_data = {}
        np.random.seed(42)  # 재현 가능한 결과를 위해
        
        for ticker in tickers:
            # 현실적인 주가 시뮬레이션
            returns = np.random.normal(0.0008, 0.02, len(date_range))  # 일평균 0.08%, 변동성 2%
            returns[0] = 0  # 첫날은 변화 없음
            
            prices = 100 * np.cumprod(1 + returns)  # 100달러에서 시작
            price_data[ticker] = prices
        
        df = pd.DataFrame(price_data, index=date_range)
        return df
    
    async def _fetch_score_data(self, tickers: List[str], start_date: date, end_date: date) -> pd.DataFrame:
        """점수 데이터 수집"""
        # 데모 구현: 시뮬레이션된 점수 데이터
        date_range = pd.date_range(start=start_date, end=end_date, freq='D')
        
        score_data = {}
        np.random.seed(123)  # 다른 시드 사용
        
        for ticker in tickers:
            # 점수는 0-100 범위에서 평균 회귀적 특성
            base_score = np.random.uniform(30, 80)  # 기본 점수
            scores = []
            current_score = base_score
            
            for _ in date_range:
                # 평균 회귀 + 노이즈
                drift = 0.05 * (50 - current_score)  # 평균 50으로 회귀
                noise = np.random.normal(0, 2)
                current_score += drift + noise
                current_score = np.clip(current_score, 0, 100)
                scores.append(current_score)
            
            score_data[ticker] = scores
        
        df = pd.DataFrame(score_data, index=date_range)
        return df
    
    def _generate_rebalance_dates(self, start_date: date, end_date: date, frequency: str) -> List[date]:
        """리밸런싱 일정 생성"""
        dates = []
        current_date = start_date
        
        if frequency == "daily":
            freq = 'D'
        elif frequency == "weekly":
            freq = 'W'
        elif frequency == "monthly":
            freq = 'M'
        elif frequency == "quarterly":
            freq = 'Q'
        else:
            freq = 'M'  # 기본값
        
        date_range = pd.date_range(start=start_date, end=end_date, freq=freq)
        return [d.date() for d in date_range]
    
    async def _construct_portfolio(
        self, 
        score_data: pd.DataFrame, 
        price_data: pd.DataFrame, 
        rebal_date: date, 
        config: BacktestConfig,
        previous_portfolio: Optional[PortfolioSnapshot]
    ) -> PortfolioSnapshot:
        """포트폴리오 구성"""
        
        # 해당 날짜의 점수 가져오기
        if rebal_date not in score_data.index:
            # 가장 가까운 이전 날짜 찾기
            available_dates = score_data.index[score_data.index <= pd.Timestamp(rebal_date)]
            if len(available_dates) == 0:
                raise ValueError(f"No score data available for {rebal_date}")
            rebal_date_ts = available_dates[-1]
        else:
            rebal_date_ts = pd.Timestamp(rebal_date)
        
        scores = score_data.loc[rebal_date_ts].dropna()
        prices = price_data.loc[rebal_date_ts].dropna()
        
        # 공통 티커만 사용
        common_tickers = list(set(scores.index) & set(prices.index))
        if len(common_tickers) < 10:
            raise ValueError(f"Insufficient data: only {len(common_tickers)} tickers available")
        
        scores = scores[common_tickers].sort_values(ascending=False)
        
        # 상위/하위 percentile 선택
        n_total = len(scores)
        n_long = max(1, int(n_total * config.top_percentile))
        n_short = max(1, int(n_total * config.bottom_percentile))
        
        long_tickers = scores.head(n_long).index.tolist()
        short_tickers = scores.tail(n_short).index.tolist()
        
        # 포지션 생성
        positions = []
        total_positions = n_long + n_short
        
        # 롱 포지션 (동일 가중)
        long_weight = 0.5 / n_long if n_long > 0 else 0
        for ticker in long_tickers:
            positions.append(PositionEntry(
                ticker=ticker,
                weight=long_weight,
                entry_date=rebal_date,
                entry_price=float(prices[ticker]),
                entry_score=float(scores[ticker]),
                position_type="long",
                sector=self._get_demo_sector(ticker)
            ))
        
        # 숏 포지션 (동일 가중)
        short_weight = -0.5 / n_short if n_short > 0 else 0
        for ticker in short_tickers:
            positions.append(PositionEntry(
                ticker=ticker,
                weight=short_weight,
                entry_date=rebal_date,
                entry_price=float(prices[ticker]),
                entry_score=float(scores[ticker]),
                position_type="short",
                sector=self._get_demo_sector(ticker)
            ))
        
        # 회전율 계산
        turnover = 0.0
        if previous_portfolio:
            turnover = self._calculate_turnover(previous_portfolio.positions, positions)
        
        return PortfolioSnapshot(
            date=rebal_date,
            positions=positions,
            total_value=1000000.0,  # 100만 달러 기준
            cash=0.0,
            gross_exposure=abs(sum(p.weight for p in positions)),
            net_exposure=sum(p.weight for p in positions),
            num_long=n_long,
            num_short=n_short,
            turnover=turnover
        )
    
    def _get_demo_sector(self, ticker: str) -> str:
        """데모 섹터 분류"""
        sector_map = {
            "AAPL": "Technology", "MSFT": "Technology", "GOOGL": "Technology", "META": "Technology",
            "AMZN": "Consumer Discretionary", "TSLA": "Consumer Discretionary", "NFLX": "Communication",
            "JPM": "Financials", "BAC": "Financials", "V": "Financials", "MA": "Financials",
            "JNJ": "Healthcare", "UNH": "Healthcare", "PG": "Consumer Staples", "KO": "Consumer Staples",
            "XOM": "Energy", "CVX": "Energy", "COP": "Energy"
        }
        return sector_map.get(ticker, "Other")
    
    def _calculate_turnover(self, old_positions: List[PositionEntry], new_positions: List[PositionEntry]) -> float:
        """회전율 계산"""
        old_weights = {p.ticker: p.weight for p in old_positions}
        new_weights = {p.ticker: p.weight for p in new_positions}
        
        all_tickers = set(old_weights.keys()) | set(new_weights.keys())
        turnover = 0.0
        
        for ticker in all_tickers:
            old_weight = old_weights.get(ticker, 0.0)
            new_weight = new_weights.get(ticker, 0.0)
            turnover += abs(new_weight - old_weight)
        
        return turnover / 2.0  # 한쪽 거래만 계산
    
    async def _calculate_period_returns(
        self, 
        portfolio: PortfolioSnapshot, 
        price_data: pd.DataFrame, 
        start_date: date, 
        end_date: date
    ) -> List[Dict[str, Any]]:
        """기간 수익률 계산"""
        period_dates = pd.date_range(start=start_date, end=end_date, freq='D')[1:]  # 첫날 제외
        returns = []
        
        # 벤치마크 (시장 평균) 생성
        np.random.seed(999)
        benchmark_returns = np.random.normal(0.0005, 0.015, len(period_dates))  # 연 12.5%, 변동성 15%
        
        for i, date in enumerate(period_dates):
            date_key = date.date()
            
            if date in price_data.index:
                # 포트폴리오 수익률 계산
                portfolio_return = 0.0
                
                for position in portfolio.positions:
                    if position.ticker in price_data.columns:
                        try:
                            # 전일 대비 수익률
                            prev_date_idx = price_data.index.get_loc(date) - 1
                            if prev_date_idx >= 0:
                                prev_price = price_data.iloc[prev_date_idx][position.ticker]
                                curr_price = price_data.loc[date][position.ticker]
                                
                                if pd.notna(prev_price) and pd.notna(curr_price) and prev_price > 0:
                                    ticker_return = (curr_price / prev_price) - 1
                                    portfolio_return += position.weight * ticker_return
                        except (KeyError, IndexError):
                            continue
                
                returns.append({
                    "date": date_key.isoformat(),
                    "portfolio_return": float(portfolio_return),
                    "benchmark_return": float(benchmark_returns[i]),
                    "excess_return": float(portfolio_return - benchmark_returns[i])
                })
        
        return returns
    
    def _calculate_performance_metrics(self, daily_returns: List[Dict[str, Any]], config: BacktestConfig) -> PerformanceMetrics:
        """성과 지표 계산"""
        if not daily_returns:
            return PerformanceMetrics(
                period_start=config.start_date,
                period_end=config.end_date,
                total_return=0.0,
                annualized_return=0.0,
                volatility=0.0,
                sharpe_ratio=0.0,
                sortino_ratio=0.0,
                max_drawdown=0.0
            )
        
        returns = [r["portfolio_return"] for r in daily_returns]
        benchmark_returns = [r["benchmark_return"] for r in daily_returns]
        
        # 기본 지표
        total_return = float(np.prod([1 + r for r in returns]) - 1)
        n_years = len(returns) / 252.0  # 252 영업일
        annualized_return = float((1 + total_return) ** (1/n_years) - 1) if n_years > 0 else 0.0
        
        volatility = float(np.std(returns) * np.sqrt(252)) if len(returns) > 1 else 0.0
        
        # 샤프 비율 (무위험 수익률 0% 가정)
        sharpe_ratio = annualized_return / volatility if volatility > 0 else 0.0
        
        # 소르티노 비율
        downside_returns = [r for r in returns if r < 0]
        downside_vol = float(np.std(downside_returns) * np.sqrt(252)) if len(downside_returns) > 1 else volatility
        sortino_ratio = annualized_return / downside_vol if downside_vol > 0 else 0.0
        
        # 최대 낙폭
        cumulative = np.cumprod([1 + r for r in returns])
        running_max = np.maximum.accumulate(cumulative)
        drawdown = (cumulative / running_max) - 1
        max_drawdown = float(np.min(drawdown))
        
        # 벤치마크 대비 지표
        benchmark_total_return = float(np.prod([1 + r for r in benchmark_returns]) - 1)
        alpha = total_return - benchmark_total_return
        
        # 베타 계산
        if len(returns) > 1 and len(benchmark_returns) > 1:
            covariance = np.cov(returns, benchmark_returns)[0, 1]
            benchmark_var = np.var(benchmark_returns)
            beta = float(covariance / benchmark_var) if benchmark_var > 0 else 1.0
        else:
            beta = 1.0
        
        # 승률
        win_rate = float(len([r for r in returns if r > 0]) / len(returns)) if returns else 0.0
        
        return PerformanceMetrics(
            period_start=config.start_date,
            period_end=config.end_date,
            total_return=total_return,
            annualized_return=annualized_return,
            volatility=volatility,
            sharpe_ratio=sharpe_ratio,
            sortino_ratio=sortino_ratio,
            max_drawdown=max_drawdown,
            benchmark_return=benchmark_total_return,
            alpha=alpha,
            beta=beta,
            win_rate=win_rate,
            total_trades=len(daily_returns),
            transaction_costs=len(daily_returns) * config.transaction_cost_bps / 10000
        )
    
    def _analyze_sector_performance(self, portfolios: List[PortfolioSnapshot], returns: List[Dict[str, Any]]) -> Dict[str, float]:
        """섹터별 성과 분석"""
        sector_weights = {}
        
        for portfolio in portfolios:
            for position in portfolio.positions:
                sector = position.sector or "Other"
                if sector not in sector_weights:
                    sector_weights[sector] = []
                sector_weights[sector].append(position.weight)
        
        # 평균 가중치로 기여도 근사
        sector_performance = {}
        for sector, weights in sector_weights.items():
            avg_weight = sum(weights) / len(weights) if weights else 0
            # 간단한 기여도 계산 (실제로는 더 복잡한 attribution 필요)
            sector_performance[sector] = float(avg_weight * 0.1)  # 데모 값
        
        return sector_performance
    
    def _analyze_factor_attribution(self, portfolios: List[PortfolioSnapshot], score_data: pd.DataFrame) -> Dict[str, float]:
        """팩터 기여도 분석"""
        # 데모 구현: 버킷별 기여도
        factor_attribution = {
            "valuation": 0.25,
            "quality_profit": 0.20,
            "growth": 0.15,
            "momentum_flow": 0.15,
            "solvency": 0.10,
            "shareholder_return": 0.08,
            "sector_policy": 0.05,
            "risk_flags": 0.02
        }
        
        return factor_attribution
    
    def _assess_data_quality(self, price_data: pd.DataFrame, score_data: pd.DataFrame) -> float:
        """데이터 품질 평가"""
        price_completeness = 1.0 - price_data.isnull().sum().sum() / (price_data.shape[0] * price_data.shape[1])
        score_completeness = 1.0 - score_data.isnull().sum().sum() / (score_data.shape[0] * score_data.shape[1])
        
        return float((price_completeness + score_completeness) / 2.0)

