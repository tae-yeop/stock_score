from __future__ import annotations

import logging
import uuid
from typing import Dict, List, Tuple, Optional
from datetime import datetime, date, timedelta
import numpy as np
from scipy.optimize import minimize
import pandas as pd

from ..models.backtest_models import OptimizationConfig, OptimizedWeights, PerformanceMetrics
from .backtest_service import BacktestEngine

logger = logging.getLogger(__name__)


class WeightOptimizer:
    """가중치 최적화 엔진"""
    
    def __init__(self):
        self.backtest_engine = BacktestEngine()
        
    async def optimize_weights(self, config: OptimizationConfig) -> OptimizedWeights:
        """가중치 최적화 실행"""
        
        try:
            # 1. 역사적 데이터 수집
            end_date = date.today()
            start_date = end_date - timedelta(days=config.lookback_months * 30)
            
            historical_data = await self._collect_historical_data(start_date, end_date)
            
            # 2. 최적화 실행
            optimal_weights, optimization_result = await self._run_optimization(
                historical_data, config
            )
            
            # 3. Out-of-sample 검증
            oos_performance = await self._validate_out_of_sample(
                optimal_weights, config
            )
            
            # 4. 안정성 평가
            stability_score = self._assess_stability(optimal_weights, historical_data)
            
            return OptimizedWeights(
                optimization_id=config.optimization_id,
                config=config,
                bucket_weights=optimal_weights,
                expected_return=optimization_result["expected_return"],
                expected_volatility=optimization_result["expected_volatility"],
                expected_sharpe=optimization_result["expected_sharpe"],
                out_of_sample_performance=oos_performance,
                stability_score=stability_score,
                convergence_status=optimization_result["status"],
                iterations=optimization_result["iterations"]
            )
            
        except Exception as e:
            logger.error(f"Weight optimization failed: {e}")
            raise Exception(f"Optimization failed: {str(e)}")
    
    async def _collect_historical_data(self, start_date: date, end_date: date) -> Dict[str, pd.DataFrame]:
        """역사적 데이터 수집"""
        
        # 데모 구현: 시뮬레이션된 버킷별 성과 데이터
        date_range = pd.date_range(start=start_date, end=end_date, freq='D')
        
        # 버킷별 일일 수익률 시뮬레이션
        bucket_names = [
            "macro", "sector_policy", "valuation", "quality_profit", 
            "growth", "solvency", "momentum_flow", "shareholder_return", "risk_flags"
        ]
        
        np.random.seed(42)  # 재현 가능한 결과
        
        bucket_returns = {}
        for bucket in bucket_names:
            # 각 버킷별로 다른 특성을 가진 수익률 생성
            base_return = np.random.uniform(-0.0005, 0.001)  # 기본 일일 수익률
            volatility = np.random.uniform(0.01, 0.03)  # 변동성
            
            returns = np.random.normal(base_return, volatility, len(date_range))
            
            # 일부 버킷에 트렌드 추가
            if bucket in ["growth", "momentum_flow"]:
                trend = np.linspace(0, 0.0005, len(date_range))
                returns += trend
            elif bucket in ["risk_flags"]:
                # 리스크 팩터는 음의 수익률 편향
                returns -= 0.0003
            
            bucket_returns[bucket] = returns
        
        bucket_df = pd.DataFrame(bucket_returns, index=date_range)
        
        # 상관관계 매트릭스 생성
        correlation_matrix = np.corrcoef(bucket_df.T)
        
        return {
            "bucket_returns": bucket_df,
            "correlation_matrix": correlation_matrix,
            "bucket_names": bucket_names
        }
    
    async def _run_optimization(
        self, 
        historical_data: Dict[str, pd.DataFrame], 
        config: OptimizationConfig
    ) -> Tuple[Dict[str, float], Dict[str, any]]:
        """최적화 실행"""
        
        bucket_returns = historical_data["bucket_returns"]
        bucket_names = historical_data["bucket_names"]
        
        # 예상 수익률과 공분산 행렬 계산
        expected_returns = bucket_returns.mean().values
        cov_matrix = bucket_returns.cov().values
        
        # 최적화 제약조건 설정
        constraints = []
        bounds = []
        
        # 가중치 합이 1이 되도록
        constraints.append({
            'type': 'eq',
            'fun': lambda w: np.sum(w) - 1.0
        })
        
        # 개별 가중치 제약
        for i, bucket in enumerate(bucket_names):
            min_weight = config.min_weight
            max_weight = config.max_weight
            
            # 버킷별 제약조건 적용
            if bucket in config.bucket_constraints:
                bucket_constraint = config.bucket_constraints[bucket]
                min_weight = bucket_constraint.get("min", min_weight)
                max_weight = bucket_constraint.get("max", max_weight)
            
            bounds.append((min_weight, max_weight))
        
        # 목적함수 정의
        def objective_function(weights):
            portfolio_return = np.dot(weights, expected_returns)
            portfolio_variance = np.dot(weights.T, np.dot(cov_matrix, weights))
            portfolio_volatility = np.sqrt(portfolio_variance)
            
            if config.objective == "sharpe":
                # 샤프 비율 최대화 (음수로 변환하여 최소화 문제로)
                sharpe = portfolio_return / portfolio_volatility if portfolio_volatility > 0 else 0
                # L1, L2 정규화 추가
                l1_penalty = config.l1_penalty * np.sum(np.abs(weights))
                l2_penalty = config.l2_penalty * np.sum(weights ** 2)
                return -(sharpe - l1_penalty - l2_penalty)
            
            elif config.objective == "return":
                # 수익률 최대화
                l1_penalty = config.l1_penalty * np.sum(np.abs(weights))
                return -(portfolio_return - l1_penalty)
            
            elif config.objective == "volatility":
                # 변동성 최소화
                return portfolio_volatility
            
            else:  # calmar
                # 칼마 비율 최대화 (근사)
                calmar_approx = portfolio_return / (portfolio_volatility * 2)  # 최대낙폭 근사
                return -calmar_approx
        
        # 초기값 설정 (동일 가중)
        initial_weights = np.ones(len(bucket_names)) / len(bucket_names)
        
        # 최적화 실행
        result = minimize(
            objective_function,
            initial_weights,
            method='SLSQP',
            bounds=bounds,
            constraints=constraints,
            options={'maxiter': 1000, 'ftol': 1e-9}
        )
        
        # 결과 처리
        optimal_weights_array = result.x
        optimal_weights = {bucket: float(weight) for bucket, weight in zip(bucket_names, optimal_weights_array)}
        
        # 최적화된 포트폴리오 성과 계산
        portfolio_return = np.dot(optimal_weights_array, expected_returns)
        portfolio_variance = np.dot(optimal_weights_array.T, np.dot(cov_matrix, optimal_weights_array))
        portfolio_volatility = np.sqrt(portfolio_variance)
        sharpe_ratio = portfolio_return / portfolio_volatility if portfolio_volatility > 0 else 0
        
        optimization_result = {
            "expected_return": float(portfolio_return * 252),  # 연간화
            "expected_volatility": float(portfolio_volatility * np.sqrt(252)),  # 연간화
            "expected_sharpe": float(sharpe_ratio * np.sqrt(252)),
            "status": "success" if result.success else "failed",
            "iterations": result.nit,
            "message": result.message
        }
        
        return optimal_weights, optimization_result
    
    async def _validate_out_of_sample(
        self, 
        optimal_weights: Dict[str, float], 
        config: OptimizationConfig
    ) -> Optional[PerformanceMetrics]:
        """Out-of-sample 검증"""
        
        try:
            # 검증 기간 설정 (최근 6개월)
            end_date = date.today()
            start_date = end_date - timedelta(days=180)
            
            # 데모 구현: 최적화된 가중치로 백테스트 실행
            from ..models.backtest_models import BacktestConfig
            
            backtest_config = BacktestConfig(
                strategy_name=f"Optimized_{config.optimization_id}",
                start_date=start_date,
                end_date=end_date,
                rebalance_frequency="monthly",
                top_percentile=0.2,
                bottom_percentile=0.2,
                max_positions=40,
                transaction_cost_bps=10.0
            )
            
            # 실제로는 최적화된 가중치를 백테스트에 적용
            # 여기서는 데모 성과 지표 반환
            return PerformanceMetrics(
                period_start=start_date,
                period_end=end_date,
                total_return=0.08,  # 8% 수익률
                annualized_return=0.16,  # 연간 16%
                volatility=0.12,  # 변동성 12%
                sharpe_ratio=1.33,  # 샤프 비율
                sortino_ratio=1.85,
                max_drawdown=-0.05,  # 최대 낙폭 5%
                win_rate=0.58,
                total_trades=6,
                transaction_costs=0.006
            )
            
        except Exception as e:
            logger.warning(f"Out-of-sample validation failed: {e}")
            return None
    
    def _assess_stability(self, optimal_weights: Dict[str, float], historical_data: Dict) -> float:
        """가중치 안정성 평가"""
        
        # 데모 구현: 가중치 집중도 기반 안정성 계산
        weights_array = np.array(list(optimal_weights.values()))
        
        # 허핀달 지수 (집중도 측정)
        herfindahl_index = np.sum(weights_array ** 2)
        
        # 엔트로피 기반 다양성
        weights_positive = weights_array[weights_array > 0]
        if len(weights_positive) > 0:
            entropy = -np.sum(weights_positive * np.log(weights_positive + 1e-10))
            max_entropy = np.log(len(weights_positive))
            normalized_entropy = entropy / max_entropy if max_entropy > 0 else 0
        else:
            normalized_entropy = 0
        
        # 안정성 점수 (0-1, 높을수록 안정적)
        concentration_penalty = min(1.0, herfindahl_index * 5)  # 과도한 집중 패널티
        stability_score = (0.7 * normalized_entropy + 0.3 * (1 - concentration_penalty))
        
        return float(np.clip(stability_score, 0.0, 1.0))


class SentimentAnalyzer:
    """심리 지표 분석기"""
    
    def __init__(self):
        pass
    
    async def analyze_sentiment(self, ticker: str, lookback_days: int = 90) -> Dict[str, Any]:
        """심리 지표 분석"""
        
        # 데모 구현: 시뮬레이션된 심리 데이터
        end_date = date.today()
        start_date = end_date - timedelta(days=lookback_days)
        
        date_range = pd.date_range(start=start_date, end=end_date, freq='D')
        
        np.random.seed(hash(ticker) % 1000)  # 티커별로 일관된 시드
        
        # 심리 지표 시뮬레이션
        sentiment_data = []
        base_sentiment = np.random.uniform(-0.2, 0.2)  # 기본 심리
        
        for i, date in enumerate(date_range):
            # 시간에 따른 심리 변화 (트렌드 + 노이즈)
            trend = 0.001 * i if ticker in ["AAPL", "TSLA", "NVDA"] else -0.0005 * i
            noise = np.random.normal(0, 0.05)
            
            current_sentiment = base_sentiment + trend + noise
            current_sentiment = np.clip(current_sentiment, -1.0, 1.0)
            
            # 뉴스량과 검색량은 절댓값과 양의 상관관계
            news_volume = max(10, int(100 + 50 * abs(current_sentiment) + np.random.normal(0, 20)))
            search_volume = max(20, int(100 + 80 * abs(current_sentiment) + np.random.normal(0, 30)))
            
            sentiment_data.append({
                "date": date.date(),
                "sentiment_score": float(current_sentiment),
                "news_volume": news_volume,
                "search_volume": search_volume
            })
        
        # 현재 심리 요약
        recent_sentiment = [s["sentiment_score"] for s in sentiment_data[-7:]]  # 최근 7일
        current_sentiment = float(np.mean(recent_sentiment))
        sentiment_momentum = float(recent_sentiment[-1] - recent_sentiment[0]) if len(recent_sentiment) > 1 else 0.0
        
        # 역사적 Z-점수
        all_sentiment = [s["sentiment_score"] for s in sentiment_data]
        sentiment_mean = np.mean(all_sentiment)
        sentiment_std = np.std(all_sentiment)
        sentiment_zscore = float((current_sentiment - sentiment_mean) / sentiment_std) if sentiment_std > 0 else 0.0
        
        return {
            "ticker": ticker,
            "analysis_date": end_date,
            "sentiment_history": sentiment_data,
            "current_sentiment": current_sentiment,
            "sentiment_momentum": sentiment_momentum,
            "sentiment_zscore": sentiment_zscore,
            "sentiment_forecast_7d": float(current_sentiment + sentiment_momentum * 7),
            "sentiment_forecast_30d": float(current_sentiment + sentiment_momentum * 30 * 0.5),  # 감쇠
            "data_sources": ["google_trends", "news_sentiment", "social_media"],
            "confidence_score": 0.75
        }

