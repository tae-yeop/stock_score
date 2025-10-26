async function getPeers(ticker: string) {
  const url = process.env.API_URL ?? 'http://localhost:8000';
  const res = await fetch(`${url}/v1/tickers/${ticker}/peers`, { cache: 'no-store' });
  if (!res.ok) throw new Error('Failed to fetch peers');
  return res.json();
}

async function getSnapshot(ticker: string) {
  const url = process.env.API_URL ?? 'http://localhost:8000';
  const res = await fetch(`${url}/v1/tickers/${ticker}/snapshot`, { cache: 'no-store' });
  if (!res.ok) return null;
  return res.json();
}

export default async function PeersPage({ params }: { params: { ticker: string } }) {
  const data = await getPeers(params.ticker);
  const peers: any[] = data?.peers ?? [];
  const symbols = [params.ticker.toUpperCase(), ...peers.map((p: any) => p.ticker)].slice(0, 10);
  const snapshots = await Promise.all(symbols.map((t) => getSnapshot(t)));
  const rows = symbols.map((t, i) => ({ ticker: t, snap: snapshots[i] })).filter((r) => !!r.snap);
  // sort by total desc
  rows.sort((a: any, b: any) => (b.snap?.score?.total ?? -Infinity) - (a.snap?.score?.total ?? -Infinity));
  return (
    <main className="p-6 min-h-screen bg-[#181a20] text-white">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-2xl font-semibold">Peers — {params.ticker.toUpperCase()}</h1>
        <p className="text-sm text-gray-400">as of {data?.as_of_date ?? '-'}</p>
        {rows.length === 0 ? (
          <div className="mt-6 p-4 border border-white/10 rounded bg-[#20222a] text-gray-300">No peers or snapshots available.</div>
        ) : (
          <div className="mt-6 overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="text-gray-300">
                <tr>
                  <th className="text-left p-2">Ticker</th>
                  <th className="text-right p-2">Total</th>
                  <th className="text-right p-2">Valuation</th>
                  <th className="text-right p-2">Quality</th>
                  <th className="text-right p-2">Growth</th>
                  <th className="text-right p-2">Momentum</th>
                  <th className="text-right p-2">Solvency</th>
                </tr>
              </thead>
              <tbody>
                {rows.map(({ ticker, snap }, idx) => (
                  <tr key={ticker} className={`border-t border-white/10 ${idx === 0 ? 'bg-green-900/10' : ''} ${idx === rows.length - 1 ? 'bg-red-900/10' : ''}`}>
                    <td className="p-2 font-medium">
                      <a href={`/ticker/${ticker}`} className="hover:underline">{ticker}</a>
                    </td>
                    <td className={`p-2 text-right ${scoreColor(snap?.score?.total)}`}>{fmt(snap?.score?.total)}</td>
                    <td className="p-2 text-right">{fmt(snap?.score?.buckets?.valuation)}</td>
                    <td className="p-2 text-right">{fmt(snap?.score?.buckets?.quality_profit)}</td>
                    <td className="p-2 text-right">{fmt(snap?.score?.buckets?.growth)}</td>
                    <td className="p-2 text-right">{fmt(snap?.score?.buckets?.momentum_flow)}</td>
                    <td className="p-2 text-right">{fmt(snap?.score?.buckets?.solvency)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </main>
  );
}

function fmt(n: number | null | undefined) {
  if (n === null || n === undefined || isNaN(Number(n))) return '-';
  return Number(n).toFixed(0);
}

function scoreColor(score: number | null | undefined) {
  if (score === null || score === undefined) return '';
  if (score >= 70) return 'text-green-400';
  if (score >= 40) return 'text-yellow-300';
  return 'text-red-400';
}
