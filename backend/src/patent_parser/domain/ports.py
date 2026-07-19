from pathlib import Path
from typing import Protocol

from patent_parser.domain.models import PageContent, PatentComplaintInfo


class PdfReader(Protocol):
    def extract(self, path: Path) -> list[PageContent]:
        """Extract page-level content from a PDF file."""


class ComplaintExtractor(Protocol):
    def extract(self, pages: list[PageContent]) -> PatentComplaintInfo:
        """Extract structured complaint information from page content."""
