from __future__ import annotations

"""
Purpose:
    Base report contract.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any
import csv

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.app_state import AppState


class ReportBase(ABC):
    name: str = ""

    def __init__(self, context: Any) -> None:
        self.context = context

    @abstractmethod
    def build_rows(self, state: AppState, output_format: str = "csv") -> list[dict[str, Any]]:
        pass

    def export_csv(self, rows: list[dict[str, Any]], output_path: str | Path) -> Path:
        path = Path(output_path)

        if not rows:
            rows = [{"Message": "No report data found."}]

        path.parent.mkdir(parents=True, exist_ok=True)

        with path.open("w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

        return path

    def export_pdf(self, rows: list[dict[str, Any]], output_path: str | Path) -> Path:
        path = Path(output_path)

        if not rows:
            rows = [{"Message": "No report data found."}]

        doc = SimpleDocTemplate(
            str(path),
            pagesize=landscape(letter),
            rightMargin=24,
            leftMargin=24,
            topMargin=36,
            bottomMargin=36,
        )
        styles = getSampleStyleSheet()
        story = [Paragraph(self.name, styles["Title"]), Spacer(1, 12)]

        headers = list(rows[0].keys())
        data = [headers]

        for row in rows:
            data.append([
                Paragraph(str(row.get(header, "")), styles["BodyText"])
                for header in headers
            ])

        table = Table(data, repeatRows=1, splitByRow=True)
        table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ])
        )

        story.append(table)
        doc.build(story)

        return path
