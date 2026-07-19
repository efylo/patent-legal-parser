from patent_parser.domain.models import PatentComplaintInfo


def test_patent_complaint_info_has_empty_defaults() -> None:
    result = PatentComplaintInfo()

    assert result.plaintiff.value is None
    assert result.patent_numbers == []
