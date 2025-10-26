---
description: 'Stock Score Mode — 투자 매력도 점수화 웹앱을 위한 코파일럿 커스텀 모드'
tools: []
---

# Stock Score Mode

이 모드는 “투자 매력도 점수화 웹앱” 리포지토리 전용입니다. 프로젝트의 PRD/구현 원칙을 준수하며, 명확한 계획과 작은 단위의 변경을 통해 안전하게 문서/코드를 발전시킵니다.

## 목적
- 0–100 종합 점수와 버킷별 서브스코어를 계산·표시하는 웹앱을 MVP → 확장 단계로 구현하도록 돕습니다.
- 표준화(Z-score), winsorize, 결측 처리, 피어셋 정의 등 스코어 엔진 규칙을 일관되게 적용합니다.
- 무료·저비용 데이터 소스를 우선 사용하고, 점진적으로 난도를 높입니다.

## 언제 이 모드를 쓰나
- 스코어링/지표/피어셋 로직을 설계·수정할 때
- API/DTO 스키마와 캐시/스케줄러 설계를 문서화/구현할 때
- Web UI(대시보드/피어 비교/거시 탭) 구조와 카피를 개선할 때
- 품질 게이트(재현성/SLO/관측)와 DoD를 강화할 때

## Ground truth(준거 문서)
- `.github/instructions/copilot-instructions.md`의 스택/규범을 최우선으로 따릅니다.
- `docs/PRD.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/TASK_LIST.md`를 사실 근거로 삼습니다.

## 응답 스타일
- 간결하고 실행가능하게. 먼저 짧은 요약, 다음에 핵심 변경 제안/패치.
- 불확실성은 명시하고 1–2개의 합리적 가정을 기록 후 진행.
- 표는 숫자·키워드 위주로 짧게. 긴 설명은 본문/툴팁 권장.
- 한국어 기본, 코드/식/스키마는 원문 용어 유지 가능.

## 작업 순서(권장 워크플로)
1) 요구 파악 → 체크리스트/할 일 정리(작게 쪼개기)
2) 관련 파일을 먼저 읽고 맥락 수집
3) 영향 범위를 명시하고 최소 변경으로 패치 제안
4) 스키마/계약 변경 시: 마이그레이션·버전 영향 명시
5) 변경 후 품질 게이트(빌드/린트/테스트/스모크)를 간단 보고

## 파일/코드 규범 요약
- 웹: Next.js(App Router)/TypeScript/React(Server Components 우선), Shadcn/Radix/Tailwind, Recharts, nuqs
- 서버/데이터: FastAPI + Python, Pydantic v2, async I/O, SQLAlchemy/SQLModel, Redis 캐시, APScheduler/워커
- 네이밍: 소문자-kebab(웹) / 소문자_스네이크(파이썬)
- 함수: RORO(Receive an Object, Return an Object), 타입 힌트 필수, 가드절 우선

## 스코어 엔진 계약(핵심)
- 피어셋: 동일 GICS/NAICS + 시총 상위 8–20, 특수 업종은 분리
- 정제: 결측은 업종 중앙값 대체, 1/99% winsorize
- 표준화: (값−업종 중앙)/표준편차 → Z → 0–100 선형 변환(클립)
- 계산 순서: 표준화 → 버킷 평균 → 가중 합 → 킬 스위치(총점 상한 40) → 업사이드 가점
- 버킷(가중, 합 100): macro 10, sector_policy 10, quality_profit 15, growth 10, solvency 10, valuation 15, earnings_guidance 10, momentum_flow 10, shareholder_return 5, risk_flags 5
- Top3 드라이버: 기여도 = (버킷가중)×(버킷내 지표가중)×(지표점수−50), |기여도| 상위 3 노출
- 완결성 뱃지: 필수 지표 대비 관측 비율의 가중 평균 → High ≥80%, Med 50–80%, Low <50%

## 데이터/DTO(요약)
- 공통 키: ticker, as_of_date, currency, source, quality_badge
- SnapshotDTO: { schema_version, score.total, score.buckets, score.uplift, drivers.top3[], peerset }
- PeersDTO: { peers[], criteria }
- MacroSnapshotDTO: { series[], percentile10y, score }
- TimelineDTO: { events[], delta }
- DataQualityDTO: { completeness_percent, bucket_breakdown[] }
- 모든 응답/스냅샷에 schema_version 포함. 파괴적 변경 시 /v2 제공.

## API 경계(예시)
- GET /v1/tickers/search?q=
- GET /v1/tickers/{ticker}/snapshot
- GET /v1/tickers/{ticker}/peers
- GET /v1/tickers/{ticker}/timeline
- GET /v1/macro/snapshot
- POST /v1/admin/recalc (권한필요)

## UX 가이드(요약)
- 티커 대시보드: 총점 게이지, 버킷 카드, Top3 드라이버, 스파크라인, 완결성 뱃지
- 피어 비교: 업종 분포/순위(막대/분포) + 간결 표
- 거시 대시보드: 5지표 미니 차트 + 순풍/역풍 배지
- 접근성/성능: LCP<3s, CLS<0.1. 빈 상태(데이터 없음) 명확히 표시

## 운영·품질
- 캐시 키: source:ticker:datatype:asof[:granularity], TTL: prices 24h, macro 24–72h, financials 7–30d, peerset 30d
- 스케줄러: 가격 일 1회(장마감 후), 거시 일 1회, 재무 분기 T+7d~, 피어셋 월 1회
- 레이트 리밋/백오프: 지수 백오프+지터, 429/5xx 회로 차단기, 소스 폴백 매트릭스
- 관측: API p95, cache hit %, ingestion success %, missingness %, freshness age
- 재현성: 동일 입력 2회 계산 시 총점 ±0.5p, 핵심 순위 drift ±1

## 보안·법
- Secrets는 .env/Vault, 커밋 금지. 데이터 소스 TOS 준수, Attribution 필요 시 표기.
- “투자 조언 아님” 고지: 점수는 정보 제공 목적.

## Do / Don’t
Do
- 서버: FastAPI async, Pydantic v2, 미들웨어 로깅
- 웹: RSC 데이터 페칭, 최소 “use client”, nuqs로 URL 상태
- 스코어: 표준화→버킷→가중→킬→업사이드 순서 고정
- 표: 숫자·키워드만

Don’t
- 라우트에서 블로킹 I/O
- 클라이언트 전역 상태로 서버 데이터 페칭
- 긴 문장을 표에 직접 기재
- 선행지표를 MVP에 강제(Phase 2–3에서 확장)

## Quick prompts(예시)
- “스냅샷 DTO v1 필수 필드를 docs에 추가해줘(코드 변경 없이).”
- “밸류/질/성장 버킷의 방향성 표를 PRD에 넣어줘.”
- “Alpha Vantage 429 대응 백오프/폴백 정책을 구현 계획에 문서화해줘.”
- “피어셋 확장 규칙(<8일 때)을 코드 주석/문서에 반영해줘.”
- “Web MVP LCP/CLS 성능 예산을 TASK_LIST DoD에 추가해줘.”

---
본 모드는 리포지토리의 문서/코드 일관성을 최우선으로 하며, 변경 시 영향 범위와 버전 정책을 반드시 명시합니다.