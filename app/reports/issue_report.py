from __future__ import annotations

"""
Purpose:
    Master issue report.
"""

from collections import Counter
from typing import Any

from app.core.app_state import AppState
from app.core.models import Severity
from app.reports.report_base import ReportBase


class IssueReport(ReportBase):
    name = "Issue Report"

    def build_rows(self, state: AppState, output_format: str = "csv") -> list[dict[str, Any]]:
        if output_format.lower() == "pdf":
            return self.build_summary_rows(state)

        return self.build_detail_rows(state)

    def build_detail_rows(self, state: AppState) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []

        for element in state.loaded_elements:
            if element.severity == Severity.INFO:
                continue

            rows.append({
                "Release": element.release,
                "Effort": element.project,
                "Submitter": element.source_row.get("Submitter", ""),
                "Element": element.element,
                "Type": element.type,
                "Issue Type": ", ".join(element.active_statuses),
                "Severity": element.severity.value,
                "Reason": element.display_reason,
                "Application": element.source_row.get("Application", ""),
                "Package": element.source_row.get("Package", ""),
                "Area": element.source_row.get("Area", ""),
                "Service": element.source_row.get("Service", ""),
            })

        for issue in state.inventory_issues:
            rows.append({
                "Release": issue.release,
                "Effort": issue.effort_id,
                "Submitter": "",
                "Element": "",
                "Type": "",
                "Issue Type": issue.issue_type.value,
                "Severity": issue.issue_type.severity.value,
                "Reason": issue.reason,
                "Application": "",
                "Package": "",
                "Area": "",
                "Service": "",
            })

        return sorted(
            rows,
            key=lambda row: (
                str(row.get("Issue Type", "")),
                str(row.get("Element", "")),
                str(row.get("Effort", "")),
            )
        )

    def build_summary_rows(self, state: AppState) -> list[dict[str, Any]]:
        detail_rows = self.build_detail_rows(state)
        counts = Counter(str(row.get("Issue Type", "")) for row in detail_rows)

        return [
            {"Issue Type": issue_type, "Count": count}
            for issue_type, count in sorted(counts.items())
        ]
