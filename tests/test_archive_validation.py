from __future__ import annotations

from app.core.models import ArchiveStatus, Element
from app.services.validation_service import ValidationService


class FakeLocationService:
    def __init__(self) -> None:
        self.envs: set[tuple[str, str, str]] = set()

    def add(self, element: str, type_: str, env: str) -> None:
        self.envs.add((element.upper(), type_.upper(), env.upper()))

    def exists_in_env(self, element: str, type_: str, env: str) -> bool:
        return (element.upper(), type_.upper(), env.upper()) in self.envs

    def exists_in_fixp1(self, element: str, type_: str) -> bool:
        return self.exists_in_env(element, type_, "FIXP1")

    def find(self, element: str, type_: str):
        return []


def make_service() -> ValidationService:
    return ValidationService(
        {
            "type_archive_pairs": [["OAPS", "OCOB"]],
            "selection_rules": {},
            "status_markers": {"marker_columns": ["Package"]},
        }
    )


def make_archive() -> Element:
    return Element(
        release="REL1",
        project="EFF1",
        element="PGM001",
        type="OAPS",
        source_row={"Package": "ARCHIVE"},
    )


def test_archive_without_selected_replacement_is_warning() -> None:
    service = make_service()
    element = make_archive()
    location = FakeLocationService()

    service.apply_archive_status([element], location, "PROD")

    assert element.archive_status == ArchiveStatus.POTENTIAL_ARCHIVE_WITHOUT_REPLACEMENT
    assert element.archive_status.severity.value == "WARNING"


def test_archive_without_selected_replacement_found_in_qual_is_error() -> None:
    service = make_service()
    element = make_archive()
    location = FakeLocationService()
    location.add("PGM001", "OCOB", "QUAL1")

    service.apply_archive_status([element], location, "PROD")

    assert element.archive_status == ArchiveStatus.HIGHLY_LIKELY_MISSING_PROGRAM_MOVE
    assert element.archive_status.severity.value == "ERROR"
