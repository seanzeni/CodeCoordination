from __future__ import annotations

"""
Purpose:
    Current application runtime state.
"""

from dataclasses import dataclass, field
from pathlib import Path

from app.core.models import Element, InventoryIssue, ReleaseEffort


@dataclass(slots=True)
class AppState:
    release: str = ""
    mode: str = "PROD"
    thread_count: int = 1
    current_xls_path: Path | None = None

    selected_effort_ids: set[str] = field(default_factory=set)
    inventory_effort_ids: set[str] = field(default_factory=set)

    release_efforts: list[ReleaseEffort] = field(default_factory=list)
    loaded_elements: list[Element] = field(default_factory=list)
    inventory_issues: list[InventoryIssue] = field(default_factory=list)

    all_release_elements: list[Element] = field(default_factory=list)
    effort_dates: dict[str, str] = field(default_factory=dict)
    effort_release_lookup: dict[str, str] = field(default_factory=dict)

    def reset_release_data(self) -> None:
        self.selected_effort_ids.clear()
        self.inventory_effort_ids.clear()
        self.release_efforts.clear()
        self.loaded_elements.clear()
        self.inventory_issues.clear()
        self.all_release_elements.clear()
        self.effort_dates.clear()
        self.effort_release_lookup.clear()

    def reset_elements(self) -> None:
        self.loaded_elements.clear()
        self.inventory_issues.clear()
