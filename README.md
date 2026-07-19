# Patent Legal Parser

특허 침해 관련 소장 PDF에서 기본 정보를 추출하기 위한 프로젝트입니다.

## 현재 구성

- `backend/`: FastAPI 기반 API
- `pypdf`: PDF 텍스트 레이어·내장 이미지 추출
- `Pydantic`: 추출 결과 스키마 검증
- `LangChain + ChatOllama`: 로컬 Ollama 모델 연동
- `data/`: 개발 환경의 업로드 및 추출 결과 저장 위치
- `frontend/`: 향후 Web UI를 추가할 위치

## Backend 실행

사전에 [uv](https://docs.astral.sh/uv/getting-started/installation/)를 설치합니다.

```bash
cd backend
uv sync
uv run uvicorn patent_parser.api.main:app --reload
```

API 문서: <http://127.0.0.1:8000/docs>

## 테스트

```bash
cd backend
uv run pytest
```
