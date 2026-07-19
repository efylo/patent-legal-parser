from pathlib import Path

from patent_parser.domain.models import AnalysisStatus, DocumentStatus
from patent_parser.infrastructure.storage.migrations import upgrade_database
from patent_parser.infrastructure.storage.sqlite_document_repository import SQLiteDocumentRepository


BACKEND_ROOT = Path(__file__).resolve().parents[1]


def test_creates_and_updates_document_metadata(tmp_path) -> None:
    repository = SQLiteDocumentRepository(tmp_path / "documents.db")
    upgrade_database(repository.database_path, BACKEND_ROOT)

    created = repository.create(
        document_id="document-1",
        original_filename="complaint.pdf",
        upload_path="uploads/document-1.pdf",
        content_type="application/pdf",
        file_size_bytes=1024,
        sha256="abc123",
    )

    assert created.status is DocumentStatus.UPLOADED
    assert created.extracted_path is None

    extracted = repository.mark_extraction_complete(
        document_id="document-1",
        status=DocumentStatus.TEXT_EXTRACTED,
        page_count=12,
        extracted_characters=9_000,
        extracted_images=3,
        extracted_path="extracted/document-1.json",
    )

    assert extracted.status is DocumentStatus.TEXT_EXTRACTED
    assert extracted.page_count == 12
    assert extracted.extracted_path == "extracted/document-1.json"
    assert extracted.processed_at is not None

    analysis = repository.create_analysis(
        analysis_id="analysis-1",
        document_id="document-1",
        model_name="gemma4:12b",
        prompt_version="v1",
        input_text_hash="input-hash",
    )
    assert analysis.status is AnalysisStatus.RUNNING

    completed = repository.mark_analysis_completed(
        analysis_id="analysis-1",
        result_path="results/document-1.json",
        result_schema_version="v1",
    )

    assert completed.status is AnalysisStatus.COMPLETED
    assert completed.result_path == "results/document-1.json"
    assert repository.get_required("document-1").status is DocumentStatus.TEXT_EXTRACTED


def test_marks_document_as_failed(tmp_path) -> None:
    repository = SQLiteDocumentRepository(tmp_path / "documents.db")
    upgrade_database(repository.database_path, BACKEND_ROOT)
    repository.create(
        document_id="document-2",
        original_filename="invalid.pdf",
        upload_path="uploads/document-2.pdf",
        content_type="application/pdf",
        file_size_bytes=10,
    )

    failed = repository.mark_failed(
        document_id="document-2",
        error_message="Could not extract PDF text.",
    )

    assert failed.status is DocumentStatus.FAILED
    assert failed.error_message == "Could not extract PDF text."


def test_marks_analysis_as_failed_without_changing_document_status(tmp_path) -> None:
    repository = SQLiteDocumentRepository(tmp_path / "documents.db")
    upgrade_database(repository.database_path, BACKEND_ROOT)
    repository.create(
        document_id="document-3",
        original_filename="complaint.pdf",
        upload_path="uploads/document-3.pdf",
        content_type="application/pdf",
        file_size_bytes=10,
    )
    repository.mark_extraction_complete(
        document_id="document-3",
        status=DocumentStatus.TEXT_EXTRACTED,
        page_count=1,
        extracted_characters=100,
        extracted_images=0,
        extracted_path="extracted/document-3.json",
    )
    repository.create_analysis(
        analysis_id="analysis-3",
        document_id="document-3",
        model_name="gemma4:12b",
        prompt_version="v1",
        input_text_hash="input-hash",
    )

    failed = repository.mark_analysis_failed(
        analysis_id="analysis-3", error_message="Ollama is unavailable"
    )

    assert failed.status is AnalysisStatus.FAILED
    assert repository.get_required("document-3").status is DocumentStatus.TEXT_EXTRACTED
