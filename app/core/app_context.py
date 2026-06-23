from __future__ import annotations

"""
Purpose:
    Application dependency container.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.reports.report_registry import ReportRegistry
from app.services.data_loader import DataLoader
from app.services.db_service import DBService
from app.services.effort_service import EffortService
from app.services.element_service import ElementService
from app.services.exporter import Exporter
from app.services.mainframe_location_service import MainframeLocationService
from app.services.stats_service import StatsService
from app.services.validation_service import ValidationService
from app.ui.theme_manager import ThemeManager


@dataclass(slots=True)
class AppContext:
    base_dir: Path
    settings: dict[str, Any]

    data_loader: DataLoader
    db_service: DBService
    effort_service: EffortService
    element_service: ElementService
    validation_service: ValidationService
    stats_service: StatsService
    exporter: Exporter
    report_registry: ReportRegistry
    theme_manager: ThemeManager

    location_service: MainframeLocationService | None = None
