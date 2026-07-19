from patent_parser.infrastructure.storage.local_storage import LocalStorage


def test_local_storage_saves_upload(tmp_path) -> None:
    storage = LocalStorage(tmp_path)

    path = storage.save_upload("document-1", b"%PDF-test")

    assert path.read_bytes() == b"%PDF-test"
    assert path.name == "document-1.pdf"
