import React from 'react'
import Link from 'next/link'

function formatNum(n: number | null | undefined, digits = 2) {
  if (n === null || n === undefined || isNaN(Number(n))) return '-';
  return Number(n).toLocaleString(undefined, { maximumFractionDigits: digits, minimumFractionDigits: digits });
}

function formatCurrency(n: number | null | undefined) {
  if (n === null || n === undefined || isNaN(Number(n))) return '-';
  const value = Number(n);
  if (value >= 1_000_000_000) {
    return `$${(value / 1_000_000_000).toFixed(1)}B`;
  } else if (value >= 1_000_000) {
    return `$${(value / 1_000_000).toFixed(1)}M`;
  } else if (value >= 1_000) {
    return `$${(value / 1_000).toFixed(1)}K`;
  }
  return `$${value.toFixed(0)}`;
}

function scoreColor(score: string) {
  switch (score) {
    case 'excellent': return 'text-green-400';
    case 'strong': case 'good': return 'text-green-300';
    case 'moderate': return 'text-yellow-300';
    case 'weak': case 'concerning': return 'text-red-400';
    default: return 'text-gray-400';
  }
}

function scoreBadge(score: string) {
  switch (score) {
    case 'excellent': return 'bg-green-900/60 text-green-300 border-green-600/50';
    case 'strong': case 'good': return 'bg-green-900/40 text-green-300 border-green-600/40';
    case 'moderate': return 'bg-yellow-900/50 text-yellow-200 border-yellow-600/40';
    case 'weak': case 'concerning': return 'bg-red-900/60 text-red-200 border-red-700/60';
    default: return 'bg-gray-700 text-gray-200 border-gray-600';
  }
}

async function getAutoFinancials(ticker: string) {
  const url = process.env.API_URL ?? 'http://localhost:8000';
  const controller = new AbortController();
  const t = setTimeout(() => controller.abort(), 30000); // Longer timeout for SEC data
  try {
    const res = await fetch(`${url}/v1/tickers/${ticker}/auto-financials`, { 
      cache: 'no-store', 
      signal: controller.signal 
    });
    if (!res.ok) throw new Error('Failed to fetch auto financials');
    return res.json();
  } finally {
    clearTimeout(t);
  }
}

function LoadingSpinner() {
  return (
    <div className="flex flex-col items-center justify-center py-12">
      <div className="animate-spin rounded-full h-8 w-8 border-t-2 border-b-2 border-blue-400 mb-2"></div>
      <div className="text-gray-400">SEC 데이터 분석 중...</div>
      <div className="text-xs text-gray-500 mt-1">최대 30초 소요</div>
    </div>
  );
}

export default async function AutoFinancialsPage({ params }: { params: { ticker: string } }) {
  let financials: any = null;
  let error: string | null = null;
  
  try {
    financials = await getAutoFinancials(params.ticker);
  } catch (e: any) {
    error = e?.message || 'Unknown error';
  }

  return (
    <main className="p-4 min-h-screen bg-[#181a20] text-white">
      <div className="max-w-4xl mx-auto">
        <div className="flex items-center justify-between mb-6">
          <div>
            <div className="flex items-center gap-3 mb-2">
              <Link 
                href={`/ticker/${params.ticker}`}
                className="text-blue-400 hover:text-blue-300 text-sm"
              >
                ← {params.ticker.toUpperCase()} 스냅샷
              </Link>
            </div>
            <h1 className="text-2xl md:text-3xl font-semibold">자동 재무제표 분석</h1>
            <p className="text-gray-400">SEC EDGAR 기반 선행지표 추출</p>
          </div>
        </div>

        {error ? (
          <div className="bg-red-900 text-red-200 rounded p-4 my-8">
            <div className="font-medium mb-2">❌ 분석 실패</div>
            <div className="text-sm mb-3">{error}</div>
            <div className="text-xs bg-red-800/50 p-3 rounded">
              <div className="font-medium mb-1">가능한 원인:</div>
              <ul className="list-disc list-inside space-y-1">
                <li>SEC 데이터베이스에서 {params.ticker} 찾을 수 없음</li>
                <li>최근 SEC 공시 파일(10-K, 10-Q)이 없음</li>
                <li>SEC API 서버 일시적 오류</li>
                <li>네트워크 연결 문제</li>
              </ul>
              <div className="mt-2 pt-2 border-t border-red-700">
                <span className="font-medium">해결 방법:</span> 다른 티커를 시도하거나 몇 분 후 다시 시도해보세요.
              </div>
            </div>
          </div>
        ) : !financials ? (
          <LoadingSpinner />
        ) : (
          <>
            {/* 분석 상태 */}
            <section className="mb-6">
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <div className="p-4 border border-white/10 rounded bg-[#20222a]">
                  <div className="text-sm text-gray-400">분석 상태</div>
                  <div className={`text-lg font-semibold ${
                    financials.extraction_status === 'success' ? 'text-green-400' : 'text-red-400'
                  }`}>
                    {financials.extraction_status === 'success' ? '✅ 성공' : '❌ 실패'}
                  </div>
                </div>
                
                <div className="p-4 border border-white/10 rounded bg-[#20222a]">
                  <div className="text-sm text-gray-400">분석된 공시</div>
                  <div className="text-lg font-semibold text-blue-400">
                    {financials.filings_analyzed?.length || 0}개
                  </div>
                </div>
                
                <div className="p-4 border border-white/10 rounded bg-[#20222a]">
                  <div className="text-sm text-gray-400">추출된 지표</div>
                  <div className="text-lg font-semibold text-purple-400">
                    {Object.keys(financials.leading_indicators || {}).length}개
                  </div>
                </div>
                
                <div className="p-4 border border-white/10 rounded bg-[#20222a]">
                  <div className="text-sm text-gray-400">업사이드 점수</div>
                  <div className="text-lg font-semibold text-green-400">
                    +{formatNum(financials.uplift_score?.total_uplift_points, 1)} pts
                  </div>
                </div>
              </div>
            </section>

            {/* 선행지표 상세 */}
            <section className="mb-6">
              <h2 className="font-medium mb-4">추출된 선행지표</h2>
              {Object.keys(financials.leading_indicators || {}).length > 0 ? (
                <div className="grid gap-4 sm:grid-cols-2">
                  {Object.entries(financials.leading_indicators).map(([key, value]: [string, any]) => {
                    const score = financials.uplift_score?.indicator_breakdown?.[key] || 'unknown';
                    const isPercentage = key.includes('retention') || key.includes('ratio');
                    
                    return (
                      <div key={key} className="p-4 border border-white/10 rounded bg-[#20222a]">
                        <div className="flex items-center justify-between mb-2">
                          <div className="font-medium text-sm">
                            {key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}
                          </div>
                          <div className={`px-2 py-1 rounded border text-xs ${scoreBadge(score)}`}>
                            {score}
                          </div>
                        </div>
                        <div className="text-2xl font-bold mb-1">
                          {isPercentage ? `${formatNum(value, 1)}%` : formatCurrency(value)}
                        </div>
                        <div className="text-xs text-gray-400">
                          {getIndicatorDescription(key)}
                        </div>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <div className="p-6 border border-white/10 rounded bg-[#20222a] text-center">
                  <div className="text-gray-400 mb-2">📋 선행지표 없음</div>
                  <div className="text-sm text-gray-500 mb-4">
                    최근 SEC 공시에서 주요 선행지표를 찾을 수 없습니다.
                  </div>
                  <div className="text-xs bg-gray-800/50 p-3 rounded text-left">
                    <div className="font-medium mb-1">찾는 지표들:</div>
                    <ul className="space-y-1">
                      <li>• RPO (Remaining Performance Obligations)</li>
                      <li>• Deferred Revenue (미래 수익)</li>
                      <li>• Backlog (주문 잔고)</li>
                      <li>• NRR (Net Revenue Retention)</li>
                      <li>• TCV (Total Contract Value)</li>
                    </ul>
                  </div>
                </div>
              )}
            </section>

            {/* 업사이드 스코어 상세 */}
            <section className="mb-6">
              <h2 className="font-medium mb-4">업사이드 스코어 분석</h2>
              <div className="p-4 border border-green-600/30 rounded bg-green-900/20">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <div className="text-sm text-gray-400">총 업사이드 점수</div>
                    <div className="text-3xl font-bold text-green-400 mb-1">
                      +{formatNum(financials.uplift_score?.total_uplift_points, 1)}
                    </div>
                    <div className="text-xs text-gray-400">
                      최대 {formatNum(financials.uplift_score?.max_possible, 0)}점
                    </div>
                  </div>
                  
                  <div>
                    <div className="text-sm text-gray-400">강도 평가</div>
                    <div className={`text-2xl font-bold ${scoreColor(financials.uplift_score?.strength_level)}`}>
                      {getStrengthLabel(financials.uplift_score?.strength_level)}
                    </div>
                    <div className="text-xs text-gray-400">
                      선행지표 기반 평가
                    </div>
                  </div>
                </div>
                
                {/* 점수 진행바 */}
                <div className="mt-4 h-3 bg-gray-800 rounded overflow-hidden">
                  <div 
                    className="h-full bg-gradient-to-r from-green-600 to-green-400 transition-all"
                    style={{ 
                      width: `${Math.max(5, Math.min(95, (financials.uplift_score?.total_uplift_points / financials.uplift_score?.max_possible) * 100))}%` 
                    }}
                  ></div>
                </div>
              </div>
            </section>

            {/* 분석된 공시 파일 */}
            <section className="mb-6">
              <h2 className="font-medium mb-4">분석된 SEC 공시</h2>
              {financials.filings_analyzed?.length > 0 ? (
                <div className="space-y-3">
                  {financials.filings_analyzed.map((filing: any, index: number) => (
                    <div key={index} className="p-3 border border-white/10 rounded bg-[#20222a]">
                      <div className="flex items-center justify-between">
                        <div>
                          <div className="font-medium">{filing.form_type}</div>
                          <div className="text-sm text-gray-400">
                            공시일: {filing.filing_date} | 보고일: {filing.report_date || '-'}
                          </div>
                        </div>
                        <div className="text-xs text-gray-400">
                          지표 {filing.indicators_found?.length || 0}개 발견
                        </div>
                      </div>
                      {filing.indicators_found?.length > 0 && (
                        <div className="mt-2 text-xs">
                          <span className="text-gray-400">발견된 지표: </span>
                          <span className="text-blue-300">
                            {filing.indicators_found.join(', ')}
                          </span>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <div className="p-4 border border-white/10 rounded bg-[#20222a] text-gray-400">
                  분석된 공시 파일이 없습니다.
                </div>
              )}
            </section>

            {/* 데이터 출처 및 신뢰성 */}
            <section className="mb-6">
              <div className="p-4 bg-gray-800/50 rounded border border-white/10">
                <h3 className="font-medium mb-3 text-sm">📊 데이터 출처 및 신뢰성</h3>
                <div className="grid gap-4 sm:grid-cols-2 text-xs">
                  <div>
                    <div className="font-medium mb-2">데이터 출처</div>
                    <ul className="space-y-1 text-gray-300">
                      <li>• SEC EDGAR XBRL 구조화 데이터</li>
                      <li>• SEC EDGAR HTML 텍스트 추출</li>
                      <li>• 10-K, 10-Q 공식 공시 문서</li>
                    </ul>
                  </div>
                  
                  <div>
                    <div className="font-medium mb-2">업데이트 주기</div>
                    <ul className="space-y-1 text-gray-300">
                      <li>• 자동: 매일 1회</li>
                      <li>• 캐시: 24시간</li>
                      <li>• 다음 업데이트: {financials.next_update?.split('T')[0]}</li>
                    </ul>
                  </div>
                </div>
                
                <div className="mt-3 pt-3 border-t border-white/10">
                  <div className="font-medium mb-1">주의사항</div>
                  <div className="text-gray-300">
                    • SEC 공시 기반으로 추출된 데이터로, 실제 기업 보고와 차이가 있을 수 있습니다<br/>
                    • 지표별 정의는 회사마다 다를 수 있으며, 수동 검증이 필요합니다<br/>
                    • 투자 결정 시 추가적인 실사(Due Diligence)를 권장합니다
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

function getIndicatorDescription(key: string): string {
  const descriptions: Record<string, string> = {
    'remaining_performance_obligations': '미이행 계약 의무 - 향후 인식될 매출',
    'deferred_revenue': '이연수익 - 선수금으로 받은 미래 매출',
    'backlog': '주문잔고 - 확정된 주문 중 미출하 부분',
    'total_contract_value': '총 계약 가치 - 체결된 계약의 총 규모',
    'net_revenue_retention': '순매출 유지율 - 기존 고객 매출 증감률',
    'contract_assets': '계약자산 - 용역 제공했으나 미수령 대금'
  };
  return descriptions[key] || '상세 설명 없음';
}

function getStrengthLabel(strength: string): string {
  const labels: Record<string, string> = {
    'excellent': '매우 강함',
    'strong': '강함',
    'moderate': '보통',
    'weak': '약함',
    'unknown': '알 수 없음'
  };
  return labels[strength] || strength;
}
