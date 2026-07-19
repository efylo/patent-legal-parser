from pathlib import Path

from patent_parser.domain.models import PageContent, PatentComplaintInfo
from patent_parser.domain.ports import ComplaintExtractor, PdfReader


class DocumentProcessor:
    """Coordinates PDF extraction and structured information extraction."""

    def __init__(
        self,
        pdf_reader: PdfReader,
        complaint_extractor: ComplaintExtractor | None = None,
    ) -> None:
        self.pdf_reader = pdf_reader
        self.complaint_extractor = complaint_extractor

    def extract_pages(self, path: Path) -> list[PageContent]:
        return self.pdf_reader.extract(path)

    def extract_information(self, pages: list[PageContent]) -> PatentComplaintInfo:
        if self.complaint_extractor is None:
            raise RuntimeError("Complaint extractor is not configured yet.")
        return self.complaint_extractor.extract(pages)
