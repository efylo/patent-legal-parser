from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field


class DocumentStatus(str, Enum):
    UPLOADED = "uploaded"
    TEXT_EXTRACTED = "text_extracted"
    OCR_REQUIRED = "ocr_required"
    INFORMATION_EXTRACTED = "information_extracted"
    FAILED = "failed"


class AnalysisStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class DocumentMetadata(BaseModel):
    id: str
    original_filename: str
    upload_path: str
    content_type: str | None = None
    file_size_bytes: int
    sha256: str | None = None
    status: DocumentStatus
    page_count: int | None = None
    extracted_characters: int | None = None
    extracted_images: int | None = None
    extracted_path: str | None = None
    result_path: str | None = None
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime
    processed_at: datetime | None = None


class DocumentAnalysis(BaseModel):
    id: str
    document_id: str
    status: AnalysisStatus
    model_name: str
    prompt_version: str | None = None
    input_text_hash: str | None = None
    result_path: str | None = None
    result_schema_version: str | None = None
    error_message: str | None = None
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None
    updated_at: datetime


class ExtractedImage(BaseModel):
    name: str
    data: bytes = Field(repr=False, exclude=True)
    storage_path: str | None = None


class PageContent(BaseModel):
    page_number: int
    text: str = ""
    images: list[ExtractedImage] = Field(default_factory=list)


class Evidence(BaseModel):
    page: int | None = None
    quote: str | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)


class ExtractedField(BaseModel):
    value: str | None = None
    evidence: Evidence | None = None


class PatentComplaintInfo(BaseModel):
    court: ExtractedField = Field(default_factory=ExtractedField)
    case_number: ExtractedField = Field(default_factory=ExtractedField)
    plaintiff: ExtractedField = Field(default_factory=ExtractedField)
    defendant: ExtractedField = Field(default_factory=ExtractedField)
    filing_date: ExtractedField = Field(default_factory=ExtractedField)
    patent_numbers: list[ExtractedField] = Field(default_factory=list)
    alleged_infringement: ExtractedField = Field(default_factory=ExtractedField)
    requested_relief: list[ExtractedField] = Field(default_factory=list)
    attorneys: list[ExtractedField] = Field(default_factory=list)
