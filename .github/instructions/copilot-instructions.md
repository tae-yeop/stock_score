---
applyTo: '**'
---

Copilot Agent Instruction — 투자 매력도 점수화 웹앱
0) 미션

개인투자자용 웹앱을 MVP → 확장 순으로 점진 구축한다.

0–100 종합 매력도 점수와 버킷별 서브스코어(거시/섹터/질·수익성/성장/건전성/밸류/실적/모멘텀/환원/리스크) 및 **업사이드 가점(선행·계약 지표)**을 계산해 시각화한다.

표준화(Z-score), winsorize, 결측 처리를 철저히 지킨다.

무료·저비용 데이터 소스 우선, 이후 수집 난도를 단계적으로 높인다.

1) 기술 스택·원칙
Frontend

Next.js(App Router) + TypeScript + React(Server Components 우선)

Shadcn UI / Radix / Tailwind로 UI 구성, Recharts로 차트.

URL 상태는 nuqs 사용.

성능: “use client” 최소화, RSC/SSR 우선, Suspense·dynamic import로 지연 로딩.

Backend / Data

FastAPI + Python(함수형 우선, Pydantic v2 스키마, SQLAlchemy 2.0 또는 SQLModel)

비동기 I/O 철저: 외부 API·DB 호출은 async.

캐시: Redis(읽기 빈번 지표·거시 시계열·피어셋).

스케줄러: APScheduler 또는 워커 큐(예: RQ/Celery)로 일/주기 수집.

PDF(OCR/NLP) 파이프라인은 후속 단계(Phase 3).

데이터 과학 유틸은 pandas/numpy(분석·전처리 전용).

공통 코딩 규범

함수형/선언형, Named export, Receive an Object, Return an Object(RORO).

모든 함수에 타입 힌트/인터페이스.

가드절·초기 리턴으로 예외/에러를 최상단에서 처리.

파일·폴더 네이밍: 소문자-kebab(웹)/소문자_스네이크(파이썬).

로깅/메트릭: 서버 응답시간, 캐시 히트율, 지표 결측률.

2) 리포 구조(권장)
/apps/web           # Next.js (App Router)
/apps/api           # FastAPI
/packages/core      # 공통 타입, 스코어 산식, 지표 카탈로그
/packages/ui        # 공용 UI 컴포넌트(shadcn 확장)
/infra              # IaC/도커/compose/env 샘플


/packages/core: 스코어 엔진(표준화, winsorize, 버킷 가중, 오버라이드 규칙), 지표 정의서, 피어셋 로직, 공용 유틸.

/apps/api: 라우터(REST), 스키마(Pydantic), 서비스 레이어(데이터 수집/계산), 저장소 레이어(DB/캐시).

/apps/web: 페이지/서버 컴포넌트, 데이터 페칭(Server Actions or Route Handlers), 클라이언트 위젯 최소화.

3) 데이터 계약(최소 스키마)
공통 키

ticker, as_of_date, currency, source, quality_badge("high" | "med" | "low").

계산 결과

score.total(0–100)

score.buckets: macro, sector_policy, quality_profit, growth, solvency, valuation, earnings_guidance, momentum_flow, shareholder_return, risk_flags (각 0–100)

score.uplift.leading_contracts(업사이드 가점·선택적)

drivers.top3: 주요 상승/하락 기여항목 라벨·값

피어/거시

peerset: 동종사 배열(8–20)과 기준(업종코드, 시총필터)

macro: rate10y, dxy_like, brent_wti, ig_oas, m2_yoy (원시값·백분위·스코어)

timeline: 이벤트(earnings, guidance, policy, buyback/dividend, large_deal)와 점수 변화량

원칙: 서버→웹은 DTO(스키마화) 응답. API는 항상 버전 명시(/v1/…).

4) 지표 카탈로그 & 지표별 구현 난이도
MVP(얻기 쉽고 표시 쉬움)

밸류에이션: PE(NTM 가능 시), EV/EBITDA, EV/FCF, FCF Yield(FCF/EV)

질·수익성: EBIT 마진, FCF 마진=(CFO–CapEx)/Sales, 현금전환율=FCF/NetIncome

성장성: 매출 3Y CAGR, EPS 3Y CAGR, 변동성 패널티

모멘텀: 1/3/6M 상대강도(가중), 거래대금/회전율 Z

거시: 10Y 금리(대 MA 스프레드), DXY 대체, 유가, IG OAS, M2 YoY

환원/희석: 순매입 수익률=(자사주매입–신주발행)/시총, 배당/FCF 커버리지

리스크: Accruals=(NetIncome–CFO)/TotalAssets

확장(Phase 2)

실적/가이던스/리비전, 숏/대차, 포스트-어닝스 드리프트(20D)

섹터/정책: 섹터 상대성과 + ETF Flow Z + 수동 정책 태깅(0/5/10)

고난도(Phase 3)

선행·계약 지표(업사이드 가점): RPO/Backlog, Book-to-Bill, TCV(메가딜), ARR/MRR, Deferred Revenue, NRR

여신 특화: NPL/90+DPD, D1·C2M2, 충당금/손실률, CET1/보증부채, ABS 스프레드

PDF OCR/NLP로 IR에서 수치 추출(반자동) + 수동 검증 UI

5) 데이터 소스(무료/저비용 우선)

시세·거래: Alpha Vantage, Stooq, Yahoo Finance(yfinance; 비공식)

재무/배당: Financial Modeling Prep(무료 티어), Alpha Vantage, EDGAR/DART(XBRL)

거시: FRED(금리/달러 가중/IG OAS/M2), EIA(유가), OECD/IMF

어닝 캘린더/서프라이즈: FMP, Nasdaq(스크랩)

숏/대차: FINRA, Nasdaq(미국만 부분)

IR PDF: 기업 IR/SEC 8-K/10-Q/프레젠테이션(키워드: RPO, backlog, book-to-bill, NRR, TCV, deferred)

환경변수 표준화: ALPHAVANTAGE_API_KEY, FMP_API_KEY, REDIS_URL, DATABASE_URL, FRED_API_KEY(선택) 등.

6) 점수화 파이프라인(엔진 행동 규칙)

피어셋 정의: GICS/NAICS + 시총 상위 n(8–20). 특수 업종(핀테크 대출 vs 은행)은 분리.

수집: 가격·거래·재무·거시 1차, 실적/리비전/숏 2차, 선행지표 3차.

정제: 결측은 업종 중앙값 대체, 극단치는 1/99% winsorize.

표준화: (값 – 업종 중앙)/표준편차 → Z → 0–100로 선형 변환(클립).

버킷 스코어: 버킷 내 평균.

오버라이드: 감사 의견 한정/Going Concern 등 킬 스위치 → 총점 상한 40.

업사이드 가점: RPO/Backlog↑, Book-to-Bill>1, NRR>100, TCV 메가딜, Deferred↑, 정책 우호/패스스루, 고객 집중도 개선 등.

로그: Top3 드라이버와 데이터 출처·가정 기록.

타임라인: 이벤트(earnings/guidance/policy/buyback/deal)와 점수 변동량 저장.

7) API 설계(행동 지침)

REST v1 기준. 모든 응답은 Pydantic v2 모델로 스키마화.

주요 엔드포인트

GET /v1/tickers/search?q=: 심볼/기업명 검색

GET /v1/tickers/{ticker}/snapshot: 종합점수·버킷·드라이버·완결성

GET /v1/tickers/{ticker}/peers: 피어 리스트 및 핵심 비교 지표

GET /v1/tickers/{ticker}/timeline: 이벤트·점수변동

GET /v1/macro/snapshot: 금리/달러/유가/M2/IG OAS + 스코어

POST /v1/admin/recalc: 재계산 트리거(권한필요)

성능: Redis 캐시(스냅샷·거시·피어셋) 기본, 캐시 무효화 정책 명시.

에러: HTTPException(예상), 미예상은 미들웨어로 표준 에러 포맷·트레이싱.

8) 프런트 행동 지침(화면·UX)

티커 대시보드: 종합 점수 게이지, 버킷 카드, Top3 드라이버, 스파크라인(가격/RS/거래대금), 데이터 완결성 뱃지.

피어 비교: 업종 내 분포/순위(막대·분포), 간결 표(긴 문장 금지).

거시 대시보드: 5지표 미니 차트 + “순풍/역풍” 배지.

타임라인(확장): 점수 변화량과 이벤트 툴팁.

선행지표 탭(확장): 수집된 기업만 우선 노출, 결측 주석 표시.

모든 데이터 출처·계산식은 툴팁/도움말로 간단히 노출.

9) 품질·검증 규칙

재현성 테스트: 동일 스냅샷 2회 계산 시 총점 ±0.5p 이내.

피어 비교 정확도: 마진/밸류/성장/RS 순위가 수동 계산 대비 ±1위 이내.

거시 SLA: 5지표 갱신 주기 준수.

데이터 완결성 뱃지: 결측률 기준과 일치.

10) 보안·운영

Secrets는 .env/Vault에 저장, 코드 커밋 금지.

레이트 리밋/백오프/리트라이.

로그·메트릭 대시보드: 응답시간, 캐시 히트, 결측률, 점수 변동 이벤트 수.

11) 점진 개발(에이전트 동작 순서)

MVP-α:

API: search/snapshot/peers/macro 구현, Redis 캐시, 기본 스코어 엔진(밸류·질·성장·모멘텀·거시·환원·리스크).

Web: 대시보드·피어 비교·거시 화면.

MVP-β:

실적 서프라이즈·드리프트, 숏(가능 범위), 정책 태그(수동), 타임라인 v1.

v1.0:

업사이드 가점(선행·계약) 탭(부분 커버), ROIC–WACC 근사, 환원 지표 정교화, 이벤트 알림.

v1.1+:

PDF OCR/NLP 반자동 추출, ETF Flow 근사/스크랩, 정책 자동 태깅, 업종 프리셋.

v2.0:

백테스트/가중치 최적화, 심리(검색 트렌드·뉴스량 가속도) 편입.

12) Copilot 전용 “Do/Don’t”

Do

서버: FastAPI 함수형 라우터, Pydantic v2 스키마, async I/O, lifespan 컨텍스트, 미들웨어 로깅.

클라: RSC 데이터 페칭, 최소 “use client”, nuqs로 URL 상태, Shadcn/Tailwind로 모듈화.

스코어: 표준화→버킷 평균→가중 합→오버라이드→업사이드 가점 순서 고정.

표(Table): 숫자·키워드만 간결히. 긴 문장은 본문·툴팁.

Don’t

라우트에서 직접 블로킹 I/O.

클라이언트 전역 상태로 데이터 페칭(서버 우선 원칙 위반).

긴 문장을 표에 넣기.

선행지표를 MVP에 강제(Phase 2–3에서 확장).