# 코딩 스타일 및 규칙

## 공통 원칙
- **함수형/선언형 스타일** 우선
- **Named export** 사용
- **RORO 패턴**: Receive an Object, Return an Object
- **가드절**: 초기 리턴으로 예외/에러 처리

## Python (Backend)
- **타입 힌트** 모든 함수에 필수
- **Pydantic v2** 스키마 검증
- **async/await** 비동기 I/O 철저
- **소문자_스네이크_케이스** 네이밍

### 파일 네이밍
- 파일: `snake_case.py`
- 클래스: `PascalCase`
- 함수/변수: `snake_case`
- 상수: `UPPER_SNAKE_CASE`

## TypeScript (Frontend)
- **엄격한 타입 체크**
- **React Server Components** 우선
- **"use client"** 최소화
- **kebab-case** 파일명

### 네이밍 규칙
- 컴포넌트: `PascalCase.tsx`
- 인터페이스: `PascalCase`
- 함수: `camelCase`
- 변수: `camelCase`

## 에러 처리
- **표준화된 HTTP 예외**
- **구조화된 로깅** (trace_id 포함)
- **Graceful degradation** (폴백 데이터)

## API 설계
- **RESTful v1** 기준
- **schema_version** 모든 응답에 포함
- **Pydantic DTO** 검증 100%