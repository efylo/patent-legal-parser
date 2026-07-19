import json
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request, UploadFile, status

from patent_parser.domain.models import DocumentStatus, PageContent

router = APIRouter(prefix="/api/v1/documents", tags=["documents"])
MAX_UPLOAD_BYTES = 25 * 1024 * 1024


@router.post("", status_code=status.HTTP_201_CREATED)
async def upload_document(file: UploadFile, request: Request) -> dict:
    if file.content_type not in ("application/pdf", "application/octet-stream"):
        raise HTTPException(status_code=415, detail="Only PDF files are supported.")

    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="PDF file is too large.")
    if not content.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="The uploaded file is not a valid PDF.")

    document_id = str(uuid4())
    storage = request.app.state.storage
    document_repository = request.app.state.document_repository
    processor = request.app.state.processor
    original_filename = file.filename or "upload.pdf"
    upload_path = storage.uploads / f"{document_id}.pdf"

    document_repository.create(
        document_id=document_id,
        original_filename=original_filename,
        upload_path=str(upload_path.relative_to(storage.root)),
        content_type=file.content_type,
        file_size_bytes=len(content),
        sha256=sha256(content).hexdigest(),
    )

    try:
        pdf_path = storage.save_upload(document_id, content)
        pages = processor.extract_pages(Path(pdf_path))
        storage.save_extracted_images(document_id, pages)
        page_payload = [page.model_dump() for page in pages]
        extracted_path = storage.save_extracted_pages(document_id, page_payload)
    except Exception as exc:
        document_repository.mark_failed(
            document_id=document_id,
            error_message=str(exc),
        )
        raise HTTPException(status_code=422, detail=f"Could not extract PDF text: {exc}") from exc

    extracted_characters = sum(len(page.text) for page in pages)
    extracted_images = sum(len(page.images) for page in pages)
    result_status = (
        DocumentStatus.TEXT_EXTRACTED
        if extracted_characters > 0
        else DocumentStatus.OCR_REQUIRED
    )
    document_repository.mark_extraction_complete(
        document_id=document_id,
        status=result_status,
        page_count=len(pages),
        extracted_characters=extracted_characters,
        extracted_images=extracted_images,
        extracted_path=str(extracted_path.relative_to(storage.root)),
    )

    return {
        "document_id": document_id,
        "filename": file.filename,
        "status": result_status,
        "page_count": len(pages),
        "extracted_characters": extracted_characters,
        "extracted_images": extracted_images,
    }


@router.get("/{document_id}/text")
def get_extracted_text(document_id: str, request: Request) -> dict:
    metadata = request.app.state.document_repository.get(document_id)
    if metadata is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    if metadata.extracted_path is None:
        raise HTTPException(status_code=409, detail="Document text has not been extracted yet.")

    path = request.app.state.storage.root / metadata.extracted_path
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Extracted document content was not found.")

    return {"document_id": document_id, "pages": json.loads(path.read_text(encoding="utf-8"))}


@router.post("/{document_id}/analyze")
def analyze_document(document_id: str, request: Request) -> dict:
    storage = request.app.state.storage
    document_repository = request.app.state.document_repository
    processor = request.app.state.processor
    metadata = document_repository.get(document_id)

    if metadata is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    if metadata.status is not DocumentStatus.TEXT_EXTRACTED:
        raise HTTPException(
            status_code=409,
            detail="Document text must be extracted before analysis.",
        )
    if metadata.extracted_path is None:
        raise HTTPException(status_code=409, detail="Document text has not been extracted yet.")

    extracted_path = storage.root / metadata.extracted_path
    if not extracted_path.is_file():
        raise HTTPException(status_code=404, detail="Extracted document content was not found.")

    page_payload = json.loads(extracted_path.read_text(encoding="utf-8"))
    pages = [
        PageContent(
            page_number=page["page_number"],
            text=page.get("text", ""),
        )
        for page in page_payload
    ]
    analysis_id = str(uuid4())
    model_name = getattr(getattr(processor, "complaint_extractor", None), "model_name", "unknown")
    document_repository.create_analysis(
        analysis_id=analysis_id,
        document_id=document_id,
        model_name=model_name,
        prompt_version="v1",
        input_text_hash=sha256("\n".join(page.text for page in pages).encode()).hexdigest(),
    )

    try:
        result = processor.extract_information(pages)
        result_path = storage.save_result(analysis_id, result.model_dump())
        analysis = document_repository.mark_analysis_completed(
            analysis_id=analysis_id,
            result_path=str(result_path.relative_to(storage.root)),
            result_schema_version="v1",
        )
    except Exception as exc:
        document_repository.mark_analysis_failed(
            analysis_id=analysis_id,
            error_message=str(exc),
        )
        raise HTTPException(status_code=502, detail=f"Could not analyze document: {exc}") from exc

    return {
        "document_id": document_id,
        "analysis_id": analysis_id,
        "status": analysis.status,
        "result": result,
    }
