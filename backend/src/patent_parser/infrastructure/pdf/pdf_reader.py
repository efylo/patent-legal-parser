from pathlib import Path

from pypdf import PdfReader

from patent_parser.domain.models import ExtractedImage, PageContent


class PypdfPdfReader:
    """Extract text layers and embedded images from a PDF."""

    def extract(self, path: Path) -> list[PageContent]:
        pages: list[PageContent] = []

        reader = PdfReader(path)

        for page_number, page in enumerate(reader.pages, start=1):
            images = [
                ExtractedImage(name=str(image.name), data=image.data)
                for image in page.images
            ]
            pages.append(
                PageContent(
                    page_number=page_number,
                    text=page.extract_text() or "",
                    images=images,
                )
            )

        return pages
