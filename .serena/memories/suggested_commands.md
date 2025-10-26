# 개발 워크플로우 명령어

## 환경 설정
```bash
# 프로젝트 루트로 이동
cd /home/tyk/stock_score

# API 서버 실행 (개발모드)
cd apps/api
source venv/bin/activate  # 가상환경 활성화
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# 웹 서버 실행
cd apps/web
npm run dev
```

## Docker 사용
```bash
# 전체 스택 실행
docker-compose up -d

# 개별 서비스 실행
docker-compose up api
docker-compose up web

# 로그 확인
docker-compose logs -f api
```

## 테스트 및 품질 검사
```bash
# API 테스트
cd apps/api
pytest tests/ -v

# 웹 테스트
cd apps/web
npm test

# 린트 체크
cd apps/api && python -m flake8 app/
cd apps/web && npm run lint

# 타입 체크
cd apps/web && npm run type-check
```

## API 엔드포인트 테스트
```bash
# 헬스체크
curl http://localhost:8000/healthz

# 티커 스냅샷
curl "http://localhost:8000/v1/tickers/TSLA/snapshot"

# 거시 지표
curl "http://localhost:8000/v1/macro/snapshot"

# 모니터링 메트릭
curl "http://localhost:8000/v1/monitoring/health"
```

## 배포
```bash
# GitHub로 푸시하면 자동 CI/CD 실행
git add .
git commit -m "feature: implement new functionality"
git push origin main
```