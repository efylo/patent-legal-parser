import json
from pathlib import Path
import re
from typing import Any

from patent_parser.domain.models import PageContent


class LocalStorage:
    """Simple local storage for development; replace with object storage in production."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.uploads = root / "uploads"
        self.extracted = root / "extracted"
        self.images = root / "images"
        self.results = root / "results"

        for directory in (self.uploads, self.extracted, self.images, self.results):
            directory.mkdir(parents=True, exist_ok=True)

    def save_upload(self, document_id: str, content: bytes) -> Path:
        path = self.uploads / f"{document_id}.pdf"
        path.write_bytes(content)
        return path

    def save_extracted_pages(self, document_id: str, pages: list[dict[str, Any]]) -> Path:
        path = self.extracted / f"{document_id}.json"
        path.write_text(
            json.dumps(pages, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        return path

    def save_extracted_images(self, document_id: str, pages: list[PageContent]) -> None:
        document_images = self.images / document_id
        document_images.mkdir(parents=True, exist_ok=True)

        for page in pages:
            for image_number, image in enumerate(page.images, start=1):
                extension = Path(image.name).suffix.lower()
                if not re.fullmatch(r"\.[a-z0-9]{1,10}", extension):
                    extension = ".bin"

                filename = f"page-{page.page_number}-image-{image_number}{extension}"
                path = document_images / filename
                path.write_bytes(image.data)
                image.storage_path = str(path.relative_to(self.root))

    def save_result(self, document_id: str, result: dict[str, Any]) -> Path:
        path = self.results / f"{document_id}.json"
        path.write_text(
            json.dumps(result, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        return path
