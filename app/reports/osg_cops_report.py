from __future__ import annotations

"""
Purpose:
    Selected OSG/COPS report.
"""

from typing import Any

from app.core.app_state import AppState
from app.reports.report_base import ReportBase


class OsgCopsReport(ReportBase):
    name = "OSG COPS"

    def build_rows(self, state: AppState, output_format: str = "csv") -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        seen: set[tuple[str, str]] = set()

        for element in sorted(
            [item for item in state.loaded_elements if item.selected],
            key=lambda item: (item.element.upper(), item.type.upper(), item.project.upper())
        ):
            if not (
                element.element.upper().startswith(("O", "X"))
                or element.type.upper().startswith(("O", "X"))
            ):
                continue

            if state.mode.upper() == "PROD" and element.key in seen:
                continue

            seen.add(element.key)

            rows.append({
                "Release": element.release,
                "Effort": element.project,
                "Submitter": element.source_row.get("Submitter", ""),
                "Element": element.element,
                "Type": element.type,
                "Application": element.source_row.get("Application", ""),
                "Package": element.source_row.get("Package", ""),
                "Area": element.source_row.get("Area", ""),
                "Service": element.source_row.get("Service", ""),
            })

        return rows
