from pathlib import Path
import sqlite3
from uuid import UUID

from fastapi.testclient import TestClient

from patent_parser.api.main import create_app
from patent_parser.domain.models import PageContent, PatentComplaintInfo
from patent_parser.infrastructure.storage.sqlite_document_repository import (
    SQLiteDocumentRepository,
)


class SuccessfulProcessor:
    def extract_pages(self, path: Path) -> list[PageContent]:
        return [PageContent(page_number=1, text="Complaint text")]


class FailingProcessor:
    def extract_pages(self, path: Path) -> list[PageContent]:
        raise ValueError("Unable to parse the PDF")


class AnalyzingProcessor(SuccessfulProcessor):
    def extract_information(self, pages: list[PageContent]) -> PatentComplaintInfo:
        assert pages[0].text == "Complaint text"
        return PatentComplaintInfo.model_validate(
            {
                "plaintiff": {
                    "value": "Acme Corp.",
                    "evidence": {"page": 1, "quote": "Plaintiff: Acme Corp."},
                }
            }
        )


class FailingAnalysisProcessor(SuccessfulProcessor):
    def extract_information(self, pages: list[PageContent]) -> PatentComplaintInfo:
        raise RuntimeError("Ollama is unavailable")


def create_test_client(tmp_path, processor) -> tuple[TestClient, SQLiteDocumentRepository]:
    app = create_app(data_root=tmp_path / "data")
    repository = app.state.document_repository
    app.state.processor = processor
    return TestClient(app), repository


def test_upload_creates_and_updates_document_metadata(tmp_path, monkeypatch) -> None:
    document_id = UUID("00000000-0000-0000-0000-000000000001")
    monkeypatch.setattr(
        "patent_parser.api.routes.documents.uuid4",
        lambda: document_id,
    )
    client, repository = create_test_client(tmp_path, SuccessfulProcessor())

    response = client.post(
        "/api/v1/documents",
        files={"file": ("complaint.pdf", b"%PDF-1.7", "application/pdf")},
    )

    assert response.status_code == 201
    metadata = repository.get(str(document_id))
    assert metadata is not None
    assert metadata.status.value == "text_extracted"
    assert metadata.page_count == 1
    assert metadata.extracted_path == f"extracted/{document_id}.json"


def test_upload_marks_document_as_failed_when_extraction_fails(tmp_path, monkeypatch) -> None:
    document_id = UUID("00000000-0000-0000-0000-000000000002")
    monkeypatch.setattr(
        "patent_parser.api.routes.documents.uuid4",
        lambda: document_id,
    )
    client, repository = create_test_client(tmp_path, FailingProcessor())

    response = client.post(
        "/api/v1/documents",
        files={"file": ("invalid.pdf", b"%PDF-1.7", "application/pdf")},
    )

    assert response.status_code == 422

    with sqlite3.connect(repository.database_path) as connection:
        status, error_message = connection.execute(
            "SELECT status, error_message FROM documents WHERE id = ?",
            (str(document_id),),
        ).fetchone()

    assert status == "failed"
    assert error_message == "Unable to parse the PDF"


def test_analyze_document_saves_llm_result_and_updates_metadata(tmp_path, monkeypatch) -> None:
    document_id = UUID("00000000-0000-0000-0000-000000000003")
    monkeypatch.setattr(
        "patent_parser.api.routes.documents.uuid4",
        lambda: document_id,
    )
    client, repository = create_test_client(tmp_path, AnalyzingProcessor())

    upload_response = client.post(
        "/api/v1/documents",
        files={"file": ("complaint.pdf", b"%PDF-1.7", "application/pdf")},
    )
    analyze_response = client.post(f"/api/v1/documents/{document_id}/analyze")

    assert upload_response.status_code == 201
    assert analyze_response.status_code == 200
    assert analyze_response.json()["result"]["plaintiff"]["value"] == "Acme Corp."

    metadata = repository.get(str(document_id))
    assert metadata is not None
    assert metadata.status.value == "text_extracted"
    analysis = repository.get_analysis(analyze_response.json()["analysis_id"])
    assert analysis is not None
    assert analysis.status.value == "completed"
    assert analysis.result_path == f"results/{analyze_response.json()['analysis_id']}.json"


def test_analyze_document_marks_metadata_as_failed_when_llm_fails(tmp_path, monkeypatch) -> None:
    document_id = UUID("00000000-0000-0000-0000-000000000004")
    monkeypatch.setattr(
        "patent_parser.api.routes.documents.uuid4",
        lambda: document_id,
    )
    client, repository = create_test_client(tmp_path, FailingAnalysisProcessor())

    client.post(
        "/api/v1/documents",
        files={"file": ("complaint.pdf", b"%PDF-1.7", "application/pdf")},
    )
    analyze_response = client.post(f"/api/v1/documents/{document_id}/analyze")

    assert analyze_response.status_code == 502
    metadata = repository.get(str(document_id))
    assert metadata is not None
    assert metadata.status.value == "text_extracted"
    with sqlite3.connect(repository.database_path) as connection:
        status, error_message = connection.execute(
            "SELECT status, error_message FROM document_analyses WHERE document_id = ?",
            (str(document_id),),
        ).fetchone()

    assert status == "failed"
    assert error_message == "Ollama is unavailable"
