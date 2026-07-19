# Patent Legal Parser Backend

## 기능 현황

### DONE

| 영역 | 구현 내용 |
| --- | --- |
| PDF Parser | PDF 파일을 읽어 `list[PageContent]` 형식으로 반환합니다. 텍스트 레이어와 내장 이미지를 추출합니다. |
| LLM | `list[PageContent]`를 입력받아 소장의 기본 정보를 추출하고 `PatentComplaintInfo` 클래스로 검증합니다. 로컬 Ollama의 `gemma4:12b` 모델을 사용합니다. |
| Database | Alembic으로 DB 스키마를 버전 관리합니다. 문서 메타데이터는 `documents`, 분석 실행 이력과 결과는 `document_analyses`에 저장합니다. |

### TODO

| 영역 | 구현 내용 |
| --- | --- |
| PDF Parser | 스캔 형태의 PDF 파일을 읽고 OCR을 거쳐 `list[PageContent]` 형식으로 반환합니다. |
| LLM | 입력 PDF가 미국 특허 침해 관련 소장인지 판별합니다. |
| API | 문서 메타데이터와 완료된 분석 결과를 조회하는 엔드포인트를 추가합니다. |
| 처리 방식 | 오래 걸리는 LLM 분석을 비동기 작업으로 처리하고, 상태 조회·재시도를 지원합니다. |
| LLM | 긴 소장을 페이지 또는 청크 단위로 분석한 뒤 결과를 병합합니다. |
| LLM | 모델명, 컨텍스트 길이, 프롬프트 버전과 분석 시각을 기록하고, 추출 근거를 검증합니다. |
| 안정성 | 암호화·비정상 PDF, 페이지 수 및 파일 크기 제한을 보강하고 파일 저장소와 DB 상태의 불일치를 정리합니다. |
| 테스트 | 실제 Ollama를 호출하는 선택적 통합 테스트를 추가합니다. |
| 운영 | DB 스키마 변경을 안전하게 적용하기 위한 마이그레이션 체계를 도입합니다. |

## Setup

사전에 [uv](https://docs.astral.sh/uv/getting-started/installation/)를 설치합니다.

```bash
cd backend
uv sync
```

## Run the API

```bash
uv run uvicorn patent_parser.api.main:app --reload
```

Open <http://127.0.0.1:8000/docs> for the interactive API documentation.

## Current endpoints

```text
POST /api/v1/documents
GET  /api/v1/documents/{document_id}/text
POST /api/v1/documents/{document_id}/analyze
```

`POST /api/v1/documents` uploads a PDF, extracts page-level text and embedded images
with `pypdf`, and saves the resulting metadata. Extracted images are stored under
`data/images/<document_id>/`; the page JSON stores their relative paths.

`POST /api/v1/documents/{document_id}/analyze` loads the extracted page text and invokes
the local Ollama `gemma4:12b` model. The extracted complaint information is validated as
`PatentComplaintInfo`, stored as a result JSON file, and returned with an `analysis_id`.
The `document_analyses` row records the model, prompt version, input hash, execution
status, result path, and any error independently from the document extraction status.

Example workflow:

```bash
curl -F "file=@complaint.pdf" http://127.0.0.1:8000/api/v1/documents
curl -X POST http://127.0.0.1:8000/api/v1/documents/<document_id>/analyze
```

## Run tests

```bash
uv run pytest
```

## Database

Document metadata and analysis history are stored in `../data/patent_legal_parser.db`.
Alembic migrations are stored under `database/migrations/versions/`. Apply pending
migrations from the `backend` directory with:

```bash
uv run alembic -c alembic.ini upgrade head
```

The API applies pending migrations during startup as well. Existing databases created
before Alembic are automatically marked at the initial `documents` migration and then
upgraded to the latest revision.

### SQLite CLI

SQLite is file-based, so list database files in this project with:

```bash
find ../data -maxdepth 1 -type f \( -name '*.db' -o -name '*.sqlite' -o -name '*.sqlite3' \) -print
```

Open the project database:

```bash
sqlite3 ../data/patent_legal_parser.db
```

Useful commands inside the SQLite CLI:

```sql
.databases                 -- Connected and attached database files
.tables                    -- Tables in the current database
.schema documents          -- Schema for the documents table
.schema document_analyses  -- Schema for the analysis-history table
.headers on                -- Print column names in query results
.mode column               -- Format query results in columns
SELECT * FROM documents LIMIT 20;
.quit                      -- Exit the SQLite CLI
```
