from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Iterator

from patent_parser.domain.models import (
    AnalysisStatus,
    DocumentAnalysis,
    DocumentMetadata,
    DocumentStatus,
)


class SQLiteDocumentRepository:
    """Persist document metadata in a local SQLite database."""

    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path
        self.database_path.parent.mkdir(parents=True, exist_ok=True)

    def create(
        self,
        *,
        document_id: str,
        original_filename: str,
        upload_path: str,
        content_type: str | None,
        file_size_bytes: int,
        sha256: str | None = None,
    ) -> DocumentMetadata:
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO documents (
                    id,
                    original_filename,
                    upload_path,
                    content_type,
                    file_size_bytes,
                    sha256,
                    status
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    document_id,
                    original_filename,
                    upload_path,
                    content_type,
                    file_size_bytes,
                    sha256,
                    DocumentStatus.UPLOADED.value,
                ),
            )

        return self.get_required(document_id)

    def get(self, document_id: str) -> DocumentMetadata | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM documents WHERE id = ?",
                (document_id,),
            ).fetchone()

        return self._to_metadata(row) if row else None

    def get_required(self, document_id: str) -> DocumentMetadata:
        metadata = self.get(document_id)
        if metadata is None:
            raise LookupError(f"Document metadata was not found: {document_id}")
        return metadata

    def mark_extraction_complete(
        self,
        *,
        document_id: str,
        status: DocumentStatus,
        page_count: int,
        extracted_characters: int,
        extracted_images: int,
        extracted_path: str,
    ) -> DocumentMetadata:
        if status not in (DocumentStatus.TEXT_EXTRACTED, DocumentStatus.OCR_REQUIRED):
            raise ValueError("Extraction must end with text_extracted or ocr_required status.")

        self._update_required(
            """
            UPDATE documents
            SET
                status = ?,
                page_count = ?,
                extracted_characters = ?,
                extracted_images = ?,
                extracted_path = ?,
                error_message = NULL,
                processed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
            WHERE id = ?
            """,
            (
                status.value,
                page_count,
                extracted_characters,
                extracted_images,
                extracted_path,
                document_id,
            ),
            document_id,
        )
        return self.get_required(document_id)

    def mark_information_extracted(
        self,
        *,
        document_id: str,
        result_path: str,
    ) -> DocumentMetadata:
        self._update_required(
            """
            UPDATE documents
            SET
                status = ?,
                result_path = ?,
                error_message = NULL,
                processed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
            WHERE id = ?
            """,
            (DocumentStatus.INFORMATION_EXTRACTED.value, result_path, document_id),
            document_id,
        )
        return self.get_required(document_id)

    def mark_failed(self, *, document_id: str, error_message: str) -> DocumentMetadata:
        self._update_required(
            """
            UPDATE documents
            SET
                status = ?,
                error_message = ?,
                processed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
            WHERE id = ?
            """,
            (DocumentStatus.FAILED.value, error_message, document_id),
            document_id,
        )
        return self.get_required(document_id)

    def create_analysis(
        self,
        *,
        analysis_id: str,
        document_id: str,
        model_name: str,
        prompt_version: str,
        input_text_hash: str,
    ) -> DocumentAnalysis:
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO document_analyses (
                    id, document_id, status, model_name, prompt_version, input_text_hash, started_at
                ) VALUES (?, ?, ?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
                """,
                (
                    analysis_id,
                    document_id,
                    AnalysisStatus.RUNNING.value,
                    model_name,
                    prompt_version,
                    input_text_hash,
                ),
            )
        return self.get_analysis_required(analysis_id)

    def get_analysis(self, analysis_id: str) -> DocumentAnalysis | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM document_analyses WHERE id = ?", (analysis_id,)
            ).fetchone()
        return self._to_analysis(row) if row else None

    def get_analysis_required(self, analysis_id: str) -> DocumentAnalysis:
        analysis = self.get_analysis(analysis_id)
        if analysis is None:
            raise LookupError(f"Document analysis was not found: {analysis_id}")
        return analysis

    def mark_analysis_completed(
        self,
        *,
        analysis_id: str,
        result_path: str,
        result_schema_version: str,
    ) -> DocumentAnalysis:
        self._update_analysis_required(
            """
            UPDATE document_analyses
            SET status = ?, result_path = ?, result_schema_version = ?, error_message = NULL,
                completed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
            WHERE id = ?
            """,
            (AnalysisStatus.COMPLETED.value, result_path, result_schema_version, analysis_id),
            analysis_id,
        )
        return self.get_analysis_required(analysis_id)

    def mark_analysis_failed(self, *, analysis_id: str, error_message: str) -> DocumentAnalysis:
        self._update_analysis_required(
            """
            UPDATE document_analyses
            SET status = ?, error_message = ?, completed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
            WHERE id = ?
            """,
            (AnalysisStatus.FAILED.value, error_message, analysis_id),
            analysis_id,
        )
        return self.get_analysis_required(analysis_id)

    def _update_required(self, query: str, parameters: tuple[object, ...], document_id: str) -> None:
        with self._connection() as connection:
            cursor = connection.execute(query, parameters)
            if cursor.rowcount != 1:
                raise LookupError(f"Document metadata was not found: {document_id}")

    def _update_analysis_required(
        self, query: str, parameters: tuple[object, ...], analysis_id: str
    ) -> None:
        with self._connection() as connection:
            cursor = connection.execute(query, parameters)
            if cursor.rowcount != 1:
                raise LookupError(f"Document analysis was not found: {analysis_id}")

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def _to_metadata(row: sqlite3.Row) -> DocumentMetadata:
        return DocumentMetadata.model_validate(dict(row))

    @staticmethod
    def _to_analysis(row: sqlite3.Row) -> DocumentAnalysis:
        return DocumentAnalysis.model_validate(dict(row))
