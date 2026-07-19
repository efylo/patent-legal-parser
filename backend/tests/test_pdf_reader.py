from pathlib import Path

from patent_parser.infrastructure.pdf.pdf_reader import PypdfPdfReader


TEST_ASSETS = Path(__file__).resolve().parent / "assets"
SAMPLE_PDF = TEST_ASSETS / "gov.uscourts.txed.243197.1.0.pdf"


def test_reads_sample_complaint_pdf() -> None:
    """The bundled complaint PDF can be opened and produces page-level content."""
    assert SAMPLE_PDF.is_file(), f"Sample PDF is missing: {SAMPLE_PDF}"

    pages = PypdfPdfReader().extract(SAMPLE_PDF)

    assert pages
    assert [page.page_number for page in pages] == list(range(1, len(pages) + 1))
    assert any(page.text.strip() for page in pages)

    images = [image for page in pages for image in page.images]
    assert images
    assert all(image.data for image in images)

    for page in pages:
        print(f"\n--- Page {page.page_number} ---")
        print(page.text)

        for image_number, image in enumerate(page.images, start=1):
            print(
                f"Image {image_number}: "
                f"name={image.name}, "
                f"size_bytes={len(image.data)}, "
                f"storage_path={image.storage_path}"
            )
