import './globals.css';
import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'Stock Score',
  description: '투자 매력도 점수화 웹앱',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ko">
      <body className="min-h-screen antialiased bg-[#181a20] text-white">
        <header className="border-b border-white/10 bg-[#20222a]">
          <div className="max-w-5xl mx-auto px-4 py-3 flex items-center gap-4">
            <a href="/" className="font-semibold">Stock Score</a>
            <nav className="text-sm text-gray-300 flex items-center gap-3">
              <a href="/" className="hover:underline">Home</a>
              <a href="/search" className="hover:underline">Search</a>
              <a href="/performance" className="hover:underline text-blue-400">Performance</a>
              <a href="/backtest" className="hover:underline text-green-400">Backtest</a>
              <a href="/admin/pdf-review" className="hover:underline text-purple-400">PDF Review</a>
            </nav>
          </div>
        </header>
        <div className="max-w-5xl mx-auto">
          {children}
        </div>
      </body>
    </html>
  );
}
