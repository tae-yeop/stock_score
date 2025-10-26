"use client";

import { useState, useEffect } from 'react';

interface PerformanceDashboard {
  total_strategies: number;
  best_sharpe: number;
  strategies: StrategyPerformance[];
  optimization_count: number;
  last_updated: string;
}

interface StrategyPerformance {
  strategy_name: string;
  backtest_id: string;
  period: string;
  performance: {
    total_return: number;
    annualized_return: number;
    volatility: number;
    sharpe_ratio: number;
    max_drawdown: number;
    calmar_ratio: number;
    win_rate: number;
  };
  last_updated: string;
}

interface OptimizationResult {
  optimization_id: string;
  optimized_weights: Record<string, number>;
  expected_performance: {
    return: number;
    volatility: number;
    sharpe: number;
  };
  stability_score: number;
}

function formatPercent(val: number | null | undefined, decimals = 1): string {
  if (val == null) return '—';
  return (val * 100).toFixed(decimals) + '%';
}

function formatNum(val: number | null | undefined, decimals = 2): string {
  if (val == null) return '—';
  return val.toFixed(decimals);
}

function getReturnColor(value: number): string {
  if (value > 0.1) return 'text-green-400';
  if (value > 0) return 'text-green-300';
  if (value < -0.05) return 'text-red-400';
  return 'text-gray-300';
}

function getSharpeColor(value: number): string {
  if (value > 2.0) return 'text-green-400';
  if (value > 1.5) return 'text-green-300';
  if (value > 1.0) return 'text-yellow-400';
  if (value > 0.5) return 'text-orange-400';
  return 'text-red-400';
}

function getRankBadge(index: number): string {
  if (index === 0) return '🥇';
  if (index === 1) return '🥈';
  if (index === 2) return '🥉';
  return `#${index + 1}`;
}

export default function PerformancePage() {
  const [dashboard, setDashboard] = useState<PerformanceDashboard | null>(null);
  const [optimizations, setOptimizations] = useState<OptimizationResult[]>([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState('');
  const [activeTab, setActiveTab] = useState('overview');

  useEffect(() => {
    fetchDashboard();
  }, []);

  async function fetchDashboard() {
    setLoading(true);
    try {
      const res = await fetch('http://localhost:8000/v1/performance/dashboard');
      if (res.ok) {
        const data = await res.json();
        setDashboard(data.dashboard);
      }
    } catch (e) {
      console.error('Failed to fetch dashboard:', e);
      setMessage('❌ Failed to load performance data');
    } finally {
      setLoading(false);
    }
  }

  async function runOptimization() {
    setMessage('🔄 Running weight optimization...');
    
    const optimizationConfig = {
      optimization_id: `opt_${Date.now()}`,
      objective: 'sharpe',
      lookback_months: 36,
      min_weight: 0.0,
      max_weight: 0.4,
      l1_penalty: 0.0,
      l2_penalty: 0.01
    };

    try {
      const res = await fetch('http://localhost:8000/v1/optimize/weights', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(optimizationConfig),
      });

      if (res.ok) {
        const data = await res.json();
        setMessage(`✅ Optimization completed! Expected Sharpe: ${data.expected_performance.sharpe.toFixed(2)}`);
        
        // Add to optimizations list
        setOptimizations(prev => [data, ...prev.slice(0, 9)]); // Keep last 10
      } else {
        setMessage('❌ Optimization failed');
      }
    } catch (e) {
      setMessage('❌ Error running optimization');
    }
  }

  if (loading) {
    return (
      <main className="p-6 max-w-7xl mx-auto">
        <div className="text-center py-12 text-gray-400">Loading performance data...</div>
      </main>
    );
  }

  return (
    <main className="p-6 max-w-7xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-semibold">Performance Dashboard</h1>
          <div className="text-sm text-gray-400">Sprint 11-12: Strategy Analysis & Optimization</div>
        </div>
        
        <div className="flex items-center gap-4">
          <button
            onClick={runOptimization}
            className="px-4 py-2 bg-purple-600 hover:bg-purple-700 rounded text-sm transition-colors"
          >
            🎯 Optimize Weights
          </button>
          <button
            onClick={fetchDashboard}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded text-sm transition-colors"
          >
            🔄 Refresh
          </button>
        </div>
      </div>

      {message && (
        <div className="mb-4 p-3 rounded bg-gray-800 text-sm">
          {message}
        </div>
      )}

      {/* Tab Navigation */}
      <div className="flex gap-4 mb-6 border-b border-white/10">
        <button
          onClick={() => setActiveTab('overview')}
          className={`pb-2 px-1 text-sm transition-colors ${
            activeTab === 'overview'
              ? 'border-b-2 border-blue-500 text-blue-400'
              : 'text-gray-400 hover:text-gray-300'
          }`}
        >
          Overview
        </button>
        <button
          onClick={() => setActiveTab('strategies')}
          className={`pb-2 px-1 text-sm transition-colors ${
            activeTab === 'strategies'
              ? 'border-b-2 border-blue-500 text-blue-400'
              : 'text-gray-400 hover:text-gray-300'
          }`}
        >
          Strategies ({dashboard?.total_strategies || 0})
        </button>
        <button
          onClick={() => setActiveTab('optimization')}
          className={`pb-2 px-1 text-sm transition-colors ${
            activeTab === 'optimization'
              ? 'border-b-2 border-blue-500 text-blue-400'
              : 'text-gray-400 hover:text-gray-300'
          }`}
        >
          Optimization ({optimizations.length})
        </button>
      </div>

      {/* Overview Tab */}
      {activeTab === 'overview' && dashboard && (
        <div className="space-y-6">
          {/* Key Metrics */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="border border-white/10 rounded p-4 bg-[#20222a]">
              <div className="text-xs text-gray-400">Total Strategies</div>
              <div className="text-2xl font-bold">{dashboard.total_strategies}</div>
            </div>
            <div className="border border-white/10 rounded p-4 bg-[#20222a]">
              <div className="text-xs text-gray-400">Best Sharpe Ratio</div>
              <div className={`text-2xl font-bold ${getSharpeColor(dashboard.best_sharpe)}`}>
                {formatNum(dashboard.best_sharpe)}
              </div>
            </div>
            <div className="border border-white/10 rounded p-4 bg-[#20222a]">
              <div className="text-xs text-gray-400">Optimizations</div>
              <div className="text-2xl font-bold">{dashboard.optimization_count}</div>
            </div>
            <div className="border border-white/10 rounded p-4 bg-[#20222a]">
              <div className="text-xs text-gray-400">Last Updated</div>
              <div className="text-sm font-medium">{dashboard.last_updated}</div>
            </div>
          </div>

          {/* Top Performers */}
          <div className="border border-white/10 rounded bg-[#20222a]">
            <div className="p-4 border-b border-white/10">
              <h2 className="text-lg font-medium">🏆 Top Performing Strategies</h2>
            </div>
            
            {dashboard.strategies.length === 0 ? (
              <div className="text-center py-8 text-gray-400">
                No strategies available
                <div className="text-xs mt-2">Run your first backtest to see performance metrics</div>
              </div>
            ) : (
              <div className="space-y-2 p-4">
                {dashboard.strategies.slice(0, 5).map((strategy, index) => (
                  <div key={strategy.backtest_id} className="flex items-center justify-between p-3 rounded bg-gray-800/50 hover:bg-gray-800">
                    <div className="flex items-center gap-3">
                      <div className="text-lg">{getRankBadge(index)}</div>
                      <div>
                        <div className="font-medium">{strategy.strategy_name}</div>
                        <div className="text-xs text-gray-400">{strategy.period}</div>
                      </div>
                    </div>
                    
                    <div className="flex items-center gap-6 text-sm">
                      <div className="text-center">
                        <div className="text-xs text-gray-400">Return</div>
                        <div className={getReturnColor(strategy.performance.total_return)}>
                          {formatPercent(strategy.performance.total_return)}
                        </div>
                      </div>
                      <div className="text-center">
                        <div className="text-xs text-gray-400">Sharpe</div>
                        <div className={getSharpeColor(strategy.performance.sharpe_ratio)}>
                          {formatNum(strategy.performance.sharpe_ratio)}
                        </div>
                      </div>
                      <div className="text-center">
                        <div className="text-xs text-gray-400">Drawdown</div>
                        <div className="text-red-400">
                          {formatPercent(strategy.performance.max_drawdown)}
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Quick Stats */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="border border-white/10 rounded p-4 bg-[#20222a]">
              <h3 className="text-lg font-medium mb-4">📊 Performance Distribution</h3>
              <div className="space-y-2 text-sm">
                {dashboard.strategies.length > 0 ? (
                  <>
                    <div className="flex justify-between">
                      <span className="text-gray-400">Avg Return:</span>
                      <span className={getReturnColor(
                        dashboard.strategies.reduce((sum, s) => sum + s.performance.total_return, 0) / dashboard.strategies.length
                      )}>
                        {formatPercent(
                          dashboard.strategies.reduce((sum, s) => sum + s.performance.total_return, 0) / dashboard.strategies.length
                        )}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-400">Avg Sharpe:</span>
                      <span>{formatNum(
                        dashboard.strategies.reduce((sum, s) => sum + s.performance.sharpe_ratio, 0) / dashboard.strategies.length
                      )}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-400">Win Rate:</span>
                      <span>{formatPercent(
                        dashboard.strategies.filter(s => s.performance.total_return > 0).length / dashboard.strategies.length
                      )}</span>
                    </div>
                  </>
                ) : (
                  <div className="text-gray-400 text-center py-4">No data available</div>
                )}
              </div>
            </div>

            <div className="border border-white/10 rounded p-4 bg-[#20222a]">
              <h3 className="text-lg font-medium mb-4">⚡ Quick Actions</h3>
              <div className="space-y-3">
                <a
                  href="/backtest"
                  className="block w-full px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded text-sm text-center transition-colors"
                >
                  🚀 Run New Backtest
                </a>
                <button
                  onClick={runOptimization}
                  className="w-full px-4 py-2 bg-purple-600 hover:bg-purple-700 rounded text-sm transition-colors"
                >
                  🎯 Optimize Weights
                </button>
                <a
                  href="/sentiment/TSLA"
                  className="block w-full px-4 py-2 bg-green-600 hover:bg-green-700 rounded text-sm text-center transition-colors"
                >
                  📈 View Sentiment
                </a>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Strategies Tab */}
      {activeTab === 'strategies' && dashboard && (
        <div className="border border-white/10 rounded bg-[#20222a]">
          <div className="p-4 border-b border-white/10">
            <h2 className="text-lg font-medium">All Strategy Performance</h2>
          </div>
          
          {dashboard.strategies.length === 0 ? (
            <div className="text-center py-8 text-gray-400">
              No strategies available
              <div className="text-xs mt-2">
                <a href="/backtest" className="text-blue-400 hover:underline">Run your first backtest</a>
              </div>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead className="border-b border-white/10">
                  <tr className="text-left">
                    <th className="p-4 font-medium">Rank</th>
                    <th className="p-4 font-medium">Strategy</th>
                    <th className="p-4 font-medium">Period</th>
                    <th className="p-4 font-medium">Total Return</th>
                    <th className="p-4 font-medium">Annual Return</th>
                    <th className="p-4 font-medium">Volatility</th>
                    <th className="p-4 font-medium">Sharpe</th>
                    <th className="p-4 font-medium">Max DD</th>
                    <th className="p-4 font-medium">Win Rate</th>
                  </tr>
                </thead>
                <tbody>
                  {dashboard.strategies.map((strategy, index) => (
                    <tr key={strategy.backtest_id} className="border-b border-white/10 hover:bg-white/5">
                      <td className="p-4 text-center">{getRankBadge(index)}</td>
                      <td className="p-4">
                        <div className="font-medium">{strategy.strategy_name}</div>
                        <div className="text-xs text-gray-400">{strategy.backtest_id.slice(0, 8)}...</div>
                      </td>
                      <td className="p-4 text-sm">{strategy.period}</td>
                      <td className={`p-4 font-medium ${getReturnColor(strategy.performance.total_return)}`}>
                        {formatPercent(strategy.performance.total_return)}
                      </td>
                      <td className={`p-4 font-medium ${getReturnColor(strategy.performance.annualized_return)}`}>
                        {formatPercent(strategy.performance.annualized_return)}
                      </td>
                      <td className="p-4">{formatPercent(strategy.performance.volatility)}</td>
                      <td className={`p-4 font-medium ${getSharpeColor(strategy.performance.sharpe_ratio)}`}>
                        {formatNum(strategy.performance.sharpe_ratio)}
                      </td>
                      <td className="p-4 text-red-400">{formatPercent(strategy.performance.max_drawdown)}</td>
                      <td className="p-4">{formatPercent(strategy.performance.win_rate)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Optimization Tab */}
      {activeTab === 'optimization' && (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-medium">Weight Optimization Results</h2>
            <button
              onClick={runOptimization}
              className="px-4 py-2 bg-purple-600 hover:bg-purple-700 rounded text-sm transition-colors"
            >
              🎯 Run New Optimization
            </button>
          </div>

          {optimizations.length === 0 ? (
            <div className="border border-white/10 rounded p-8 bg-[#20222a] text-center">
              <div className="text-gray-400 mb-4">No optimizations run yet</div>
              <button
                onClick={runOptimization}
                className="px-6 py-3 bg-purple-600 hover:bg-purple-700 rounded font-medium transition-colors"
              >
                🎯 Run First Optimization
              </button>
            </div>
          ) : (
            <div className="grid gap-6">
              {optimizations.map((opt, index) => (
                <div key={opt.optimization_id} className="border border-white/10 rounded p-6 bg-[#20222a]">
                  <div className="flex items-center justify-between mb-4">
                    <div>
                      <h3 className="font-medium">Optimization #{index + 1}</h3>
                      <div className="text-xs text-gray-400">{opt.optimization_id}</div>
                    </div>
                    <div className="text-right">
                      <div className="text-xs text-gray-400">Stability Score</div>
                      <div className={`font-medium ${opt.stability_score > 0.7 ? 'text-green-400' : opt.stability_score > 0.5 ? 'text-yellow-400' : 'text-red-400'}`}>
                        {formatPercent(opt.stability_score)}
                      </div>
                    </div>
                  </div>

                  <div className="grid grid-cols-3 gap-4 mb-6">
                    <div className="text-center">
                      <div className="text-xs text-gray-400">Expected Return</div>
                      <div className={`text-lg font-bold ${getReturnColor(opt.expected_performance.return)}`}>
                        {formatPercent(opt.expected_performance.return)}
                      </div>
                    </div>
                    <div className="text-center">
                      <div className="text-xs text-gray-400">Expected Volatility</div>
                      <div className="text-lg font-bold">
                        {formatPercent(opt.expected_performance.volatility)}
                      </div>
                    </div>
                    <div className="text-center">
                      <div className="text-xs text-gray-400">Expected Sharpe</div>
                      <div className={`text-lg font-bold ${getSharpeColor(opt.expected_performance.sharpe)}`}>
                        {formatNum(opt.expected_performance.sharpe)}
                      </div>
                    </div>
                  </div>

                  <div>
                    <h4 className="font-medium mb-3">Optimized Bucket Weights</h4>
                    <div className="grid grid-cols-3 md:grid-cols-5 gap-3">
                      {Object.entries(opt.optimized_weights).map(([bucket, weight]) => (
                        <div key={bucket} className="text-center">
                          <div className="text-xs text-gray-400 mb-1">
                            {bucket.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}
                          </div>
                          <div className="font-medium">{formatPercent(weight as number)}</div>
                          <div className="w-full bg-gray-700 rounded-full h-1.5 mt-1">
                            <div 
                              className="bg-blue-400 h-1.5 rounded-full" 
                              style={{ width: `${(weight as number) * 100}%` }}
                            ></div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </main>
  );
}

