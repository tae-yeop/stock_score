# 기술 스택 및 아키텍처

## Backend (FastAPI + Python)
- **FastAPI**: 비동기 REST API 서버
- **Python 3.11**: 함수형 우선, Pydantic v2 스키마
- **SQLAlchemy/SQLModel**: 데이터베이스 ORM (선택적)
- **Redis**: 캐시 레이어 (피어셋, 거시 데이터)
- **httpx**: 비동기 HTTP 클라이언트

## Frontend (Next.js + TypeScript)
- **Next.js (App Router)**: React 서버 컴포넌트 우선
- **TypeScript**: 강타입 언어
- **Tailwind CSS**: 유틸리티 기반 스타일링
- **nuqs**: URL 상태 관리

## 데이터 소스
- **FRED**: 거시경제 지표 (금리, M2 등)
- **Alpha Vantage**: 주가, 거래량 데이터
- **FMP (Financial Modeling Prep)**: 재무제표, 실적 데이터

## PDF 처리
- **pdfplumber**: 테이블 기반 추출
- **PyMuPDF**: 레이아웃 기반 추출
- **BeautifulSoup**: HTML 파싱 (IR 페이지)

## 운영 도구
- **Docker**: 컨테이너화
- **GitHub Actions**: CI/CD 파이프라인
- **Prometheus + Grafana**: 모니터링
- **Redis**: 캐싱 및 세션 관리