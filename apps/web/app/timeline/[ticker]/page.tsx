async function getTimeline(ticker: string) {
  const url = process.env.API_URL ?? 'http://localhost:8000';
  const controller = new AbortController();
  const t = setTimeout(() => controller.abort(), 15000);
  try {
    const res = await fetch(`${url}/v1/tickers/${ticker}/timeline`, { cache: 'no-store', signal: controller.signal });
    if (!res.ok) throw new Error('Failed to fetch timeline');
    return res.json();
  } finally {
    clearTimeout(t);
  }
}

async function getEarnings(ticker: string) {
  const url = process.env.API_URL ?? 'http://localhost:8000';
  const controller = new AbortController();
  const t = setTimeout(() => controller.abort(), 15000);
  try {
    const res = await fetch(`${url}/v1/tickers/${ticker}/earnings`, { cache: 'no-store', signal: controller.signal });
    if (!res.ok) throw new Error('Failed to fetch earnings');
    return res.json();
  } finally {
    clearTimeout(t);
  }
}

async function getDrift(ticker: string) {
  const url = process.env.API_URL ?? 'http://localhost:8000';
  const controller = new AbortController();
  const t = setTimeout(() => controller.abort(), 15000);
  try {
    const res = await fetch(`${url}/v1/tickers/${ticker}/post-earnings-drift`, { cache: 'no-store', signal: controller.signal });
    if (!res.ok) throw new Error('Failed to fetch drift');
    return res.json();
  } finally {
    clearTimeout(t);
  }
}

function formatNum(val: any, decimals = 2): string {
  if (val == null) return '—';
  if (typeof val === 'number') return val.toFixed(decimals);
  return String(val);
}

function deltaColor(delta: number | null | undefined) {
  if (delta == null) return 'text-gray-400';
  if (delta > 0) return 'text-green-400';
  if (delta < 0) return 'text-red-400';
  return 'text-gray-400';
}

function surpriseColor(surprise: number | null | undefined) {
  if (surprise == null) return 'text-gray-400';
  if (surprise > 0) return 'text-green-400';
  if (surprise < 0) return 'text-red-400';
  return 'text-gray-400';
}

export default async function TimelinePage({ params }: { params: { ticker: string } }) {
  let timeline: any = null;
  let earnings: any = null;
  let drift: any = null;
  let error: string | null = null;

  try {
    [timeline, earnings, drift] = await Promise.all([
      getTimeline(params.ticker),
      getEarnings(params.ticker),
      getDrift(params.ticker)
    ]);
  } catch (e: any) {
    error = e?.message || 'Unknown error';
  }

  return (
    <main className="p-6 max-w-6xl mx-auto">
      <div className="flex items-center gap-3 mb-6">
        <h1 className="text-2xl font-semibold">{params.ticker.toUpperCase()} Timeline & Events</h1>
        <div className="flex gap-2">
          <a href={`/ticker/${params.ticker}`} className="text-blue-400 hover:text-blue-300 text-sm">← Back to Overview</a>
          <a href={`/peers/${params.ticker}`} className="text-blue-400 hover:text-blue-300 text-sm">View Peers</a>
        </div>
      </div>

      {error ? (
        <div className="bg-red-900 text-red-200 rounded p-4">{error}</div>
      ) : (
        <div className="grid gap-8">
          {/* Timeline Events */}
          <section>
            <h2 className="text-xl font-medium mb-4">Recent Events & Score Impact</h2>
            {timeline?.events && timeline.events.length > 0 ? (
              <div className="space-y-3">
                {timeline.events.map((event: any) => (
                  <div key={event.event_id} className="border border-white/10 rounded p-4 bg-[#20222a]">
                    <div className="flex items-start justify-between">
                      <div className="flex-1">
                        <div className="flex items-center gap-3 mb-2">
                          <span className="text-sm text-gray-400">{event.date}</span>
                          <span className={`px-2 py-0.5 rounded text-xs border ${
                            event.type === 'earnings' ? 'border-blue-600 bg-blue-900/30 text-blue-300' :
                            event.type === 'guidance' ? 'border-purple-600 bg-purple-900/30 text-purple-300' :
                            event.type === 'buyback' ? 'border-green-600 bg-green-900/30 text-green-300' :
                            event.type === 'policy' ? 'border-yellow-600 bg-yellow-900/30 text-yellow-300' :
                            'border-gray-600 bg-gray-900/30 text-gray-300'
                          }`}>
                            {event.type}
                          </span>
                        </div>
                        <div className="font-medium mb-1">{event.label}</div>
                        {event.note && <div className="text-sm text-gray-400">{event.note}</div>}
                      </div>
                      <div className={`text-right ${deltaColor(event.delta)}`}>
                        <div className="text-sm">Score Impact</div>
                        <div className="font-medium">
                          {event.delta > 0 ? '+' : ''}{formatNum(event.delta, 1)}
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-gray-400 text-center py-8">No timeline events available</div>
            )}
          </section>

          {/* Earnings History */}
          <section>
            <h2 className="text-xl font-medium mb-4">Earnings History & Surprises</h2>
            {earnings?.earnings && earnings.earnings.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full border border-white/10 rounded">
                  <thead>
                    <tr className="bg-[#20222a] border-b border-white/10">
                      <th className="text-left p-3 text-sm font-medium">Period</th>
                      <th className="text-left p-3 text-sm font-medium">Date</th>
                      <th className="text-right p-3 text-sm font-medium">EPS Act</th>
                      <th className="text-right p-3 text-sm font-medium">EPS Est</th>
                      <th className="text-right p-3 text-sm font-medium">Rev Act</th>
                      <th className="text-right p-3 text-sm font-medium">Rev Est</th>
                      <th className="text-right p-3 text-sm font-medium">Surprise %</th>
                    </tr>
                  </thead>
                  <tbody>
                    {earnings.earnings.map((earning: any, i: number) => (
                      <tr key={i} className="border-b border-white/10 hover:bg-white/5">
                        <td className="p-3 font-medium">{earning.period}</td>
                        <td className="p-3 text-sm text-gray-400">{earning.date}</td>
                        <td className="p-3 text-right">{formatNum(earning.eps_actual)}</td>
                        <td className="p-3 text-right text-gray-400">{formatNum(earning.eps_estimate)}</td>
                        <td className="p-3 text-right">{formatNum(earning.revenue_actual, 1)}B</td>
                        <td className="p-3 text-right text-gray-400">{formatNum(earning.revenue_estimate, 1)}B</td>
                        <td className={`p-3 text-right font-medium ${surpriseColor(earning.surprise_percent)}`}>
                          {earning.surprise_percent > 0 ? '+' : ''}{formatNum(earning.surprise_percent, 1)}%
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="text-gray-400 text-center py-8">No earnings data available</div>
            )}
          </section>

          {/* Post-Earnings Drift */}
          <section>
            <h2 className="text-xl font-medium mb-4">Post-Earnings Drift Analysis</h2>
            {drift?.drift_analysis && drift.drift_analysis.length > 0 ? (
              <div>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-6">
                  <div className="border border-white/10 rounded p-4 bg-[#20222a]">
                    <div className="text-sm text-gray-400">Avg 20D Drift</div>
                    <div className={`text-2xl font-bold ${deltaColor(drift.avg_20d_drift)}`}>
                      {drift.avg_20d_drift > 0 ? '+' : ''}{formatNum(drift.avg_20d_drift, 1)}%
                    </div>
                  </div>
                  <div className="border border-white/10 rounded p-4 bg-[#20222a]">
                    <div className="text-sm text-gray-400">Hit Rate</div>
                    <div className="text-2xl font-bold text-blue-400">
                      {formatNum(drift.hit_rate * 100, 0)}%
                    </div>
                  </div>
                  <div className="border border-white/10 rounded p-4 bg-[#20222a]">
                    <div className="text-sm text-gray-400">Sample Size</div>
                    <div className="text-2xl font-bold text-gray-300">
                      {drift.drift_analysis.length}
                    </div>
                  </div>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full border border-white/10 rounded">
                    <thead>
                      <tr className="bg-[#20222a] border-b border-white/10">
                        <th className="text-left p-3 text-sm font-medium">Period</th>
                        <th className="text-right p-3 text-sm font-medium">Surprise %</th>
                        <th className="text-right p-3 text-sm font-medium">Day 1</th>
                        <th className="text-right p-3 text-sm font-medium">Day 5</th>
                        <th className="text-right p-3 text-sm font-medium">Day 20</th>
                        <th className="text-right p-3 text-sm font-medium">Mkt Adj 20D</th>
                        <th className="text-right p-3 text-sm font-medium">Sector Adj 20D</th>
                      </tr>
                    </thead>
                    <tbody>
                      {drift.drift_analysis.map((item: any, i: number) => (
                        <tr key={i} className="border-b border-white/10 hover:bg-white/5">
                          <td className="p-3 font-medium">{item.period}</td>
                          <td className={`p-3 text-right ${surpriseColor(item.surprise_percent)}`}>
                            {item.surprise_percent > 0 ? '+' : ''}{formatNum(item.surprise_percent, 1)}%
                          </td>
                          <td className={`p-3 text-right ${deltaColor(item.day1_return)}`}>
                            {item.day1_return > 0 ? '+' : ''}{formatNum(item.day1_return, 1)}%
                          </td>
                          <td className={`p-3 text-right ${deltaColor(item.day5_return)}`}>
                            {item.day5_return > 0 ? '+' : ''}{formatNum(item.day5_return, 1)}%
                          </td>
                          <td className={`p-3 text-right ${deltaColor(item.day20_return)}`}>
                            {item.day20_return > 0 ? '+' : ''}{formatNum(item.day20_return, 1)}%
                          </td>
                          <td className={`p-3 text-right font-medium ${deltaColor(item.market_adjusted_20d)}`}>
                            {item.market_adjusted_20d > 0 ? '+' : ''}{formatNum(item.market_adjusted_20d, 1)}%
                          </td>
                          <td className={`p-3 text-right font-medium ${deltaColor(item.sector_adjusted_20d)}`}>
                            {item.sector_adjusted_20d > 0 ? '+' : ''}{formatNum(item.sector_adjusted_20d, 1)}%
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            ) : (
              <div className="text-gray-400 text-center py-8">No drift analysis available</div>
            )}
          </section>
        </div>
      )}
    </main>
  );
}
