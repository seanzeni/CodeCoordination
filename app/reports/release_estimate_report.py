from __future__ import annotations

"""
Purpose:
    Release date estimate report.
"""

from collections import defaultdict
from typing import Any

from app.core.app_state import AppState
from app.core.models import Element
from app.reports.report_base import ReportBase


class ReleaseEstimateReport(ReportBase):
    name = "Release Date Estimate"

    def build_rows(self, state: AppState, output_format: str = "csv") -> list[dict[str, Any]]:
        grouped: dict[str, list[Element]] = defaultdict(list)

        for element in state.loaded_elements:
            grouped[element.project].append(element)

        rows: list[dict[str, Any]] = []
        total_elements = 0
        total_minutes = 0

        for effort, elements in sorted(grouped.items()):
            estimate = self.context.stats_service.build_estimate(elements, state.mode, state.thread_count)
            category_counts = dict(estimate.get("category_counts", {}))

            row: dict[str, Any] = {
                "Move Date": state.effort_dates.get(effort, ""),
                "Effort": effort,
                "Selected Elements": estimate.get("selected_elements", 0),
                "Thread Count": state.thread_count,
                "Estimated Time": estimate.get("estimated_time", "00:00"),
            }

            for category in self.context.stats_service.type_categories:
                row[f"{category} Count"] = category_counts.get(category, 0)

            rows.append(row)
            total_elements += int(estimate.get("selected_elements", 0))
            total_minutes += int(estimate.get("total_minutes", 0))

        if rows:
            total_row: dict[str, Any] = {
                "Move Date": "TOTAL",
                "Effort": "",
                "Selected Elements": total_elements,
                "Thread Count": state.thread_count,
                "Estimated Time": self.context.stats_service.format_minutes(total_minutes),
            }

            for category in self.context.stats_service.type_categories:
                total_row[f"{category} Count"] = sum(int(row.get(f"{category} Count", 0)) for row in rows)

            rows.append(total_row)

        return rows
