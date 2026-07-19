import pytest

from patent_parser.domain.models import PageContent, PatentComplaintInfo
from patent_parser.infrastructure.llm.complaint_extractor import OllamaComplaintExtractor


class FakeStructuredModel:
    def __init__(self, response: PatentComplaintInfo) -> None:
        self.response = response
        self.messages = []

    def invoke(self, messages):
        self.messages = messages
        return self.response


def test_extracts_structured_result_from_page_content() -> None:
    expected = PatentComplaintInfo.model_validate(
        {
            "court": {
                "value": "United States District Court",
                "evidence": {"page": 1, "quote": "UNITED STATES DISTRICT COURT"},
            }
        }
    )
    structured_model = FakeStructuredModel(expected)
    extractor = OllamaComplaintExtractor(structured_model=structured_model)

    result = extractor.extract(
        [
            PageContent(page_number=1, text="UNITED STATES DISTRICT COURT"),
            PageContent(page_number=2, text=""),
        ]
    )

    assert result == expected
    assert "[Page 1]" in structured_model.messages[1].content
    assert "UNITED STATES DISTRICT COURT" in structured_model.messages[1].content
    assert "[Page 2]" not in structured_model.messages[1].content


def test_rejects_document_larger_than_configured_limit() -> None:
    extractor = OllamaComplaintExtractor(
        max_input_characters=10,
        structured_model=FakeStructuredModel(PatentComplaintInfo()),
    )

    with pytest.raises(ValueError, match="exceeds the configured input limit"):
        extractor.extract([PageContent(page_number=1, text="This text is too long.")])
