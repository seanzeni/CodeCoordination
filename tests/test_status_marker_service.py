from app.core.models import Element
from app.services.status_marker_service import StatusMarkerService


def make_element(package: str) -> Element:
    return Element(
        release="REL",
        project="100",
        element="ABC",
        type="COBOL",
        source_row={"Package": package},
    )


def test_detect_do_not_move_marker() -> None:
    service = StatusMarkerService({
        "status_markers": {
            "marker_columns": ["Package"],
            "do_not_move": ["DO NOT MOVE"],
            "already_in_prod": ["PROD"],
            "already_in_qual": ["QUAL"]
        }
    })

    assert service.get_do_not_move_marker(make_element("DO NOT MOVE")) == "DO NOT MOVE"


def test_detect_target_marker_for_prod() -> None:
    service = StatusMarkerService({
        "status_markers": {
            "marker_columns": ["Package"],
            "do_not_move": ["DO NOT MOVE"],
            "already_in_prod": ["PROD"],
            "already_in_qual": ["QUAL"]
        }
    })

    assert service.get_already_in_target_marker(make_element("already PROD"), "PROD") == "PROD"
