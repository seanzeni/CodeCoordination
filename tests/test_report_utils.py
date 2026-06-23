from app.reports.report_utils import safe_name


def test_safe_name_replaces_bad_chars() -> None:
    assert safe_name("REL 2026/07") == "REL_2026_07"
