"use client";

import { useState, useEffect } from 'react';
import { useParams } from 'next/navigation';

interface SentimentIndicator {
  date: string;
  sentiment_score: number;
  news_volume: number;
  search_volume: number;
}

interface SentimentAnalysis {
  ticker: string;
  analysis_date: string;
  sentiment_history: SentimentIndicator[];
  current_sentiment: number;
  sentiment_momentum: number;
  sentiment_zscore: number;
  sentiment_forecast_7d: number;
  sentiment_forecast_30d: number;
  data_sources: string[];
  confidence_score: number;
}

function formatPercent(val: number | null | undefined, decimals = 1): string {
  if (val == null) return '—';
  return (val * 100).toFixed(decimals) + '%';
}

function formatNum(val: number | null | undefined, decimals = 2): string {
  if (val == null) return '—';
  return val.toFixed(decimals);
}

function getSentimentColor(value: number): string {
  if (value > 0.3) return 'text-green-400';
  if (value > 0.1) return 'text-green-300';
  if (value > -0.1) return 'text-gray-300';
  if (value > -0.3) return 'text-orange-400';
  return 'text-red-400';
}

function getSentimentLabel(value: number): string {
  if (value > 0.5) return 'Very Bullish';
  if (value > 0.2) return 'Bullish';
  if (value > -0.2) return 'Neutral';
  if (value > -0.5) return 'Bearish';
  return 'Very Bearish';
}

function getMomentumIcon(value: number): string {
  if (value > 0.05) return '📈';
  if (value > 0) return '↗️';
  if (value < -0.05) return '📉';
  if (value < 0) return '↘️';
  return '➡️';
}

function getConfidenceColor(value: number): string {
  if (value > 0.8) return 'text-green-400';
  if (value > 0.6) return 'text-yellow-400';
  return 'text-orange-400';
}

export default function SentimentPage() {
  const params = useParams();
  const ticker = params.ticker as string;
  
  const [analysis, setAnalysis] = useState<SentimentAnalysis | null>(null);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState('');

  useEffect(() => {
    if (ticker) {
      fetchSentimentAnalysis(ticker);
    }
  }, [ticker]);

  async function fetchSentimentAnalysis(tickerSymbol: string) {
    setLoading(true);
    try {
      const res = await fetch(`http://localhost:8000/v1/sentiment/${tickerSymbol.toUpperCase()}`);
      if (res.ok) {
        const data = await res.json();
        setAnalysis(data.sentiment_analysis);
      } else {
        setMessage('❌ Failed to load sentiment data');
      }
    } catch (e) {
      console.error('Failed to fetch sentiment:', e);
      setMessage('❌ Error loading sentiment analysis');
    } finally {
      setLoading(false);
    }
  }

  if (loading) {
    return (
      <main className="p-6 max-w-7xl mx-auto">
        <div className="text-center py-12 text-gray-400">Loading sentiment analysis...</div>
      </main>
    );
  }

  if (!analysis) {
    return (
      <main className="p-6 max-w-7xl mx-auto">
        <div className="text-center py-12 text-gray-400">
          Failed to load sentiment data
          <div className="text-xs mt-2">{message}</div>
        </div>
      </main>
    );
  }

  // Prepare chart data (simplified for demo)
  const chartData = analysis.sentiment_history.slice(-30); // Last 30 days
  const minSentiment = Math.min(...chartData.map(d => d.sentiment_score));
  const maxSentiment = Math.max(...chartData.map(d => d.sentiment_score));

  return (
    <main className="p-6 max-w-7xl mx-auto">
      <div className="flex items-center gap-3 mb-6">
        <h1 className="text-2xl font-semibold">Sentiment Analysis: {analysis.ticker}</h1>
        <div className="text-sm text-gray-400">Sprint 11-12: Market Psychology</div>
      </div>

      {message && (
        <div className="mb-4 p-3 rounded bg-gray-800 text-sm">
          {message}
        </div>
      )}

      {/* Current Sentiment Overview */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
        <div className="border border-white/10 rounded p-4 bg-[#20222a]">
          <div className="text-xs text-gray-400">Current Sentiment</div>
          <div className={`text-2xl font-bold ${getSentimentColor(analysis.current_sentiment)}`}>
            {formatNum(analysis.current_sentiment)}
          </div>
          <div className={`text-xs ${getSentimentColor(analysis.current_sentiment)}`}>
            {getSentimentLabel(analysis.current_sentiment)}
          </div>
        </div>

        <div className="border border-white/10 rounded p-4 bg-[#20222a]">
          <div className="text-xs text-gray-400">Momentum (7D)</div>
          <div className={`text-2xl font-bold ${getSentimentColor(analysis.sentiment_momentum)}`}>
            {getMomentumIcon(analysis.sentiment_momentum)} {formatNum(analysis.sentiment_momentum)}
          </div>
          <div className="text-xs text-gray-400">
            {analysis.sentiment_momentum > 0 ? 'Improving' : analysis.sentiment_momentum < 0 ? 'Deteriorating' : 'Stable'}
          </div>
        </div>

        <div className="border border-white/10 rounded p-4 bg-[#20222a]">
          <div className="text-xs text-gray-400">Z-Score (Historical)</div>
          <div className={`text-2xl font-bold ${getSentimentColor(analysis.sentiment_zscore / 2)}`}>
            {formatNum(analysis.sentiment_zscore)}
          </div>
          <div className="text-xs text-gray-400">
            {Math.abs(analysis.sentiment_zscore) > 2 ? 'Extreme' : Math.abs(analysis.sentiment_zscore) > 1 ? 'Notable' : 'Normal'}
          </div>
        </div>

        <div className="border border-white/10 rounded p-4 bg-[#20222a]">
          <div className="text-xs text-gray-400">Confidence</div>
          <div className={`text-2xl font-bold ${getConfidenceColor(analysis.confidence_score)}`}>
            {formatPercent(analysis.confidence_score)}
          </div>
          <div className="text-xs text-gray-400">
            {analysis.confidence_score > 0.8 ? 'High' : analysis.confidence_score > 0.6 ? 'Medium' : 'Low'}
          </div>
        </div>
      </div>

      {/* Sentiment Trend Chart */}
      <div className="border border-white/10 rounded p-6 bg-[#20222a] mb-6">
        <h2 className="text-lg font-medium mb-4">📈 30-Day Sentiment Trend</h2>
        
        <div className="relative h-40 w-full">
          {/* Simple line chart using SVG */}
          <svg className="w-full h-full" viewBox="0 0 800 160">
            {/* Grid lines */}
            <defs>
              <pattern id="grid" width="40" height="32" patternUnits="userSpaceOnUse">
                <path d="M 40 0 L 0 0 0 32" fill="none" stroke="#374151" strokeWidth="1" opacity="0.3"/>
              </pattern>
            </defs>
            <rect width="800" height="160" fill="url(#grid)" />
            
            {/* Zero line */}
            <line x1="0" y1="80" x2="800" y2="80" stroke="#6b7280" strokeWidth="1" strokeDasharray="4,4" />
            
            {/* Sentiment line */}
            <polyline
              fill="none"
              stroke="#60a5fa"
              strokeWidth="2"
              points={chartData.map((d, i) => {
                const x = (i / (chartData.length - 1)) * 800;
                const y = 80 - ((d.sentiment_score - 0) / (maxSentiment - minSentiment || 1)) * 60;
                return `${x},${Math.max(10, Math.min(150, y))}`;
              }).join(' ')}
            />
            
            {/* Data points */}
            {chartData.map((d, i) => {
              const x = (i / (chartData.length - 1)) * 800;
              const y = 80 - ((d.sentiment_score - 0) / (maxSentiment - minSentiment || 1)) * 60;
              return (
                <circle
                  key={i}
                  cx={x}
                  cy={Math.max(10, Math.min(150, y))}
                  r="2"
                  fill="#60a5fa"
                />
              );
            })}
          </svg>
        </div>
        
        <div className="flex justify-between text-xs text-gray-400 mt-2">
          <span>{chartData[0]?.date}</span>
          <span>Sentiment Score</span>
          <span>{chartData[chartData.length - 1]?.date}</span>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Forecasts */}
        <div className="border border-white/10 rounded p-6 bg-[#20222a]">
          <h2 className="text-lg font-medium mb-4">🔮 Sentiment Forecasts</h2>
          
          <div className="space-y-4">
            <div className="flex items-center justify-between p-3 rounded bg-gray-800/50">
              <div>
                <div className="font-medium">7-Day Forecast</div>
                <div className="text-xs text-gray-400">Short-term trend</div>
              </div>
              <div className="text-right">
                <div className={`font-bold ${getSentimentColor(analysis.sentiment_forecast_7d)}`}>
                  {formatNum(analysis.sentiment_forecast_7d)}
                </div>
                <div className="text-xs text-gray-400">
                  {getMomentumIcon(analysis.sentiment_forecast_7d - analysis.current_sentiment)}
                </div>
              </div>
            </div>

            <div className="flex items-center justify-between p-3 rounded bg-gray-800/50">
              <div>
                <div className="font-medium">30-Day Forecast</div>
                <div className="text-xs text-gray-400">Medium-term outlook</div>
              </div>
              <div className="text-right">
                <div className={`font-bold ${getSentimentColor(analysis.sentiment_forecast_30d)}`}>
                  {formatNum(analysis.sentiment_forecast_30d)}
                </div>
                <div className="text-xs text-gray-400">
                  {getMomentumIcon(analysis.sentiment_forecast_30d - analysis.current_sentiment)}
                </div>
              </div>
            </div>

            <div className="p-3 rounded bg-blue-900/20 border border-blue-600/30">
              <div className="flex items-center gap-2 mb-2">
                <span className="text-blue-400">💡</span>
                <span className="font-medium text-blue-400">Insights</span>
              </div>
              <div className="text-xs text-gray-300">
                {analysis.sentiment_momentum > 0.05 ? 
                  "Strong positive momentum suggests continued bullish sentiment" :
                  analysis.sentiment_momentum < -0.05 ?
                  "Negative momentum indicates growing bearish sentiment" :
                  "Sentiment appears stable with no strong directional bias"
                }
              </div>
            </div>
          </div>
        </div>

        {/* Data Sources & Activity */}
        <div className="space-y-6">
          {/* Recent Activity */}
          <div className="border border-white/10 rounded p-6 bg-[#20222a]">
            <h2 className="text-lg font-medium mb-4">📊 Recent Activity</h2>
            
            {chartData.slice(-7).map((day, index) => (
              <div key={index} className="flex items-center justify-between py-2 border-b border-white/10 last:border-b-0">
                <div>
                  <div className="text-sm font-medium">{new Date(day.date).toLocaleDateString()}</div>
                  <div className="text-xs text-gray-400">
                    News: {day.news_volume} | Search: {day.search_volume}
                  </div>
                </div>
                <div className={`font-medium ${getSentimentColor(day.sentiment_score)}`}>
                  {formatNum(day.sentiment_score)}
                </div>
              </div>
            ))}
          </div>

          {/* Data Sources */}
          <div className="border border-white/10 rounded p-6 bg-[#20222a]">
            <h2 className="text-lg font-medium mb-4">🔍 Data Sources</h2>
            
            <div className="space-y-3">
              {analysis.data_sources.map((source, index) => (
                <div key={index} className="flex items-center gap-3">
                  <div className="w-2 h-2 rounded-full bg-green-400"></div>
                  <div className="text-sm">
                    {source === 'google_trends' ? '📊 Google Trends' :
                     source === 'news_sentiment' ? '📰 News Sentiment' :
                     source === 'social_media' ? '💬 Social Media' : source}
                  </div>
                </div>
              ))}
            </div>

            <div className="mt-4 p-3 rounded bg-gray-800/50">
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-400">Overall Confidence</span>
                <span className={`font-medium ${getConfidenceColor(analysis.confidence_score)}`}>
                  {formatPercent(analysis.confidence_score)}
                </span>
              </div>
              <div className="w-full bg-gray-700 rounded-full h-2 mt-2">
                <div 
                  className={`h-2 rounded-full ${
                    analysis.confidence_score > 0.8 ? 'bg-green-400' :
                    analysis.confidence_score > 0.6 ? 'bg-yellow-400' : 'bg-orange-400'
                  }`}
                  style={{ width: `${analysis.confidence_score * 100}%` }}
                ></div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <div className="mt-8 flex justify-center">
        <div className="flex gap-2 text-sm">
          <a href="/performance" className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded transition-colors">
            📊 Performance Dashboard
          </a>
          <a href="/backtest" className="px-4 py-2 bg-purple-600 hover:bg-purple-700 rounded transition-colors">
            🔬 Run Backtest
          </a>
          <a href={`/ticker/${analysis.ticker}`} className="px-4 py-2 bg-green-600 hover:bg-green-700 rounded transition-colors">
            📈 Stock Analysis
          </a>
        </div>
      </div>
    </main>
  );
}

