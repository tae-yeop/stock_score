"use client";

import { useState, useEffect } from 'react';

interface BacktestConfig {
  strategy_name: string;
  start_date: string;
  end_date: string;
  rebalance_frequency: string;
  top_percentile: number;
  bottom_percentile: number;
  max_positions: number;
  transaction_cost_bps: number;
}

interface BacktestSummary {
  backtest_id: string;
  strategy_name: string;
  period: string;
  total_return: number;
  sharpe_ratio: number;
  created_at: string;
}

interface PerformanceMetrics {
  total_return: number;
  annualized_return: number;
  volatility: number;
  sharpe_ratio: number;
  sortino_ratio: number;
  max_drawdown: number;
  win_rate: number;
  calmar_ratio: number;
  alpha: number;
  beta: number;
}

function formatPercent(val: number | null | undefined, decimals = 2): string {
  if (val == null) return '—';
  return (val * 100).toFixed(decimals) + '%';
}

function formatNum(val: number | null | undefined, decimals = 2): string {
  if (val == null) return '—';
  return val.toFixed(decimals);
}

function getReturnColor(value: number): string {
  if (value > 0) return 'text-green-400';
  if (value < 0) return 'text-red-400';
  return 'text-gray-300';
}

function getSharpeColor(value: number): string {
  if (value > 1.5) return 'text-green-400';
  if (value > 1.0) return 'text-yellow-400';
  if (value > 0.5) return 'text-orange-400';
  return 'text-red-400';
}

export default function BacktestPage() {
  const [backtests, setBacktests] = useState<BacktestSummary[]>([]);
  const [selectedBacktest, setSelectedBacktest] = useState<any>(null);
  const [isRunning, setIsRunning] = useState(false);
  const [message, setMessage] = useState('');
  const [activeTab, setActiveTab] = useState('list');

  // Form state
  const [config, setConfig] = useState<BacktestConfig>({
    strategy_name: 'Score-Based Long-Short',
    start_date: '2023-01-01',
    end_date: '2024-09-01',
    rebalance_frequency: 'monthly',
    top_percentile: 0.2,
    bottom_percentile: 0.2,
    max_positions: 40,
    transaction_cost_bps: 10
  });

  useEffect(() => {
    fetchBacktests();
  }, []);

  async function fetchBacktests() {
    try {
      const res = await fetch('http://localhost:8000/v1/backtest/list');
      if (res.ok) {
        const data = await res.json();
        setBacktests(data.backtests || []);
      }
    } catch (e) {
      console.error('Failed to fetch backtests:', e);
    }
  }

  async function runBacktest() {
    setIsRunning(true);
    setMessage('');

    try {
      const res = await fetch('http://localhost:8000/v1/backtest/run', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(config),
      });

      if (res.ok) {
        const data = await res.json();
        setMessage(`✅ Backtest completed! ID: ${data.backtest_id}`);
        await fetchBacktests(); // Refresh list
        
        // Auto-load the result
        await loadBacktestDetails(data.backtest_id);
        setActiveTab('details');
      } else {
        setMessage('❌ Backtest failed');
      }
    } catch (e) {
      setMessage('❌ Error running backtest');
    } finally {
      setIsRunning(false);
    }
  }

  async function loadBacktestDetails(backtestId: string) {
    try {
      const res = await fetch(`http://localhost:8000/v1/backtest/${backtestId}`);
      if (res.ok) {
        const data = await res.json();
        setSelectedBacktest(data.backtest_result);
      }
    } catch (e) {
      console.error('Failed to load backtest details:', e);
    }
  }

  return (
    <main className="p-6 max-w-7xl mx-auto">
      <div className="flex items-center gap-3 mb-6">
        <h1 className="text-2xl font-semibold">Portfolio Backtest</h1>
        <div className="text-sm text-gray-400">Sprint 11-12: Performance Analysis</div>
      </div>

      {message && (
        <div className="mb-4 p-3 rounded bg-gray-800 text-sm">
          {message}
        </div>
      )}

      {/* Tab Navigation */}
      <div className="flex gap-4 mb-6 border-b border-white/10">
        <button
          onClick={() => setActiveTab('run')}
          className={`pb-2 px-1 text-sm transition-colors ${
            activeTab === 'run'
              ? 'border-b-2 border-blue-500 text-blue-400'
              : 'text-gray-400 hover:text-gray-300'
          }`}
        >
          Run Backtest
        </button>
        <button
          onClick={() => setActiveTab('list')}
          className={`pb-2 px-1 text-sm transition-colors ${
            activeTab === 'list'
              ? 'border-b-2 border-blue-500 text-blue-400'
              : 'text-gray-400 hover:text-gray-300'
          }`}
        >
          Results ({backtests.length})
        </button>
        <button
          onClick={() => setActiveTab('details')}
          className={`pb-2 px-1 text-sm transition-colors ${
            activeTab === 'details'
              ? 'border-b-2 border-blue-500 text-blue-400'
              : 'text-gray-400 hover:text-gray-300'
          }`}
          disabled={!selectedBacktest}
        >
          Details
        </button>
      </div>

      {/* Run Backtest Tab */}
      {activeTab === 'run' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="border border-white/10 rounded p-6 bg-[#20222a]">
            <h2 className="text-xl font-medium mb-4">Backtest Configuration</h2>
            
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium mb-1">Strategy Name</label>
                <input
                  type="text"
                  value={config.strategy_name}
                  onChange={(e) => setConfig({...config, strategy_name: e.target.value})}
                  className="w-full px-3 py-2 bg-gray-800 border border-white/20 rounded focus:border-blue-500 focus:outline-none"
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium mb-1">Start Date</label>
                  <input
                    type="date"
                    value={config.start_date}
                    onChange={(e) => setConfig({...config, start_date: e.target.value})}
                    className="w-full px-3 py-2 bg-gray-800 border border-white/20 rounded focus:border-blue-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">End Date</label>
                  <input
                    type="date"
                    value={config.end_date}
                    onChange={(e) => setConfig({...config, end_date: e.target.value})}
                    className="w-full px-3 py-2 bg-gray-800 border border-white/20 rounded focus:border-blue-500 focus:outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium mb-1">Rebalance Frequency</label>
                <select
                  value={config.rebalance_frequency}
                  onChange={(e) => setConfig({...config, rebalance_frequency: e.target.value})}
                  className="w-full px-3 py-2 bg-gray-800 border border-white/20 rounded focus:border-blue-500 focus:outline-none"
                >
                  <option value="daily">Daily</option>
                  <option value="weekly">Weekly</option>
                  <option value="monthly">Monthly</option>
                  <option value="quarterly">Quarterly</option>
                </select>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium mb-1">Top Percentile (Long)</label>
                  <input
                    type="number"
                    step="0.05"
                    min="0.05"
                    max="0.5"
                    value={config.top_percentile}
                    onChange={(e) => setConfig({...config, top_percentile: parseFloat(e.target.value)})}
                    className="w-full px-3 py-2 bg-gray-800 border border-white/20 rounded focus:border-blue-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Bottom Percentile (Short)</label>
                  <input
                    type="number"
                    step="0.05"
                    min="0.05"
                    max="0.5"
                    value={config.bottom_percentile}
                    onChange={(e) => setConfig({...config, bottom_percentile: parseFloat(e.target.value)})}
                    className="w-full px-3 py-2 bg-gray-800 border border-white/20 rounded focus:border-blue-500 focus:outline-none"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium mb-1">Max Positions</label>
                  <input
                    type="number"
                    min="10"
                    max="200"
                    value={config.max_positions}
                    onChange={(e) => setConfig({...config, max_positions: parseInt(e.target.value)})}
                    className="w-full px-3 py-2 bg-gray-800 border border-white/20 rounded focus:border-blue-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Transaction Cost (bps)</label>
                  <input
                    type="number"
                    min="0"
                    max="100"
                    value={config.transaction_cost_bps}
                    onChange={(e) => setConfig({...config, transaction_cost_bps: parseFloat(e.target.value)})}
                    className="w-full px-3 py-2 bg-gray-800 border border-white/20 rounded focus:border-blue-500 focus:outline-none"
                  />
                </div>
              </div>

              <button
                onClick={runBacktest}
                disabled={isRunning}
                className="w-full px-4 py-3 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 rounded font-medium transition-colors"
              >
                {isRunning ? '🔄 Running Backtest...' : '🚀 Run Backtest'}
              </button>
            </div>
          </div>

          <div className="border border-white/10 rounded p-6 bg-[#20222a]">
            <h2 className="text-xl font-medium mb-4">Strategy Description</h2>
            
            <div className="space-y-4 text-sm text-gray-300">
              <div>
                <h3 className="font-medium text-white mb-2">📈 Long-Short Equity Strategy</h3>
                <p>This strategy constructs a market-neutral portfolio based on our proprietary stock scoring system.</p>
              </div>

              <div>
                <h4 className="font-medium text-white">✅ Long Positions</h4>
                <p>Top {formatPercent(config.top_percentile, 0)} of stocks by score (high conviction buys)</p>
              </div>

              <div>
                <h4 className="font-medium text-white">❌ Short Positions</h4>
                <p>Bottom {formatPercent(config.bottom_percentile, 0)} of stocks by score (high conviction shorts)</p>
              </div>

              <div>
                <h4 className="font-medium text-white">⚖️ Risk Management</h4>
                <ul className="list-disc list-inside space-y-1 text-xs">
                  <li>Equal weighting within long/short buckets</li>
                  <li>50% gross exposure to long, 50% to short</li>
                  <li>Market-neutral (0% net exposure)</li>
                  <li>Monthly rebalancing to capture score changes</li>
                </ul>
              </div>

              <div>
                <h4 className="font-medium text-white">💡 Scoring Factors</h4>
                <p className="text-xs">Valuation, Quality, Growth, Momentum, Solvency, Shareholder Return, Sector Policy, Macro Environment</p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Results List Tab */}
      {activeTab === 'list' && (
        <div className="border border-white/10 rounded bg-[#20222a]">
          <div className="p-4 border-b border-white/10">
            <h2 className="text-xl font-medium">Backtest Results</h2>
          </div>
          
          {backtests.length === 0 ? (
            <div className="text-center py-8 text-gray-400">
              No backtests run yet
              <div className="text-xs mt-2">Run your first backtest to see results here</div>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead className="border-b border-white/10">
                  <tr className="text-left">
                    <th className="p-4 font-medium">Strategy</th>
                    <th className="p-4 font-medium">Period</th>
                    <th className="p-4 font-medium">Total Return</th>
                    <th className="p-4 font-medium">Sharpe Ratio</th>
                    <th className="p-4 font-medium">Created</th>
                    <th className="p-4 font-medium">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {backtests.map((bt, index) => (
                    <tr key={bt.backtest_id} className="border-b border-white/10 hover:bg-white/5">
                      <td className="p-4">
                        <div className="font-medium">{bt.strategy_name}</div>
                        <div className="text-xs text-gray-400">{bt.backtest_id.slice(0, 8)}...</div>
                      </td>
                      <td className="p-4 text-sm">{bt.period}</td>
                      <td className={`p-4 font-medium ${getReturnColor(bt.total_return)}`}>
                        {formatPercent(bt.total_return)}
                      </td>
                      <td className={`p-4 font-medium ${getSharpeColor(bt.sharpe_ratio)}`}>
                        {formatNum(bt.sharpe_ratio)}
                      </td>
                      <td className="p-4 text-sm text-gray-400">
                        {new Date(bt.created_at).toLocaleDateString()}
                      </td>
                      <td className="p-4">
                        <button
                          onClick={() => {
                            loadBacktestDetails(bt.backtest_id);
                            setActiveTab('details');
                          }}
                          className="px-3 py-1 bg-blue-600 hover:bg-blue-700 rounded text-sm transition-colors"
                        >
                          View Details
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Details Tab */}
      {activeTab === 'details' && selectedBacktest && (
        <div className="space-y-6">
          <div className="border border-white/10 rounded p-6 bg-[#20222a]">
            <h2 className="text-xl font-medium mb-4">
              {selectedBacktest.config.strategy_name}
            </h2>
            
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
              <div>
                <div className="text-xs text-gray-400">Total Return</div>
                <div className={`text-2xl font-bold ${getReturnColor(selectedBacktest.performance.total_return)}`}>
                  {formatPercent(selectedBacktest.performance.total_return)}
                </div>
              </div>
              <div>
                <div className="text-xs text-gray-400">Annualized</div>
                <div className={`text-2xl font-bold ${getReturnColor(selectedBacktest.performance.annualized_return)}`}>
                  {formatPercent(selectedBacktest.performance.annualized_return)}
                </div>
              </div>
              <div>
                <div className="text-xs text-gray-400">Sharpe Ratio</div>
                <div className={`text-2xl font-bold ${getSharpeColor(selectedBacktest.performance.sharpe_ratio)}`}>
                  {formatNum(selectedBacktest.performance.sharpe_ratio)}
                </div>
              </div>
              <div>
                <div className="text-xs text-gray-400">Max Drawdown</div>
                <div className="text-2xl font-bold text-red-400">
                  {formatPercent(selectedBacktest.performance.max_drawdown)}
                </div>
              </div>
            </div>

            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
              <div>
                <span className="text-gray-400">Volatility:</span>
                <span className="ml-2">{formatPercent(selectedBacktest.performance.volatility)}</span>
              </div>
              <div>
                <span className="text-gray-400">Sortino:</span>
                <span className="ml-2">{formatNum(selectedBacktest.performance.sortino_ratio)}</span>
              </div>
              <div>
                <span className="text-gray-400">Win Rate:</span>
                <span className="ml-2">{formatPercent(selectedBacktest.performance.win_rate)}</span>
              </div>
              <div>
                <span className="text-gray-400">Alpha:</span>
                <span className={`ml-2 ${getReturnColor(selectedBacktest.performance.alpha)}`}>
                  {formatPercent(selectedBacktest.performance.alpha)}
                </span>
              </div>
            </div>
          </div>

          {/* Sector Performance */}
          {selectedBacktest.sector_performance && (
            <div className="border border-white/10 rounded p-6 bg-[#20222a]">
              <h3 className="text-lg font-medium mb-4">Sector Attribution</h3>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                {Object.entries(selectedBacktest.sector_performance).map(([sector, contribution]) => (
                  <div key={sector}>
                    <div className="text-xs text-gray-400">{sector}</div>
                    <div className={`font-medium ${getReturnColor(contribution as number)}`}>
                      {formatPercent(contribution as number)}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Configuration Details */}
          <div className="border border-white/10 rounded p-6 bg-[#20222a]">
            <h3 className="text-lg font-medium mb-4">Configuration</h3>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
              <div>
                <span className="text-gray-400">Period:</span>
                <span className="ml-2">{selectedBacktest.config.start_date} to {selectedBacktest.config.end_date}</span>
              </div>
              <div>
                <span className="text-gray-400">Rebalancing:</span>
                <span className="ml-2">{selectedBacktest.config.rebalance_frequency}</span>
              </div>
              <div>
                <span className="text-gray-400">Long/Short:</span>
                <span className="ml-2">{formatPercent(selectedBacktest.config.top_percentile, 0)} / {formatPercent(selectedBacktest.config.bottom_percentile, 0)}</span>
              </div>
              <div>
                <span className="text-gray-400">Max Positions:</span>
                <span className="ml-2">{selectedBacktest.config.max_positions}</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </main>
  );
}

