from __future__ import annotations

"""
Purpose:
    Effort-level summary report.
"""

from collections import defaultdict
from typing import Any

from app.core.app_state import AppState
from app.core.models import Element, Severity
from app.reports.report_base import ReportBase


class EffortSummaryReport(ReportBase):
    name = "Effort Summary"

    def build_rows(self, state: AppState, output_format: str = "csv") -> list[dict[str, Any]]:
        grouped: dict[str, list[Element]] = defaultdict(list)

        for element in state.loaded_elements:
            grouped[element.project].append(element)

        rows: list[dict[str, Any]] = []

        for effort, elements in sorted(grouped.items()):
            estimate = self.context.stats_service.build_estimate(elements, state.mode, state.thread_count)
            category_counts = dict(estimate.get("category_counts", {}))
            issue_count = sum(
                1
                for element in elements
                if element.severity in {Severity.WARNING, Severity.ERROR}
            )

            row: dict[str, Any] = {
                "Release": state.release,
                "Effort": effort,
                "Submitter": elements[0].source_row.get("Submitter", "") if elements else "",
                "Total Elements": len(elements),
                "Selected Elements": estimate.get("selected_elements", 0),
                "Issue Count": issue_count,
                "Estimated Time": estimate.get("estimated_time", "00:00"),
            }

            for category in self.context.stats_service.type_categories:
                row[f"{category} Count"] = category_counts.get(category, 0)

            rows.append(row)

        return rows
