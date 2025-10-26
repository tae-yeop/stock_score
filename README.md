# Stock Score — 투자 매력도 점수화 웹앱

Monorepo for the MVP:
- apps/web: Next.js (App Router, TS, RSC-first)
- apps/api: FastAPI (Pydantic v2, async I/O)
- packages/core: Shared types/schemas/score contracts
- infra: docker-compose and env samples

Docs live in `docs/` and govern contracts. See `.github/instructions/copilot-instructions.md`.

## Quick start (no Docker)

Prereqs: Python 3.10+, Node 18+ (or 20+), uv (https://github.com/astral-sh/uv)

API (FastAPI)
- Install deps with uv and run:
	- cd apps/api
	- uv venv
	- source .venv/bin/activate
	- uv pip install -r requirements.txt
	- uv run uvicorn app.main:app --reload --port 8000
- Health: http://localhost:8000/healthz
- Macro snapshot: http://localhost:8000/v1/macro/snapshot

Web (Next.js)
- cd apps/web && npm install
- export API_URL=http://localhost:8000
- npm run dev (http://localhost:3000)

Docs:
- API details: `apps/api/README.md`
- Web details: `apps/web/README.md`

### 빠른 실행 방법

- API 서버
  1) 터미널 A
  ```bash
  cd /home/tyk/stock_score/apps/api
  uv venv && uv pip install -r requirements.txt
  # 선택: FRED 실데이터 사용 시 API 키 설정
  export FRED_API_KEY=YOUR_FRED_KEY
  # 선택: Redis 사용시
  # export REDIS_URL=redis://localhost:6379/0
  uv run uvicorn app.main:app --reload --port 8000
  ```
  2) 확인
  ```bash
  curl -s http://localhost:8000/healthz | jq
  curl -s http://localhost:8000/v1/macro/snapshot | jq
  curl -s http://localhost:8000/v1/tickers/TSLA/snapshot | jq
  curl -s http://localhost:8000/v1/tickers/TSLA/peers | jq
  ```
  - FRED_API_KEY 미설정 시: 거시 스냅샷 값/퍼센타일/스코어가 null일 수 있습니다(엔드포인트는 동작).
  - Redis 미설정 시: 인메모리 캐시 자동 사용.

- Web (Next.js)
  1) 터미널 B
  ```bash
  cd /home/tyk/stock_score/apps/web
  npm install
  export API_URL=http://localhost:8000
  npm run dev
  ```
  2) 브라우저에서 열기
  - `http://localhost:3000` (거시 스냅샷)
  - `http://localhost:3000/ticker/TSLA` (티커 스냅샷)

### 테스트 실행(백엔드)
```bash
cd /home/tyk/stock_score/apps/api
uv run pytest -q
```

### 참고
- 요구 버전: Python 3.10+, Node 18+; uv 미설치 시 pip/venv로 대체 가능합니다.
  ```bash
  # 대체 경로
  cd /home/tyk/stock_score/apps/api
  python3 -m venv .venv && source .venv/bin/activate
  pip install -r requirements.txt
  uvicorn app.main:app --reload --port 8000
  ```
- 로그/에러: 표준화 로깅 미들웨어가 trace_id, duration_ms 등을 stdout에 출력합니다. API 응답 헤더 `x-trace-id` 포함.
