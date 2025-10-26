"use client";

import { useState, useEffect } from 'react';

interface LeadingIndicators {
  rpo?: number;
  backlog?: number;
  book_to_bill?: number;
  nrr?: number;
  tcv?: number;
  deferred_revenue?: number;
  last_updated?: string;
  source: string;
}

function formatNum(val: any, decimals = 2): string {
  if (val == null) return '';
  if (typeof val === 'number') return val.toFixed(decimals);
  return String(val);
}

export default function AdminLeadingPage({ params }: { params: { ticker: string } }) {
  const [indicators, setIndicators] = useState<LeadingIndicators>({
    source: 'manual_input'
  });
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');

  useEffect(() => {
    fetchIndicators();
  }, []);

  async function fetchIndicators() {
    try {
      const res = await fetch(`http://localhost:8000/v1/admin/leading-indicators/${params.ticker}`);
      if (res.ok) {
        const data = await res.json();
        setIndicators(data);
      }
    } catch (e) {
      console.error('Failed to fetch indicators:', e);
    }
  }

  async function saveIndicators() {
    setLoading(true);
    setMessage('');
    
    try {
      const res = await fetch(`http://localhost:8000/v1/admin/leading-indicators/${params.ticker}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(indicators),
      });
      
      if (res.ok) {
        setMessage('✅ Leading indicators updated successfully!');
        await fetchIndicators(); // Refresh data
      } else {
        setMessage('❌ Failed to update indicators');
      }
    } catch (e) {
      setMessage('❌ Error updating indicators');
    } finally {
      setLoading(false);
    }
  }

  function updateField(field: keyof LeadingIndicators, value: string) {
    const numValue = value === '' ? undefined : parseFloat(value);
    setIndicators(prev => ({
      ...prev,
      [field]: numValue
    }));
  }

  return (
    <main className="p-6 max-w-2xl mx-auto">
      <div className="flex items-center gap-3 mb-6">
        <h1 className="text-2xl font-semibold">Leading Indicators - {params.ticker.toUpperCase()}</h1>
        <a href={`/ticker/${params.ticker}`} className="text-blue-400 hover:text-blue-300 text-sm">← Back to Overview</a>
      </div>

      <div className="bg-[#20222a] border border-white/10 rounded p-6">
        <p className="text-gray-400 text-sm mb-6">
          Enter leading indicators for enhanced upside scoring. All values are optional.
        </p>

        <div className="grid gap-4">
          <div>
            <label className="block text-sm font-medium mb-2">
              RPO (Remaining Performance Obligations) - Billions
            </label>
            <input
              type="number"
              step="0.1"
              className="w-full p-3 rounded bg-gray-800 border border-white/20 text-white"
              value={formatNum(indicators.rpo, 1)}
              onChange={e => updateField('rpo', e.target.value)}
              placeholder="e.g., 12.5"
            />
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">
              Contract Backlog - Billions
            </label>
            <input
              type="number"
              step="0.1"
              className="w-full p-3 rounded bg-gray-800 border border-white/20 text-white"
              value={formatNum(indicators.backlog, 1)}
              onChange={e => updateField('backlog', e.target.value)}
              placeholder="e.g., 8.2"
            />
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">
              Book-to-Bill Ratio
            </label>
            <input
              type="number"
              step="0.01"
              className="w-full p-3 rounded bg-gray-800 border border-white/20 text-white"
              value={formatNum(indicators.book_to_bill, 2)}
              onChange={e => updateField('book_to_bill', e.target.value)}
              placeholder="e.g., 1.15"
            />
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">
              Net Revenue Retention (NRR) - %
            </label>
            <input
              type="number"
              step="1"
              className="w-full p-3 rounded bg-gray-800 border border-white/20 text-white"
              value={formatNum(indicators.nrr, 0)}
              onChange={e => updateField('nrr', e.target.value)}
              placeholder="e.g., 115"
            />
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">
              Total Contract Value (TCV) - Billions
            </label>
            <input
              type="number"
              step="0.1"
              className="w-full p-3 rounded bg-gray-800 border border-white/20 text-white"
              value={formatNum(indicators.tcv, 1)}
              onChange={e => updateField('tcv', e.target.value)}
              placeholder="e.g., 25.0"
            />
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">
              Deferred Revenue - Billions
            </label>
            <input
              type="number"
              step="0.1"
              className="w-full p-3 rounded bg-gray-800 border border-white/20 text-white"
              value={formatNum(indicators.deferred_revenue, 1)}
              onChange={e => updateField('deferred_revenue', e.target.value)}
              placeholder="e.g., 5.8"
            />
          </div>
        </div>

        <div className="mt-6 flex items-center justify-between">
          <div className="text-sm text-gray-400">
            Last updated: {indicators.last_updated || 'Never'}
          </div>
          <button
            onClick={saveIndicators}
            disabled={loading}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 rounded text-white transition-colors"
          >
            {loading ? 'Saving...' : 'Save Indicators'}
          </button>
        </div>

        {message && (
          <div className="mt-4 p-3 rounded bg-gray-800 text-sm">
            {message}
          </div>
        )}
      </div>

      <div className="mt-6 text-xs text-gray-500">
        <p>💡 Scoring logic:</p>
        <ul className="mt-2 space-y-1 ml-4">
          <li>• +2 points per indicator present</li>
          <li>• +3 bonus if NRR > 100%</li>
          <li>• +2 bonus if Book-to-Bill > 1.0</li>
          <li>• Maximum uplift: 15 points</li>
        </ul>
      </div>
    </main>
  );
}
