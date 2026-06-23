from __future__ import annotations

"""
Purpose:
    Inventory-vs-SQL release validation report.
"""

from datetime import datetime
from typing import Any

from app.core.app_state import AppState
from app.core.models import ScheduleStatus
from app.reports.report_base import ReportBase


class ReleaseValidationReport(ReportBase):
    name = "Release Validation"

    def build_rows(self, state: AppState, output_format: str = "csv") -> list[dict[str, Any]]:
        generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        rows: list[dict[str, Any]] = []

        for issue in state.inventory_issues:
            rows.append({
                "Generated At": generated_at,
                "Mode": state.mode,
                "Release": state.release,
                "Effort": issue.effort_id,
                "Issue Type": issue.issue_type.value,
                "Reason": issue.reason,
                "Expected Release": issue.expected_release,
                "Inventory Release": issue.inventory_release,
            })

        for element in state.loaded_elements:
            if element.schedule_status == ScheduleStatus.OK:
                continue

            rows.append({
                "Generated At": generated_at,
                "Mode": state.mode,
                "Release": state.release,
                "Effort": element.project,
                "Issue Type": element.schedule_status.value,
                "Reason": element.display_reason,
                "Expected Release": "",
                "Inventory Release": element.release,
            })

        return rows
