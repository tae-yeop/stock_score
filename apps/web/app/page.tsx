async function getSystemHealth() {
  const url = process.env.API_URL ?? 'http://localhost:8000';
  try {
    const res = await fetch(`${url}/v1/system/health`, { 
      cache: 'no-store',
      headers: {
        'Accept': 'application/json',
        'User-Agent': 'stock-score-web/1.0'
      }
    });
    if (!res.ok) throw new Error('Health check failed');
    return res.json();
  } catch (error) {
    return null;
  }
}

async function getMacro() {
  const url = process.env.API_URL ?? 'http://localhost:8000';
  
  // 재시도 로직 with exponential backoff
  const maxRetries = 3;
  let lastError: Error | null = null;
  
  for (let attempt = 1; attempt <= maxRetries; attempt++) {
    const controller = new AbortController();
    const timeout = 5000 + (attempt * 5000); // 5s, 10s, 15s
    const t = setTimeout(() => controller.abort(), timeout);
    
    try {
      const res = await fetch(`${url}/v1/macro/snapshot`, { 
        cache: 'no-store', 
        signal: controller.signal,
        headers: {
          'Accept': 'application/json',
          'User-Agent': 'stock-score-web/1.0'
        }
      });
      
      clearTimeout(t);
      
      if (!res.ok) {
        throw new Error(`HTTP ${res.status}: ${res.statusText}`);
      }
      
      const data = await res.json();
      console.log(`✅ Macro data loaded successfully on attempt ${attempt}`);
      return data;
      
    } catch (error: any) {
      clearTimeout(t);
      lastError = error;
      
      console.warn(`⚠️ Attempt ${attempt}/${maxRetries} failed:`, error.message);
      
      // 마지막 시도가 아니면 잠시 대기
      if (attempt < maxRetries) {
        const delay = Math.min(1000 * Math.pow(2, attempt - 1), 5000); // 1s, 2s, 4s (max 5s)
        await new Promise(resolve => setTimeout(resolve, delay));
      }
    }
  }
  
  // 모든 재시도 실패
  throw lastError || new Error('All retry attempts failed');
}

function formatNum(val: any, decimals = 1): string {
  if (val == null) return '—';
  if (typeof val === 'number') return val.toFixed(decimals);
  return String(val);
}

// 데이터 출처 정보
const dataSourceInfo: Record<string, { source: string; description: string; calculation: string }> = {
  'rate10y': {
    source: 'FRED (연준 경제데이터)',
    description: '미국 10년 국채 수익률',
    calculation: '최근 10년 대비 백분위수로 점수 산출. 높을수록 긴축적 환경'
  },
  'dxy_like': {
    source: 'FRED (연준 경제데이터)',
    description: '달러 가중 지수',
    calculation: '최근 10년 대비 백분위수. 높을수록 달러 강세'
  },
  'brent_wti': {
    source: 'EIA (미국 에너지정보청)',
    description: '브렌트유 가격',
    calculation: '최근 10년 대비 백분위수. 높을수록 인플레이션 압력'
  },
  'ig_oas': {
    source: 'FRED (연준 경제데이터)',
    description: '투자등급 회사채 스프레드',
    calculation: '최근 10년 대비 백분위수. 높을수록 신용 위험 확대'
  },
  'm2_yoy': {
    source: 'FRED (연준 경제데이터)',
    description: 'M2 통화량 전년 대비 증감률',
    calculation: '최근 10년 대비 백분위수. 높을수록 유동성 확대'
  }
};

export default async function Home() {
  let macro: any = null;
  let health: any = null;
  let error: string | null = null;
  let isDemo = false;
  let apiServerDown = false;
  
  try {
    // 시스템 상태와 거시 데이터를 병렬로 가져오기
    [health, macro] = await Promise.all([
      getSystemHealth(),
      getMacro()
    ]);
    
    // 더미 데이터인지 확인 (모든 값이 정확히 특정 값이면 더미)
    if (macro?.series?.length === 5 && 
        macro.series.some((s: any) => s.value === 4.0 || s.value === 105 || s.value === 80)) {
      isDemo = true;
    }
  } catch (e: any) {
    error = e?.message || 'Unknown error';
    
    // API 서버 연결 실패 감지
    if (error.includes('fetch') || error.includes('ECONNREFUSED') || 
        error.includes('AbortError') || error.includes('NetworkError')) {
      apiServerDown = true;
    }
  }
  
  return (
    <main className="p-6">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-semibold">거시 스냅샷</h1>
        <div className="flex items-center gap-2">
          {isDemo && (
            <div className="px-3 py-1 bg-yellow-900/50 text-yellow-200 border border-yellow-600/40 rounded text-sm">
              📊 데모 데이터
            </div>
          )}
          {health && (
            <div className={`px-3 py-1 rounded text-xs border ${
              health.api_keys_configured?.FRED_API_KEY 
                ? 'bg-green-900/50 text-green-300 border-green-600/40'
                : 'bg-red-900/50 text-red-300 border-red-600/40'
            }`}>
              {health.api_keys_configured?.FRED_API_KEY ? '🔑 API 연결됨' : '🔑 API 키 필요'}
            </div>
          )}
        </div>
      </div>
      
      {error ? (
        <div className="mt-4 p-4 rounded bg-red-900 text-red-200">
          <div className="font-medium mb-2">
            {apiServerDown ? '🔄 API 서버 연결 중...' : '❌ 데이터 로딩 실패'}
          </div>
          <div className="text-sm mb-3">
            {apiServerDown 
              ? 'API 서버가 시작 중이거나 연결이 지연되고 있습니다. 잠시 후 자동으로 다시 시도됩니다.'
              : error
            }
          </div>
          <div className="text-xs bg-red-800/50 p-3 rounded">
            <div className="font-medium mb-1">해결 방법:</div>
            <ul className="list-disc list-inside space-y-1">
              {apiServerDown ? (
                <>
                  <li>API 서버 시작 대기 중 (일반적으로 10-30초 소요)</li>
                  <li>페이지를 새로고침하거나 잠시 후 다시 시도</li>
                  <li>서버 수동 시작: cd apps/api && uv run uvicorn app.main:app --reload --port 8000</li>
                </>
              ) : (
                <>
                  <li>API 서버가 실행 중인지 확인 (localhost:8000)</li>
                  <li>apps/api/.env 파일에 FRED_API_KEY 설정</li>
                  <li>FRED API 키는 <a href="https://fred.stlouisfed.org/docs/api/api_key.html" className="text-blue-300 underline" target="_blank">여기서 무료 발급</a></li>
                </>
              )}
            </ul>
          </div>
          
          {/* 새로고침 안내 */}
          {apiServerDown && (
            <div className="mt-3 pt-3 border-t border-red-700">
              <div className="text-xs text-gray-400">
                💡 브라우저 새로고침(F5)을 눌러 다시 시도하거나, API 서버가 완전히 시작될 때까지 잠시 기다려주세요.
              </div>
            </div>
          )}
        </div>
      ) : !macro ? (
        <div className="mt-4 p-4 rounded border border-white/10 bg-[#20222a] text-gray-300">Loading...</div>
      ) : (
        <>
          <div className="flex items-center gap-4 mb-4">
            <p className="text-sm text-gray-300">as of {macro.as_of_date}</p>
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-400">환경</span>
              <span className={`px-2 py-0.5 rounded border ${badge(macro.headwind_tailwind)}`}>
                {macro.headwind_tailwind ?? 'mixed'}
              </span>
            </div>
          </div>
          
          {isDemo && (
            <div className="mb-4 p-3 bg-blue-900/20 border border-blue-600/30 rounded text-sm">
              <div className="flex items-center gap-2 mb-2">
                <span>💡</span>
                <span className="font-medium">실제 데이터를 보려면</span>
              </div>
              <div className="text-gray-300">
                FRED API 키를 설정하세요: <code className="bg-gray-800 px-2 py-1 rounded">apps/api/.env</code>에 
                <code className="bg-gray-800 px-2 py-1 rounded ml-1">FRED_API_KEY=your_key</code> 추가
              </div>
              {health && (
                <div className="mt-2 text-xs text-gray-400">
                  현재 상태: {health.recommendations?.join(' • ')}
                </div>
              )}
            </div>
          )}
          
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {macro.series?.map((s: any) => {
              const info = dataSourceInfo[s.id];
              return (
                <div key={s.id} className="rounded border border-white/10 p-4 bg-[#20222a] group relative">
                  <div className="flex items-center justify-between mb-2">
                    <div className="font-medium">{s.label}</div>
                    <button className="text-gray-400 hover:text-gray-300 text-xs opacity-50 group-hover:opacity-100 transition-opacity">
                      ℹ️
                    </button>
                  </div>
                  
                  {/* Tooltip */}
                  <div className="absolute top-0 right-0 mt-8 mr-4 w-80 bg-gray-900 border border-white/20 rounded p-3 text-xs opacity-0 group-hover:opacity-100 transition-opacity z-10 pointer-events-none">
                    <div className="font-medium mb-1">{info?.description}</div>
                    <div className="text-gray-400 mb-2">출처: {info?.source}</div>
                    <div className="text-gray-300">{info?.calculation}</div>
                  </div>
                  
                  <div className="text-2xl font-bold mb-1">{formatNum(s.value)}</div>
                  <div className="text-sm text-gray-400 mb-3">
                    <span>10Y percentile: {formatNum(s.percentile10y)}%</span>
                  </div>
                  
                  {/* Mini chart visualization */}
                  <div className="relative h-8 bg-gray-800 rounded overflow-hidden mb-2">
                    <div 
                      className={`absolute left-0 top-0 h-full rounded transition-all ${
                        s.score >= 70 ? 'bg-green-500' :
                        s.score >= 40 ? 'bg-yellow-500' : 'bg-red-500'
                      }`}
                      style={{ width: `${Math.max(5, Math.min(95, s.score || 0))}%` }}
                    ></div>
                    <div className="absolute inset-0 flex items-center justify-center text-xs font-medium">
                      {formatNum(s.score, 0)} / 100
                    </div>
                  </div>
                  
                  <div className="flex items-center justify-between">
                    <div className="text-xs text-gray-500">
                      {s.score >= 70 ? '순풍' : s.score >= 40 ? '중성' : '역풍'}
                    </div>
                    <div className="text-xs text-gray-500">
                      {info?.source.split('(')[0]}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
          
          {/* 하단 설명 */}
          <div className="mt-6 p-4 bg-gray-800/50 rounded border border-white/10">
            <h3 className="font-medium mb-2">📈 점수 산출 방법</h3>
            <div className="text-sm text-gray-300 space-y-1">
              <div>• 각 지표의 최근 10년 히스토리 대비 현재 위치를 백분위수로 계산</div>
              <div>• 0-100 점수로 변환 (0: 최악, 100: 최고)</div>
              <div>• 70점 이상: 순풍, 40-70점: 중성, 40점 미만: 역풍</div>
              <div>• 전체 환경은 5개 지표의 평균으로 판단</div>
            </div>
          </div>
        </>
      )}
    </main>
  );
}

function badge(ht: string | null | undefined) {
  if (!ht) return 'bg-gray-700 text-gray-200 border-gray-600/40';
  if (ht === 'tailwind') return 'bg-green-900/60 text-green-300 border-green-600/50';
  if (ht === 'headwind') return 'bg-red-900/60 text-red-200 border-red-700/60';
  return 'bg-yellow-900/50 text-yellow-200 border-yellow-600/40';
}
