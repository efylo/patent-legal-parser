import os
from pathlib import Path

from fastapi import FastAPI

from patent_parser.api.routes.documents import router as documents_router
from patent_parser.application.process_document import DocumentProcessor
from patent_parser.infrastructure.llm.complaint_extractor import OllamaComplaintExtractor
from patent_parser.infrastructure.pdf.pdf_reader import PypdfPdfReader
from patent_parser.infrastructure.storage.local_storage import LocalStorage
from patent_parser.infrastructure.storage.migrations import upgrade_database
from patent_parser.infrastructure.storage.sqlite_document_repository import (
    SQLiteDocumentRepository,
)


def default_data_root() -> Path:
    repository_root = Path(__file__).resolve().parents[4]
    return Path(os.getenv("PATENT_DATA_DIR", repository_root / "data"))


def backend_root() -> Path:
    backend_root = Path(__file__).resolve().parents[3]
    return backend_root


def create_app(data_root: Path | None = None) -> FastAPI:
    app = FastAPI(
        title="Patent Legal Parser API",
        version="0.1.0",
        description="PDF upload and patent complaint extraction API.",
    )
    data_root = data_root or default_data_root()
    app.state.storage = LocalStorage(data_root)
    app.state.document_repository = SQLiteDocumentRepository(
        data_root / "patent_legal_parser.db"
    )
    upgrade_database(app.state.document_repository.database_path, backend_root())
    app.state.processor = DocumentProcessor(
        pdf_reader=PypdfPdfReader(),
        complaint_extractor=OllamaComplaintExtractor(),
    )
    app.include_router(documents_router)
    return app


app = create_app()
