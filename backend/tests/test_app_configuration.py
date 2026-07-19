from patent_parser.api.main import create_app
from patent_parser.infrastructure.llm.complaint_extractor import OllamaComplaintExtractor


def test_app_configures_ollama_complaint_extractor(tmp_path) -> None:
    app = create_app(data_root=tmp_path / "data")

    assert isinstance(app.state.processor.complaint_extractor, OllamaComplaintExtractor)
