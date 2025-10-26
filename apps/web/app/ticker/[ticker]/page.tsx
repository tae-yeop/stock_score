

import React, { Suspense } from 'react'
import Link from 'next/link'
import DriverDetails from './components/DriverDetails'

function formatNum(n: number | null | undefined, digits = 2) {
  if (n === null || n === undefined || isNaN(Number(n))) return '-';
  return Number(n).toLocaleString(undefined, { maximumFractionDigits: digits, minimumFractionDigits: digits });
}

function scoreColor(score: number | null | undefined) {
  if (score === null || score === undefined) return '';
  if (score >= 70) return 'text-green-400';
  if (score >= 40) return 'text-yellow-300';
  return 'text-red-400';
}

function badgeColor(level: string | null | undefined) {
  if (!level) return 'bg-gray-700 text-gray-200';
  if (level === 'high') return 'bg-green-900/60 text-green-300 border-green-600/50';
  if (level === 'med') return 'bg-yellow-900/50 text-yellow-200 border-yellow-600/40';
  return 'bg-red-900/60 text-red-200 border-red-700/60';
}

// 버킷별 지표 설명
const bucketInfo: Record<string, { description: string; calculation: string; metrics: string[] }> = {
  'valuation': {
    description: '밸류에이션 매력도',
    calculation: '낮은 밸류에이션 배수일수록 높은 점수. 피어 대비 상대적 저평가 정도',
    metrics: ['EV/EBITDA', 'FCF Yield', 'P/E Ratio']
  },
  'quality_profit': {
    description: '수익성 및 현금 창출 능력',
    calculation: '높은 마진과 현금전환율일수록 높은 점수. 지속가능한 수익성 평가',
    metrics: ['EBIT Margin', 'FCF Margin', 'Cash Conversion']
  },
  'growth': {
    description: '매출 및 이익 성장성',
    calculation: '과거 3년 CAGR 기준. 높은 성장률일수록 높은 점수',
    metrics: ['Revenue 3Y CAGR', 'EPS 3Y CAGR']
  },
  'momentum_flow': {
    description: '주가 모멘텀 및 자금 흐름',
    calculation: '1/3/6개월 상대강도. 시장 대비 초과 수익률 기준',
    metrics: ['1M RS', '3M RS', '6M RS', 'Volume Trend']
  },
  'solvency': {
    description: '재무 건전성 및 안정성',
    calculation: '낮은 부채비율과 높은 이자커버리지일수록 높은 점수',
    metrics: ['Debt/EBITDA', 'Interest Coverage', 'Current Ratio']
  },
  'shareholder_return': {
    description: '주주환원 정책',
    calculation: '자사주 매입과 배당을 통한 주주가치 제고 노력',
    metrics: ['Net Buyback Yield', 'Dividend Coverage']
  },
  'sector_policy': {
    description: '섹터 및 정책 수혜도',
    calculation: 'ETF 자금 흐름과 정책적 수혜 여부를 종합 평가',
    metrics: ['Sector ETF Flow', 'Policy Impact Score']
  },
  'risk_flags': {
    description: '회계 및 운영 리스크',
    calculation: '높은 발생주의 회계와 기타 위험 요소. 낮을수록 좋음',
    metrics: ['Accruals Ratio', 'Audit Flags']
  }
};

async function getSnapshot(ticker: string) {
  const url = process.env.API_URL ?? 'http://localhost:8000';
  const controller = new AbortController();
  const t = setTimeout(() => controller.abort(), 15000);
  try {
    const res = await fetch(`${url}/v1/tickers/${ticker}/snapshot`, { cache: 'no-store', signal: controller.signal });
    if (!res.ok) throw new Error('Failed to fetch snapshot');
    return res.json();
  } finally {
    clearTimeout(t);
  }
}

async function getROICWACC(ticker: string) {
  const url = process.env.API_URL ?? 'http://localhost:8000';
  const controller = new AbortController();
  const t = setTimeout(() => controller.abort(), 15000);
  try {
    const res = await fetch(`${url}/v1/tickers/${ticker}/roic-wacc`, { cache: 'no-store', signal: controller.signal });
    if (!res.ok) throw new Error('Failed to fetch ROIC-WACC');
    return res.json();
  } finally {
    clearTimeout(t);
  }
}

function LoadingSpinner() {
  return (
    <div className="flex flex-col items-center justify-center py-12">
      <div className="animate-spin rounded-full h-8 w-8 border-t-2 border-b-2 border-blue-400 mb-2"></div>
      <div className="text-gray-400">Loading...</div>
    </div>
  );
}

export default async function TickerPage({ params }: { params: { ticker: string } }) {
  let snapshot: any = null;
  let roicWacc: any = null;
  let error: string | null = null;
  let isDemo = false;
  
  try {
    [snapshot, roicWacc] = await Promise.all([
      getSnapshot(params.ticker),
      getROICWACC(params.ticker).catch(() => null) // Optional, don't fail if not available
    ]);
    
    // 더미 데이터 감지 (모든 버킷 점수가 0이면 더미)
    if (snapshot?.score?.total === 0 && 
        Object.values(snapshot?.score?.buckets || {}).every((v: any) => v === 0)) {
      isDemo = true;
    }
  } catch (e: any) {
    error = e?.message || 'Unknown error';
  }

  return (
    <main className="p-4 min-h-screen bg-[#181a20] text-white">
      <div className="max-w-4xl mx-auto">
        <div className="flex items-center justify-between mb-4">
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-2xl md:text-3xl font-semibold">{params.ticker.toUpperCase()} Snapshot</h1>
              {isDemo && (
                <div className="px-2 py-1 bg-yellow-900/50 text-yellow-200 border border-yellow-600/40 rounded text-xs">
                  📊 데모 데이터
                </div>
              )}
            </div>
            <p className="text-sm text-gray-400">as of {snapshot?.as_of_date ?? '-'}</p>
          </div>
          <div className="flex gap-2 text-sm">
            <a href={`/peers/${params.ticker}`} className="text-blue-400 hover:text-blue-300">View peers →</a>
            <a href={`/timeline/${params.ticker}`} className="text-blue-400 hover:text-blue-300">Timeline →</a>
            <a href={`/admin/leading/${params.ticker}`} className="text-purple-400 hover:text-purple-300">Leading Indicators →</a>
          </div>
        </div>

        {error ? (
          <div className="bg-red-900 text-red-200 rounded p-4 my-8">
            <div className="font-medium mb-2">❌ 데이터 로딩 실패</div>
            <div className="text-sm mb-3">{error}</div>
            <div className="text-xs bg-red-800/50 p-3 rounded">
              <div className="font-medium mb-1">해결 방법:</div>
              <ul className="list-disc list-inside space-y-1">
                <li>API 서버가 실행 중인지 확인 (localhost:8000)</li>
                <li>apps/api/.env 파일에 API 키들을 설정하세요:</li>
                <li className="ml-4">- ALPHAVANTAGE_API_KEY: <a href="https://www.alphavantage.co/support/#api-key" className="text-blue-300 underline" target="_blank">무료 발급</a></li>
                <li className="ml-4">- FMP_API_KEY: <a href="https://financialmodelingprep.com/developer/docs" className="text-blue-300 underline" target="_blank">무료 발급</a></li>
              </ul>
            </div>
          </div>
        ) : !snapshot ? (
          <LoadingSpinner />
        ) : (
          <>
            {isDemo && (
              <div className="mb-4 p-3 bg-blue-900/20 border border-blue-600/30 rounded text-sm">
                <div className="flex items-center gap-2 mb-2">
                  <span>💡</span>
                  <span className="font-medium">실제 데이터를 보려면</span>
                </div>
                <div className="text-gray-300">
                  API 키를 설정하고 서버를 재시작하세요. 그러면 {params.ticker}의 실제 재무 데이터와 점수를 확인할 수 있습니다.
                </div>
              </div>
            )}
            
            {/* 자동 재무제표 분석 상태 */}
            <div className="mb-4 p-3 bg-green-900/20 border border-green-600/30 rounded text-sm">
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-2">
                  <span>📈</span>
                  <span className="font-medium">자동 재무제표 분석</span>
                </div>
                <a 
                  href={`/ticker/${params.ticker}/auto-financials`}
                  className="px-3 py-1 bg-green-700 hover:bg-green-600 rounded text-xs text-white transition-colors"
                >
                  선행지표 분석 →
                </a>
              </div>
              <div className="text-gray-300">
                최신 10-K, 10-Q 재무제표에서 자동으로 선행지표를 추출합니다: RPO, Backlog, Book-to-Bill, NRR, TCV, Deferred Revenue
              </div>
              <div className="mt-2 text-xs text-gray-400">
                출처: SEC EDGAR XBRL 데이터 + AI OCR 추출 + 수동 검증
              </div>
            </div>
            
            {snapshot.kill_switch?.applied ? (
              <div className="mt-3 p-3 rounded border border-yellow-600/40 bg-yellow-900/40 text-yellow-200 text-sm">
                Kill switch active (reason: {snapshot.kill_switch?.reason ?? 'n/a'}). Total score capped at 40.
              </div>
            ) : null}
            <section className="mt-4">
              <div className="rounded border border-white/10 p-4 bg-[#20222a] transition-shadow hover:shadow-lg active:scale-[0.98]">
                <div className="text-sm text-gray-400">Total Score</div>
                <div className={`text-4xl font-bold ${scoreColor(snapshot.score?.total)}`}>{formatNum(snapshot.score?.total, 0)}</div>
                <div className="mt-3 flex items-center gap-2 text-sm">
                  <span className="text-gray-400">Data Quality</span>
                  <span className={`px-2 py-0.5 rounded border ${badgeColor(snapshot.quality_badge)}`}>
                    {snapshot.quality_badge?.toUpperCase?.() ?? '—'}
                  </span>
                </div>
                <div className="mt-3">
                  <Link href={`/peers/${params.ticker}`} className="text-sm text-blue-300 hover:underline">View peers →</Link>
                </div>
              </div>
            </section>

            <section className="mt-6">
              <h2 className="font-medium mb-2">Bucket Scores</h2>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {Object.entries(snapshot?.score?.buckets ?? {}).map(([k, v]: any) => {
                  const info = bucketInfo[k];
                  return (
                    <div key={k} className="p-3 border border-white/10 rounded bg-[#20222a] group relative">
                      <div className="flex items-center justify-between">
                        <div className="text-sm text-gray-400">{k.replace('_', ' ')}</div>
                        <div className="text-xs text-gray-400 opacity-75 group-hover:opacity-100">
                          ℹ️
                        </div>
                      </div>
                      
                      {/* Tooltip */}
                      <div className="absolute top-0 right-0 mt-8 mr-4 w-80 bg-gray-900 border border-white/20 rounded p-3 text-xs opacity-0 group-hover:opacity-100 transition-opacity z-10 pointer-events-none">
                        <div className="font-medium mb-1">{info?.description}</div>
                        <div className="text-gray-300 mb-2">{info?.calculation}</div>
                        <div className="text-gray-400">
                          주요 지표: {info?.metrics.join(', ')}
                        </div>
                        <div className="text-gray-400 mt-1 text-xs">
                          출처: Alpha Vantage, FMP API
                        </div>
                      </div>
                      
                      <div className={`text-xl font-semibold ${scoreColor(Number(v))}`}>{formatNum(Number(v), 0)}</div>
                      <div className="text-xs text-gray-500 mt-1">
                        {Number(v) >= 70 ? '매우 좋음' : Number(v) >= 40 ? '보통' : '개선 필요'}
                      </div>
                    </div>
                  );
                })}
              </div>
            </section>

            <section className="mt-6">
              <h2 className="font-medium mb-2">Top 3 Drivers</h2>
              <div className="grid gap-4 md:grid-cols-2">
                {(snapshot.drivers || []).map((d: any) => (
                  <DriverDetails key={d.label} driver={d} />
                ))}
              </div>
            </section>

            {/* ROIC-WACC Section (Sprint 6) */}
            {roicWacc && (
              <section className="mt-8">
                <h2 className="font-medium mb-2">ROIC vs WACC Analysis</h2>
                <div className="border border-white/10 rounded p-4 bg-[#20222a]">
                  <div className="grid grid-cols-3 gap-4 mb-4">
                    <div className="text-center">
                      <div className="text-sm text-gray-400">ROIC</div>
                      <div className="text-2xl font-bold text-blue-400">{formatNum(roicWacc.roic, 1)}%</div>
                    </div>
                    <div className="text-center">
                      <div className="text-sm text-gray-400">WACC</div>
                      <div className="text-2xl font-bold text-gray-300">{formatNum(roicWacc.wacc, 1)}%</div>
                    </div>
                    <div className="text-center">
                      <div className="text-sm text-gray-400">Spread</div>
                      <div className={`text-2xl font-bold ${roicWacc.roic_wacc_spread > 0 ? 'text-green-400' : 'text-red-400'}`}>
                        {roicWacc.roic_wacc_spread > 0 ? '+' : ''}{formatNum(roicWacc.roic_wacc_spread, 1)}%
                      </div>
                    </div>
                  </div>
                  <div className="text-xs text-gray-500 border-t border-white/10 pt-3">
                    <details>
                      <summary className="cursor-pointer hover:text-gray-400">Calculation Assumptions</summary>
                      <p className="mt-2">{roicWacc.assumptions}</p>
                      <p className="mt-1">NOPAT: ${formatNum(roicWacc.nopat, 1)}B | Invested Capital: ${formatNum(roicWacc.invested_capital, 1)}B</p>
                    </details>
                  </div>
                </div>
              </section>
            )}

            {/* Upside Score Section (Sprint 6) */}
            {snapshot?.score?.uplift?.leading_contracts && (
              <section className="mt-8">
                <h2 className="font-medium mb-2">Upside Score</h2>
                <div className="border border-green-600/30 rounded p-4 bg-green-900/20">
                  <div className="flex items-center justify-between">
                    <div>
                      <div className="text-sm text-gray-400">Leading Contracts Uplift</div>
                      <div className="text-2xl font-bold text-green-400">+{formatNum(snapshot.score.uplift.leading_contracts, 1)} pts</div>
                    </div>
                    <div className="text-right">
                      <div className="text-xs text-gray-400">Indicators Present</div>
                      <div className="text-sm">
                        {snapshot.score.uplift.leading_indicators ? [
                          snapshot.score.uplift.leading_indicators.rpo && 'RPO',
                          snapshot.score.uplift.leading_indicators.backlog && 'Backlog',
                          snapshot.score.uplift.leading_indicators.book_to_bill && 'Book-to-Bill',
                          snapshot.score.uplift.leading_indicators.nrr && 'NRR',
                          snapshot.score.uplift.leading_indicators.tcv && 'TCV',
                          snapshot.score.uplift.leading_indicators.deferred_revenue && 'Deferred'
                        ].filter(Boolean).join(', ') || 'None' : 'None'}
                      </div>
                    </div>
                  </div>
                </div>
              </section>
            )}

            <section className="mt-8">
              <div className="flex items-center justify-between mb-2">
                <h2 className="font-medium">Metric Breakdown</h2>
                <div className="text-xs text-gray-400">
                  실시간 업데이트 • 피어 대비 정규화
                </div>
              </div>
              {Array.isArray(snapshot.metric_breakdown) && snapshot.metric_breakdown.length > 0 ? (
                <div className="grid gap-4 sm:grid-cols-2">
                  {snapshot.metric_breakdown.map((m: any) => (
                    <div key={m.name} className="p-3 border border-white/10 rounded bg-[#20222a] transition-shadow hover:shadow-md group">
                      <div className="flex items-center justify-between">
                        <div className="font-medium">{m.name.replace('_', ' ')} 
                          <span className="text-gray-400 text-sm ml-1">({m.bucket?.replace('_', ' ')})</span>
                        </div>
                        <div className={`text-sm font-semibold ${scoreColor(m.score_0_100)}`}>
                          {formatNum(m.score_0_100, 0)}
                        </div>
                      </div>
                      <div className="text-gray-400 text-sm mt-1">
                        <div>원시값: <span className="text-white">{formatNum(m.raw_value)}</span></div>
                        <div className="flex items-center justify-between mt-1">
                          <span>출처: {m.source ?? 'API'}</span>
                          <span className="text-xs">갱신: {m.last_updated?.split('T')[0] ?? '-'}</span>
                        </div>
                      </div>
                      
                      {/* 진행바 */}
                      <div className="mt-2 h-2 bg-gray-800 rounded overflow-hidden">
                        <div 
                          className={`h-full transition-all ${
                            m.score_0_100 >= 70 ? 'bg-green-500' :
                            m.score_0_100 >= 40 ? 'bg-yellow-500' : 'bg-red-500'
                          }`}
                          style={{ width: `${Math.max(5, Math.min(95, m.score_0_100 || 0))}%` }}
                        ></div>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="p-4 border border-white/10 rounded bg-[#20222a] text-gray-300">
                  <div className="flex items-center gap-2 mb-2">
                    <span>⚙️</span>
                    <span className="font-medium">데이터 수집 대기 중</span>
                  </div>
                  <div className="text-sm text-gray-400 mb-3">
                    API 키 설정 후 실제 지표들이 표시됩니다.
                  </div>
                  <div className="text-xs bg-gray-800/50 p-3 rounded">
                    <div className="font-medium mb-1">설정 방법:</div>
                    <ul className="space-y-1">
                      <li>1. apps/api/.env 파일에 API 키 추가</li>
                      <li>2. API 서버 재시작</li>
                      <li>3. 페이지 새로고침으로 최신 데이터 확인</li>
                    </ul>
                  </div>
                </div>
              )}
              
              {/* 데이터 품질 및 출처 설명 */}
              <div className="mt-4 p-3 bg-gray-800/50 rounded border border-white/10">
                <h3 className="font-medium mb-2 text-sm">📊 데이터 품질 및 출처</h3>
                <div className="text-xs text-gray-300 space-y-1">
                  <div>• <span className="font-medium">높음(HIGH):</span> 공식 재무제표 + 실시간 시세 데이터</div>
                  <div>• <span className="font-medium">보통(MED):</span> 일부 추정치 포함 또는 지연된 데이터</div>
                  <div>• <span className="font-medium">낮음(LOW):</span> 다수 추정치 또는 3개월 이상 지연</div>
                  <div className="mt-2 pt-2 border-t border-white/10">
                    <span className="font-medium">주요 출처:</span> Alpha Vantage (시세), FMP (재무), SEC EDGAR (공시), FRED (거시)
                  </div>
                </div>
              </div>
            </section>
          </>
        )}
      </div>
    </main>
  );
}
