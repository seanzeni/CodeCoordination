from __future__ import annotations

"""
Purpose:
    Detect movement status markers from inventory rows.
"""

from typing import Any

from app.core.models import Element


class StatusMarkerService:
    def __init__(self, settings: dict[str, Any]) -> None:
        status_settings = dict(settings.get("status_markers", {}))

        self.marker_columns = [
            str(column)
            for column in status_settings.get("marker_columns", ["Package"])
        ]
        self.do_not_move_markers = self._normalize_markers(status_settings.get("do_not_move", []))
        self.already_in_prod_markers = self._normalize_markers(status_settings.get("already_in_prod", []))
        self.already_in_qual_markers = self._normalize_markers(status_settings.get("already_in_qual", []))

    def _normalize_markers(self, values: object) -> list[str]:
        if not isinstance(values, list):
            return []

        return [str(value).strip().upper() for value in values if str(value).strip()]

    def get_marker_text(self, element: Element) -> str:
        values: list[str] = []

        for column in self.marker_columns:
            value = str(element.source_row.get(column, "")).strip()
            if value:
                values.append(value)

        return " ".join(values).upper()

    def find_marker(self, text: str, markers: list[str]) -> str | None:
        clean_text = str(text).upper()

        for marker in markers:
            if marker in clean_text:
                return marker

        return None

    def get_do_not_move_marker(self, element: Element) -> str | None:
        return self.find_marker(self.get_marker_text(element), self.do_not_move_markers)

    def get_already_in_target_marker(self, element: Element, mode: str) -> str | None:
        if mode.upper() == "PROD":
            return self.find_marker(self.get_marker_text(element), self.already_in_prod_markers)

        if mode.upper() == "QUAL":
            return self.find_marker(self.get_marker_text(element), self.already_in_qual_markers)

        return None
