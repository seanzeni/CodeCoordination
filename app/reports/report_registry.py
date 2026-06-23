from __future__ import annotations

"""
Purpose:
    Central report registry.
"""

from datetime import datetime
from pathlib import Path
from typing import Any

from app.reports.effort_summary_report import EffortSummaryReport
from app.reports.issue_report import IssueReport
from app.reports.osg_cops_report import OsgCopsReport
from app.reports.release_estimate_report import ReleaseEstimateReport
from app.reports.release_validation_report import ReleaseValidationReport
from app.reports.report_base import ReportBase
from app.reports.report_utils import build_report_output_path


class ReportRegistry:
    def __init__(self) -> None:
        self.report_classes: list[type[ReportBase]] = [
            IssueReport,
            EffortSummaryReport,
            ReleaseEstimateReport,
            ReleaseValidationReport,
            OsgCopsReport,
        ]

    def build_reports(self, context: Any) -> list[ReportBase]:
        return [report_class(context) for report_class in self.report_classes]

    def get_report_names(self, context: Any) -> list[str]:
        return sorted(report.name for report in self.build_reports(context))

    def get_report(self, context: Any, report_name: str) -> ReportBase:
        for report in self.build_reports(context):
            if report.name == report_name:
                return report

        raise ValueError(f"Unknown report: {report_name}")

    def generate_report(
        self,
        context: Any,
        state: Any,
        report_name: str,
        output_format: str,
        output_folder: str | Path,
        include_empty: bool,
        generated_at: datetime
    ) -> Path | None:
        report = self.get_report(context, report_name)
        rows = report.build_rows(state, output_format)

        if not rows and not include_empty:
            return None

        output_path = build_report_output_path(
            report_folder=output_folder,
            release=state.release,
            report_name=report.name,
            extension=output_format,
            generated_at=generated_at
        )

        if output_format.lower() == "pdf":
            return report.export_pdf(rows, output_path)

        return report.export_csv(rows, output_path)
