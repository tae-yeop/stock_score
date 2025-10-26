import Link from 'next/link'

async function searchTickers(q: string) {
  const url = process.env.API_URL ?? 'http://localhost:8000';
  const res = await fetch(`${url}/v1/tickers/search?q=${encodeURIComponent(q)}`, { cache: 'no-store' });
  if (!res.ok) return [];
  return res.json();
}

export default async function SearchPage({ searchParams }: { searchParams: { q?: string } }) {
  const q = (searchParams?.q ?? '').trim();
  const results = q ? await searchTickers(q) : [];
  return (
    <main className="p-6 min-h-screen bg-[#181a20] text-white">
      <div className="max-w-2xl mx-auto">
        <h1 className="text-2xl font-semibold mb-4">Search</h1>
        <form action="/search" className="flex gap-2">
          <input
            name="q"
            defaultValue={q}
            placeholder="Ticker or company name"
            className="flex-1 px-3 py-2 rounded bg-[#20222a] border border-white/10 outline-none"
          />
          <button className="px-4 py-2 rounded bg-blue-600 hover:bg-blue-500">Search</button>
        </form>

        {q && (
          <div className="mt-6">
            <div className="text-sm text-gray-400 mb-2">Results for: {q}</div>
            {results.length === 0 ? (
              <div className="p-4 border border-white/10 rounded bg-[#20222a] text-gray-300">
                No results
                <div className="text-xs text-gray-500 mt-1">Tip: Set FMP_API_KEY in apps/api/.env and restart API.</div>
              </div>
            ) : (
              <ul className="space-y-2">
                {results.map((r: any) => (
                  <li key={r.ticker} className="p-3 border border-white/10 rounded bg-[#20222a]">
                    <div className="flex items-center justify-between">
                      <div>
                        <div className="font-medium">{r.ticker}</div>
                        <div className="text-xs text-gray-400">{r.name ?? '-'} {r.exchange ? `· ${r.exchange}` : ''}</div>
                      </div>
                      <Link href={`/ticker/${r.ticker}`} className="text-blue-300 hover:underline">Open →</Link>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </div>
    </main>
  );
}



