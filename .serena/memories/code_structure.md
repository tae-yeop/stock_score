# 코드베이스 구조

## 전체 구조 (Monorepo)
```
/apps/web           # Next.js 웹 앱
/apps/api           # FastAPI 백엔드
/packages/core      # 공통 타입, 스코어 엔진 (예정)
/docs              # 프로젝트 문서
/.github           # GitHub Actions 워크플로우
```

## API 구조 (apps/api)
```
app/
├── main.py                 # FastAPI 앱 및 엔드포인트
├── models.py              # Pydantic DTO 모델
├── middleware.py          # 로깅/에러 미들웨어
├── monitoring.py          # 품질 모니터링 도구
├── clients/               # 외부 API 클라이언트
│   ├── alpha_vantage.py   # 주가 데이터
│   ├── fmp.py             # 재무 데이터
│   └── fred.py            # 거시 데이터
├── services/              # 비즈니스 로직
│   ├── snapshot_service.py    # 스냅샷 생성
│   ├── peerset_service.py     # 피어셋 구축
│   ├── pdf_service.py         # PDF 처리
│   ├── etf_flow_service.py    # ETF 자금흐름
│   └── policy_tagging_service.py  # 정책 태깅
├── score/                 # 스코어 엔진
│   └── engine.py          # 표준화, winsorize, Z-score
└── models/                # 추가 모델
    └── pdf_models.py      # PDF 관련 DTO
```

## 웹 구조 (apps/web)
```
app/
├── page.tsx               # 홈 + 거시 대시보드
├── layout.tsx             # 전역 레이아웃
├── ticker/[ticker]/page.tsx   # 티커 대시보드
├── peers/[ticker]/page.tsx    # 피어 비교
├── timeline/[ticker]/page.tsx # 이벤트 타임라인
├── search/page.tsx        # 검색 결과
├── sectors/[sector]/page.tsx  # 섹터 분석
└── admin/                 # 관리자 페이지
    ├── leading/[ticker]/page.tsx   # 선행지표 입력
    └── pdf-review/page.tsx         # PDF 검증
```