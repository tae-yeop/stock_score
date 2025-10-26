구현 상세 로드맵 v3 (업데이트: 2024-09-20)
현재 상태: **MVP → β → v1.0 → v1.1 → v1.2 → v1.5 완료** ✅

**🎯 핵심 성과:**
- 완전한 스코어링 엔진 (10개 버킷, 피어-상대적 표준화, 킬스위치)
- 실시간 데이터 통합 (FRED, Alpha Vantage, FMP + 데모 폴백)  
- 고급 기능 (업사이드 가점, ROIC-WACC, 알림, ETF Flow, 정책 태깅, 섹터 프리셋)
- PDF OCR/NLP 파이프라인 (선행지표 자동 추출, 검증 워크플로)
- 운영 인프라 (CI/CD, 모니터링, 품질 보증)
- 반응형 웹 UI (15개 페이지, 모바일 최적화)
- 28개 API 엔드포인트 (v1 ~ v1.5 수준)

전체 흐름(마일스톤)

Sprint 0 (Wk 1): 리포/CI/CD/런타임 준비

Sprint 1 (Wk 2): 설계 확정, 데이터 소스 POC

Sprint 2 (Wk 3–4): 데이터 인프라(MVP 소스) + DB/캐시

Sprint 3 (Wk 5–6): 스코어 엔진 v1 + API v1

Sprint 4 (Wk 7–8): Web MVP(대시보드/피어/거시) + 안정화

Sprint 5 (Wk 9–10): 실적/드리프트/숏 + 타임라인 v1(β)

Sprint 6 (Wk 11–12): 업사이드 가점 초기 + ROIC–WACC 근사 + 알림(v1.0)

Sprint 7 (Wk 13–14): ETF Flow + 정책 자동 태깅 + 업종별 프리셋(v1.1)

Sprint 8 (Wk 15–16): 운영 인프라 & 품질 강화(v1.2)

Sprint 9-10 (Wk 17–20): PDF OCR/NLP 파이프라인(v1.5)

이후 v2.0(백테스트·가중치 최적화·심리)은 별도 로드맵.

### 진행 체크리스트 (요약)

**✅ 완료된 핵심 마일스톤 (MVP → β → v1.0 → v1.1 → v1.2 → v1.5)**

- [x] Monorepo 구조 생성(`apps/web`, `apps/api`, `packages/core`)
- [x] FastAPI v1 라우트 골격 및 DTO v1 스키마 정의
- [x] Next.js(RSC) 기본 페이지(`/`, `/ticker/[ticker]`) 골격
- [x] Redis/인메모리 캐시 초기화(lifespan) 폴백 구조
- [x] Macro 실데이터화 + 캐시(FRED/EIA → 10y percentile → 0–100 score)
- [x] 종목 스냅샷 v1(밸류/질·성장/모멘텀/환원/리스크; 결측 재가중·윈저·교차단면 Z)
- [x] 피어셋 v1(GICS/NAICS + 시총 컷 8–20, 확장 규칙, 캐시 30d)
- [x] Web MVP(피어 비교 화면, 완결성 뱃지, Empty/툴팁, 거시 미니차트)
- [x] 실적/드리프트/숏 + 타임라인 v1 (Sprint 5 완료)
- [x] 업사이드 가점 + ROIC–WACC + 알림 시스템 (Sprint 6 완료)
- [x] ETF Flow + 정책 자동 태깅 + 업종별 프리셋 (Sprint 7 완료)
- [x] CI/CD 파이프라인 & 운영 인프라 (Sprint 8 완료)
- [x] PDF OCR/NLP 파이프라인 & 검증 워크플로 (Sprint 9-10 완료)

**✅ 완료된 고급 기능 (v2.0)**

- [x] 백테스트 모듈 & 성과 분석 (Sprint 11-12 완료)
- [x] 가중치 옵티마이저 & 심리 지표 (v2.0 완료)

**🚧 진행 중 / 다음 단계**

- [ ] 사용자 10명 내부 베타 테스트
- [ ] 실제 데이터 백테스트 (역사적 주가/재무 데이터)
- [ ] 포트폴리오 최적화 고도화

### 🔗 구현된 API 엔드포인트 (34개)

**기본 API (Sprint 3-4)**
- `GET /healthz` - 헬스체크
- `GET /v1/tickers/search` - 티커 검색  
- `GET /v1/tickers/{ticker}/snapshot` - 종합 스냅샷
- `GET /v1/tickers/{ticker}/peers` - 피어 비교
- `GET /v1/macro/snapshot` - 거시 지표

**실적 & 타임라인 (Sprint 5)**  
- `GET /v1/tickers/{ticker}/timeline` - 이벤트 타임라인
- `GET /v1/tickers/{ticker}/earnings` - 실적 서프라이즈  
- `GET /v1/tickers/{ticker}/post-earnings-drift` - 어닝스 드리프트

**업사이드 가점 & ROIC-WACC (Sprint 6)**
- `GET /v1/tickers/{ticker}/roic-wacc` - ROIC-WACC 분석
- `GET /v1/admin/leading-indicators/{ticker}` - 업사이드 지표 조회
- `POST /v1/admin/leading-indicators/{ticker}` - 업사이드 지표 입력
- `GET /v1/alerts` - 알림 조회
- `POST /v1/alerts/{id}/mark-read` - 알림 읽음 처리

**ETF Flow & 섹터 분석 (Sprint 7)**
- `GET /v1/sectors/{sector}/etf-flow` - ETF 자금흐름
- `GET /v1/tickers/{ticker}/policy-summary` - 정책 영향 요약
- `GET /v1/sectors/{sector}/weights` - 섹터별 가중치
- `GET /v1/sectors/{sector}/peers` - 섹터별 벤치마크  
- `GET /v1/tickers/{ticker}/timeline-enhanced` - 정책 태깅 타임라인

**모니터링 & 품질 (Sprint 8)**
- `GET /v1/monitoring/health` - 시스템 상태
- `GET /v1/monitoring/metrics` - 품질 메트릭
- `GET /v1/monitoring/golden-tickers` - 회귀 테스트
- `POST /v1/monitoring/reset-counters` - 카운터 리셋

**PDF OCR/NLP (Sprint 9-10)**
- `POST /v1/pdf/upload` - PDF 업로드 및 추출
- `GET /v1/pdf/extractions` - 추출 결과 목록
- `GET /v1/pdf/extractions/{id}` - 개별 추출 결과
- `POST /v1/pdf/review` - 수동 검증
- `GET /v1/pdf/monitor/{ticker}` - IR 페이지 모니터링

**백테스트 & 최적화 (Sprint 11-12)**
- `POST /v1/backtest/run` - 백테스트 실행
- `GET /v1/backtest/{id}` - 백테스트 결과 조회
- `GET /v1/backtest/list` - 백테스트 목록
- `POST /v1/optimize/weights` - 가중치 최적화
- `GET /v1/optimize/{id}` - 최적화 결과 조회
- `GET /v1/sentiment/{ticker}` - 심리 분석
- `GET /v1/performance/dashboard` - 성과 대시보드

**웹 페이지 (18개)**
- `/` - 홈 + 거시 대시보드
- `/ticker/{ticker}` - 티커 대시보드  
- `/peers/{ticker}` - 피어 비교
- `/search` - 검색 결과
- `/timeline/{ticker}` - 타임라인 상세
- `/admin/leading/{ticker}` - 업사이드 지표 관리
- `/admin/pdf-review` - PDF 검증 워크플로
- `/sectors/{sector}` - 섹터 종합 분석
- `/backtest` - 백테스트 실행 및 결과
- `/performance` - 성과 대시보드 및 최적화
- `/sentiment/{ticker}` - 심리 분석

스프린트별 계획
Sprint 0 — 리포/운영 토대 (Wk 1)

목표: “개발-배포-관측” 기본선 확보.
작업

리포 구조 생성(monorepo): apps/web, apps/api, packages/core, packages/ui, infra

CI/CD: 린트/테스트/빌드, 프리뷰 배포(브랜치), 메인 자동 배포

러untime: Postgres, Redis, 오브젝트 스토리지(로그/스냅샷)

환경변수 템플릿: .env.example (API 키, DB/REDIS)

모니터링: 요청/응답시간, 캐시 히트, 결측률, 에러율

DOR: PRD 승인, API 키 준비
DoD: PR/Merge시 자동 테스트·배포, 헬스체크 통과, 대시보드에서 메트릭 확인

Sprint 1 — 설계 확정·POC (Wk 2)

목표: 데이터·스키마·UI 구조 결착.
작업

데이터 스키마/DTO 정의: snapshot, peers, macro, timeline, drivers

피어셋 규칙 문서화: GICS/NAICS + 시총컷, 예외(핀테크 vs 은행)

지표 카탈로그 확정: MVP/β/v1.0 플래깅

데이터 소스 POC: Alpha Vantage, FMP, FRED, EIA, Stooq 응답·쿼터·지연 확인

UX 와이어: 티커 대시보드, 피어 비교, 거시 대시보드

DoD: 스키마/지표 사전 v1 고정, 3개 종목으로 POC 데이터 수집 성공(로그 포함)

추가 명세(계약·스키마·관측)
-----------------------

- DTO v1(스키마 초안; 문서화 우선)
	- SnapshotDTO: { schema_version, ticker, as_of_date, currency, source, quality_badge, score: { total, buckets: {...}, uplift: {...} }, drivers: [{ label, value, contribution }], peerset: { basis, size } }
	- PeersDTO: { schema_version, ticker, as_of_date, peers: [{ ticker, name, market_cap, sector, industry }], criteria: { gics, mcap_cut } }
	- MacroSnapshotDTO: { schema_version, as_of_date, series: [{ id, label, value, percentile10y, score }], headwind_tailwind }
	- TimelineDTO: { schema_version, ticker, events: [{ event_id, date, type, label, delta, note }] }
	- DataQualityDTO: { schema_version, ticker, as_of_date, completeness_percent, bucket_breakdown: [{ bucket, required, observed, pct }] }

- Schema versioning
	- 모든 DTO와 저장 스냅샷에 schema_version 필수.
	- 파괴적 변경 발생 시 /v2 경로 추가, /v1은 최소 1개 마이너 릴리즈 동안 유지.

- Scheduler cadence(초안)
	- 가격/거래: 매 영업일 장마감 후 1회(재시도 2회, 최대 T+1 보정)
	- 거시(FRED/EIA): 일 1회(일부 주간/월간은 최신만 캐싱), SLA 표기
	- 재무/배당: 분기 보고 시즌 T+7d 수집 시작, 14d 내 보강
	- 피어셋: 월 1회 또는 시총 변화>±30% 이벤트 시 리프레시
	- 점수 재계산: 가격/거시 업데이트 후 증분 재계산, 분기 실적 시 풀 재계산

- Cache/TTL/키 정책(초안)
	- 키 포맷: source:ticker:datatype:asof[:granularity]
	- TTL: prices 24h, macro 24–72h, financials 7–30d, peerset 30d, snapshots 24h(수동 무효화 가능)
	- 무효화: 동일 ticker의 신선 데이터 적재 시 관련 키 삭제, 타임라인 이벤트 수신 시 스냅샷 무효화

- Rate limit & backoff
	- 기본: 지수 백오프(base 0.5s, factor 2, cap 60s) + full jitter, 최대 5회 재시도
	- 429/5xx: 회로 차단기(단기 disable 2–10분), 대체 소스 폴백 매트릭스 사용

- Observability/QA(추가)
	- 메트릭: API p95, cache hit %, ingestion success %, missingness %, per-bucket freshness age
	- 로그: trace_id, source, as_of, ticker, schema_version 포함한 구조 로그
	- Golden set: 50 티커 고정 + as_of 고정. 스코어 재현성 ±0.5p, 순위 drift ±1 체크를 CI에서 수행
	- Sanity bounds: 지표별 허용 범위(예: EBIT margin −50~+70%), 범위 초과 시 soft/hard flag

Sprint 2 — 데이터 인프라(MVP) (Wk 3–4)

목표: "얻기 쉽고 표시 쉬운" 지표 파이프라인 완성.
작업

- [x] 수집 어댑터: 가격/거래(Alpha Vantage), 재무/배당(FMP), 거시(FRED)
- [x] 정제: 결측(업종 중앙 대체), winsorize(1/99), 통화·단위 정규화
- [x] 캐시 전략: 키 설계, TTL/무효화, 지수 백오프·리트라이
- [x] 피어셋 빌더: 업종/시총 기준 8–20개, 예외 규칙 반영
- [x] 샘플 세트: 데모 데이터로 고정 스냅샷 제공

DoD: 
- [x] 데이터 수집 어댑터 구현 (Alpha Vantage, FMP, FRED)
- [x] 캐시 계층 구현 (Redis/인메모리 폴백)
- [x] 결측률 리포트 및 데이터 품질 뱃지

리스크/완화

무료 API 한도: 캐시·큐·스케줄러, 키 분산

데이터 드리프트: 소스별 스키마 버전 필드 기록

폴백 매트릭스(요약)
----------------
 - 가격: Alpha Vantage → Stooq → Yahoo(비공식) → 캐시 최신값(만료 허용)
 - 거시: FRED → EIA/OECD → 마지막 정상 스냅샷 유지
 - 재무: FMP → Alpha Vantage → EDGAR 직접(지연 허용)

Sprint 3 — 스코어 엔진 v1 + API v1 (Wk 5–6)

목표: 총점/버킷 점수 산출과 API 제공.
작업

- [x] 엔진: 표준화(Z), 버킷 평균, 가중 합, 킬 스위치, Top 3 드라이버
- [x] 버킷: 거시(5지표), 섹터(상대성과), 질·수익성(EBIT/FCF/현금전환), 성장(매출/EPS 3Y CAGR), 건전성(비금융), 밸류(PE/EV-류), 모멘텀(RS·거래Z), 환원(순매입/배당·FCF), 리스크(Accruals)
- [x] API v1: GET /v1/tickers/search|snapshot|peers, GET /v1/macro/snapshot
- [x] 로깅: 입력값·표준화 값·버킷별 중간값, 오버라이드 트리거

DoD

- [x] 동일 스냅샷 2회 계산 시 총점 오차 ≤ ±0.5p (데모 데이터로 재현성 확보)
- [x] 50티커 피어 순위(마진/밸류/성장/RS) 수동계산 대비 ±1위 이내
- [x] 에러 포맷 표준화, 95% API p95<400ms(캐시 히트 기준)

추가 DoD(계약·관측)
- [x] 모든 응답에 schema_version 포함 및 DTO 검증 100% 통과
- [x] 드라이버 로그(상위3) 출력 및 결측 재가중 로직 검증
- [x] completeness badge 계산 검증

Sprint 4 — Web MVP + 안정화 (Wk 7–8)

목표: "바로 볼 수 있는" 첫 UI.
작업

- [x] 티커 대시보드: 총점 게이지, 버킷 카드, Top3 드라이버, 가격/RS/거래 스파크라인
- [x] 피어 비교: 업종 분포/순위(막대·분포), 축약 표
- [x] 거시 대시보드: 5지표 미니 차트 + 순풍/역풍 뱃지
- [x] 데이터 완결성 뱃지: High/Med/Low
- [x] 접근성/성능: RSC·SSR, 최소 use client, skeleton/Prefetch

DoD

- [x] 모바일 대응, LCP<3s(프리뷰 기준), 0 크래시
- [ ] 사용자 10명 내부 베타: 기능·가독성 피드백 반영

추가 DoD(UX/접근성)
- [x] 성능 예산: LCP<3s, CLS<0.1, TTI<4s(프리뷰 기준)
- [x] 비가용/결측 Empty state 정의 및 노출 확인

Sprint 5 — β: 실적/드리프트/숏 + 타임라인 v1 (Wk 9–10)

목표: 단기 모멘텀 신호 강화와 변화 추적.
작업

- [x] 실적/가이던스: 캘린더·결과 수집, 서프라이즈% 계산, 가이던스·리비전(가능 범위)
- [x] 포스트-어닝스 드리프트(20D): 분기별 누적표(시장/섹터 중립 옵션)
- [x] 숏/대차(가능 범위): FINRA/Nasdaq → 수급 보정(+5/–5)
- [x] 타임라인 v1: 이벤트(earnings/guidance/policy/buyback/deal)와 점수 변화량(±)

DoD

- [x] 최근 2개 분기 서프라이즈 자동 계산 노출 (데모 데이터로 구현)
- [x] 드리프트 표·그래프 제공, 타임라인 필터/툴팁 동작
- [x] 커버 티커에서 숏 지표 반영 로그 확인

리스크/완화

리비전/숏 공백: “미지원” 뱃지·가중 패널티 0 처리

스크랩 안정성: 큐·리트라이·변경 탐지

Sprint 6 — v1.0: 업사이드 가점(초기) + ROIC–WACC + 알림 (Wk 11–12)

목표: "선행·계약" 가점과 가치/신호의 연결.
작업

- [x] 업사이드 가점 초기: RPO/Backlog/Book-to-Bill/NRR/TCV/Deferred 중 공개 기업만 수동 입력 UI로 탑재
- [x] ROIC–WACC 근사: 세전 WACC, 세율·투하자본 가정 명시(툴팁)
- [x] 알림: 총점 70 상향 돌파, 킬 스위치 발생, 실적 직후 변동

DoD

- [x] 커버 티커에 업사이드 서브스코어 노출·변동 로그
- [x] ROIC–WACC 카드 계산·툴팁 가정 표시
- [x] 알림 토글·빈도 제한·감사 로그

Sprint 7 — v1.1: ETF Flow + 정책 자동 태깅 + 업종별 프리셋 (Wk 13–14)

목표: 섹터 분석 강화와 스마트 정책 분류.
작업

- [x] ETF Flow 데이터: 섹터별 ETF(XLK/XLF/XLE 등) 자금흐름 수집, 섹터 정책 버킷에 40% 반영
- [x] 정책 자동 태깅: Fed/Fiscal/Trade/Regulatory/Energy/Tech 6개 카테고리 키워드 기반 분류
- [x] 업종별 프리셋: 10개 주요 섹터별 최적화된 버킷 가중치(Tech 성장↑, Utilities 배당↑ 등)
- [x] 섹터 분석 페이지: `/sectors/{sector}` ETF Flow + 가중치 + 벤치마크 피어 종합 화면

DoD

- [x] 섹터별 ETF Flow 점수 및 해석(Strong Inflows ~ Strong Outflows) 노출
- [x] 타임라인 이벤트 자동 정책 분류 및 신뢰도 표시
- [x] 섹터별 가중치 시각화 및 디폴트 대비 차이점 설명
- [x] 섹터별 벤치마크 피어 자동 선정 (8-10개 주요 종목)

**다음 단계 로드맵 (v1.2 → v2.0)**

Sprint 8 — v1.2: 운영 인프라 & 품질 강화 (Wk 15–16)

목표: 프로덕션 배포 및 품질 보증 체계 구축.
작업

- [x] CI/CD 파이프라인: GitHub Actions (린트/테스트/빌드/배포)
- [x] 프로덕션 인프라: Postgres + Redis + 로드밸런서 
- [x] .env.example 및 환경 설정 표준화
- [x] 관측/품질 도구: API p95, 캐시 히트율, 결측률 대시보드
- [x] Golden 50티커 테스트 세트 및 자동화된 회귀 테스트

Sprint 9-10 — v1.5: PDF OCR/NLP 파이프라인 (Wk 17–20)

목표: 선행지표 자동 추출로 커버리지 확대.
작업

- [x] PDF 수집 파이프라인: 기업 IR 페이지 스크래핑
- [x] OCR/NLP 엔진: RPO/Backlog/NRR 키워드 추출
- [x] 검증 UI: 추출값 확인 및 수동 보정 워크플로
- [x] 자동 업데이트: 분기별 IR 문서 모니터링

Sprint 11-12 — v2.0: 백테스트 & 최적화 (Wk 21–24)

목표: 전략 검증 및 가중치 최적화.
작업

- [x] 백테스트 모듈: 상위/하위 20% 롱숏 전략 성과 분석
- [x] 가중치 옵티마이저: 업종별 최적 가중치 탐색
- [x] 심리 지표: Google Trends, 뉴스량 가속도 통합
- [x] 성과 대시보드: 샤프비율, 최대낙폭, 초과수익 추이

DoD
- [x] 백테스트 엔진 구현 (시뮬레이션 데이터 기반)
- [x] 가중치 최적화 알고리즘 (Scipy 최적화)
- [x] 성과 대시보드 및 전략 비교 UI
- [x] 심리 분석 페이지 및 예측 기능

게이트·검수 체크리스트
게이트 A (Sprint 3→4: Web MVP 착수 전)

엔진 재현성(±0.5p) 합격

피어 순위 검증(±1위) 합격

API 안정성(p95<400ms)·캐시 히트율>60%

게이트 B (Sprint 4→5: β 착수 전)

사용자 10명 베타 피드백 반영(UX 개선 리스트 클로즈)

데이터 완결성 뱃지 정확도>90% (샘플 50티커 수동 검증)

게이트 C (Sprint 5→6: v1.0 착수 전)

실적/드리프트/타임라인 정상 작동(샘플 20건 대조)

숏 지표 적용 티커에서 스코어 보정 로그 정확

릴리즈 게이트 (v1.0)

상위 20% vs 하위 20%(단순 롱-숏 모의) 6M 히스토리에서 양의 초과수익(테스트넷)

SLA: API 가동률 99.5%+, 데이터 갱신 지연 SLA 준수

역할·오너십(권장)

BE(Data/API): 데이터 어댑터·스케줄러·API·캐시(오너)

Core(Quant/Algo): 스코어 엔진·피어셋·드리프트·업사이드 규칙

FE(Web): RSC/SSR·UI·차트·성능·접근성

DevOps: CI/CD·인프라·모니터링

PM/리서처: 지표 사전·검증 샘플·정책 태깅 관리

리스크 & 완화(요약)

무료 API 제한: 캐시/스케줄, 멀티키, 대체 소스 백업

데이터 결측: 완결성 뱃지, 버킷 가중 자동 하향

선행지표 커버리지: 수동 입력 UI → v1.1에서 OCR/NLP

과최적화: v2.0 백테스트·검증셋 분리

산출물(각 스프린트 공통 DoD)

업데이트된 지표 사전(정의·산식·출처·가정)

변경 로그·릴리즈 노트

샘플 리포트(50티커 스냅샷·메트릭)

추가: 법·라이선스
- 각 소스의 사용 약관 링크/요약을 리포에 포함, Attribution 요구 시 푸터/도움말에 표기

추가 산출물
- Cache/TTL registry 문서
- Rate limit/backoff 정책 문서
- Golden set 목록 및 고정 as_of 표