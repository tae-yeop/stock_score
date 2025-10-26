async function getSectorFlow(sector: string) {
  const url = process.env.API_URL ?? 'http://localhost:8000';
  const controller = new AbortController();
  const t = setTimeout(() => controller.abort(), 15000);
  try {
    const res = await fetch(`${url}/v1/sectors/${sector}/etf-flow`, { cache: 'no-store', signal: controller.signal });
    if (!res.ok) throw new Error('Failed to fetch sector flow');
    return res.json();
  } finally {
    clearTimeout(t);
  }
}

async function getSectorWeights(sector: string) {
  const url = process.env.API_URL ?? 'http://localhost:8000';
  const controller = new AbortController();
  const t = setTimeout(() => controller.abort(), 15000);
  try {
    const res = await fetch(`${url}/v1/sectors/${sector}/weights`, { cache: 'no-store', signal: controller.signal });
    if (!res.ok) throw new Error('Failed to fetch sector weights');
    return res.json();
  } finally {
    clearTimeout(t);
  }
}

async function getSectorPeers(sector: string) {
  const url = process.env.API_URL ?? 'http://localhost:8000';
  const controller = new AbortController();
  const t = setTimeout(() => controller.abort(), 15000);
  try {
    const res = await fetch(`${url}/v1/sectors/${sector}/peers`, { cache: 'no-store', signal: controller.signal });
    if (!res.ok) throw new Error('Failed to fetch sector peers');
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

function flowColor(interpretation: string) {
  if (interpretation?.includes('Strong Inflows')) return 'text-green-400';
  if (interpretation?.includes('Moderate Inflows')) return 'text-green-300';
  if (interpretation?.includes('Neutral')) return 'text-gray-400';
  if (interpretation?.includes('Moderate Outflows')) return 'text-orange-400';
  if (interpretation?.includes('Strong Outflows')) return 'text-red-400';
  return 'text-gray-400';
}

export default async function SectorPage({ params }: { params: { sector: string } }) {
  let sectorFlow: any = null;
  let sectorWeights: any = null;
  let sectorPeers: any = null;
  let error: string | null = null;

  try {
    [sectorFlow, sectorWeights, sectorPeers] = await Promise.all([
      getSectorFlow(params.sector),
      getSectorWeights(params.sector), 
      getSectorPeers(params.sector)
    ]);
  } catch (e: any) {
    error = e?.message || 'Unknown error';
  }

  return (
    <main className="p-6 max-w-4xl mx-auto">
      <div className="flex items-center gap-3 mb-6">
        <h1 className="text-2xl font-semibold">{params.sector} Sector Analysis</h1>
        <div className="text-sm text-gray-400">Sprint 7 Enhanced</div>
      </div>

      {error ? (
        <div className="bg-red-900 text-red-200 rounded p-4">{error}</div>
      ) : (
        <div className="grid gap-8">
          {/* ETF Flow Analysis */}
          <section>
            <h2 className="text-xl font-medium mb-4">ETF Flow Analysis</h2>
            {sectorFlow?.etf_flow ? (
              <div className="border border-white/10 rounded p-6 bg-[#20222a]">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                  <div className="text-center">
                    <div className="text-sm text-gray-400 mb-2">ETF Symbol</div>
                    <div className="text-2xl font-bold text-blue-400">{sectorFlow.etf_flow.etf_symbol}</div>
                  </div>
                  <div className="text-center">
                    <div className="text-sm text-gray-400 mb-2">Flow Score</div>
                    <div className="text-2xl font-bold">{formatNum(sectorFlow.etf_flow.flow_score, 1)}/100</div>
                  </div>
                  <div className="text-center">
                    <div className="text-sm text-gray-400 mb-2">Flow Status</div>
                    <div className={`text-lg font-medium ${flowColor(sectorFlow.etf_flow.interpretation)}`}>
                      {sectorFlow.etf_flow.interpretation}
                    </div>
                  </div>
                </div>
                <div className="mt-6 border-t border-white/10 pt-4">
                  <div className="grid grid-cols-2 gap-4 text-sm">
                    <div>
                      <span className="text-gray-400">Volume vs Avg:</span>
                      <span className="ml-2 font-medium">{sectorFlow.etf_flow.volume_vs_avg > 0 ? '+' : ''}{formatNum(sectorFlow.etf_flow.volume_vs_avg, 1)}%</span>
                    </div>
                    <div>
                      <span className="text-gray-400">Last Updated:</span>
                      <span className="ml-2">{sectorFlow.etf_flow.last_updated}</span>
                    </div>
                  </div>
                </div>
              </div>
            ) : (
              <div className="text-gray-400 text-center py-8">No flow data available</div>
            )}
          </section>

          {/* Sector-Specific Weights */}
          <section>
            <h2 className="text-xl font-medium mb-4">Sector-Optimized Scoring Weights</h2>
            {sectorWeights?.bucket_weights ? (
              <div className="border border-white/10 rounded p-6 bg-[#20222a]">
                <p className="text-gray-400 text-sm mb-4">{sectorWeights.description}</p>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  {Object.entries(sectorWeights.bucket_weights).map(([bucket, weight]: [string, any]) => (
                    <div key={bucket} className="text-center p-3 border border-white/5 rounded">
                      <div className="text-sm text-gray-400 mb-1 capitalize">
                        {bucket.replace('_', ' ')}
                      </div>
                      <div className="text-lg font-bold">{formatNum(weight * 100, 0)}%</div>
                      <div className="w-full bg-gray-700 rounded-full h-2 mt-2">
                        <div 
                          className="bg-blue-500 h-2 rounded-full transition-all"
                          style={{ width: `${weight * 100}%` }}
                        ></div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="text-gray-400 text-center py-8">No weight data available</div>
            )}
          </section>

          {/* Sector Benchmark Peers */}
          <section>
            <h2 className="text-xl font-medium mb-4">Sector Benchmark Peers</h2>
            {sectorPeers?.benchmark_peers ? (
              <div className="border border-white/10 rounded p-6 bg-[#20222a]">
                <div className="mb-4 text-sm text-gray-400">
                  {sectorPeers.count} benchmark tickers for {sectorPeers.sector} sector comparison
                </div>
                <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-8 gap-3">
                  {sectorPeers.benchmark_peers.map((ticker: string) => (
                    <a 
                      key={ticker}
                      href={`/ticker/${ticker}`}
                      className="p-3 border border-white/10 rounded text-center hover:bg-white/5 transition-colors"
                    >
                      <div className="font-medium text-blue-400 hover:text-blue-300">
                        {ticker}
                      </div>
                    </a>
                  ))}
                </div>
              </div>
            ) : (
              <div className="text-gray-400 text-center py-8">No peer data available</div>
            )}
          </section>

          {/* Key Differences from Default */}
          <section>
            <h2 className="text-xl font-medium mb-4">Sector Scoring Highlights</h2>
            <div className="border border-blue-600/30 rounded p-6 bg-blue-900/20">
              <div className="grid gap-4">
                {params.sector === 'Technology' && (
                  <>
                    <div className="flex items-center justify-between">
                      <span className="text-blue-300">Growth Focus</span>
                      <span className="text-sm text-gray-300">25% weight (vs 20% default)</span>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-blue-300">Lower Solvency Weight</span>
                      <span className="text-sm text-gray-300">Strong balance sheets expected</span>
                    </div>
                  </>
                )}
                {params.sector === 'Financials' && (
                  <>
                    <div className="flex items-center justify-between">
                      <span className="text-blue-300">Quality Profit Focus</span>
                      <span className="text-sm text-gray-300">ROE and efficiency ratios prioritized</span>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-blue-300">Solvency Critical</span>
                      <span className="text-sm text-gray-300">Capital adequacy requirements</span>
                    </div>
                  </>
                )}
                {params.sector === 'Utilities' && (
                  <>
                    <div className="flex items-center justify-between">
                      <span className="text-blue-300">Dividend Focus</span>
                      <span className="text-sm text-gray-300">20% weight on shareholder returns</span>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-blue-300">Low Growth Expectations</span>
                      <span className="text-sm text-gray-300">5% weight (vs 20% default)</span>
                    </div>
                  </>
                )}
                {!['Technology', 'Financials', 'Utilities'].includes(params.sector) && (
                  <div className="text-gray-300">
                    Sector-specific optimizations applied based on industry characteristics and investor priorities.
                  </div>
                )}
              </div>
            </div>
          </section>
        </div>
      )}
    </main>
  );
}
