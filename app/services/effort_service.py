from __future__ import annotations

"""
Purpose:
    Release effort business logic.
"""

from collections import defaultdict
from typing import Any

from app.core.models import ReleaseEffort
from app.services.db_service import DBService


class EffortService:
    def __init__(self, db_service: DBService) -> None:
        self.db_service = db_service

    def get_efforts_for_release(self, release: str) -> list[ReleaseEffort]:
        sequence = self.db_service.get_sequence_for_release(release)

        if not sequence:
            return []

        return self.db_service.get_efforts(sequence)

    def get_effort_ids(self, efforts: list[ReleaseEffort]) -> set[str]:
        return {effort.effort_id.strip() for effort in efforts if effort.effort_id.strip()}

    def get_move_date(self, effort: ReleaseEffort, mode: str) -> Any | None:
        if mode.upper() == "QUAL":
            return effort.qual_date

        return effort.prod_date

    def format_move_date(self, move_date: Any) -> str:
        if hasattr(move_date, "strftime"):
            return move_date.strftime("%Y-%m-%d")

        return str(move_date)[:10]

    def build_effort_date_lookup(self, efforts: list[ReleaseEffort], mode: str) -> dict[str, str]:
        lookup: dict[str, str] = {}

        for effort in efforts:
            move_date = self.get_move_date(effort, mode)
            if move_date and effort.effort_id.strip():
                lookup[effort.effort_id.strip()] = self.format_move_date(move_date)

        return lookup

    def group_efforts_for_tree(
        self,
        efforts: list[ReleaseEffort],
        mode: str
    ) -> dict[str, dict[str, list[ReleaseEffort]]]:
        grouped: dict[str, dict[str, list[ReleaseEffort]]] = defaultdict(
            lambda: {"Active": [], "Withdrawn": []}
        )

        for effort in efforts:
            move_date = self.get_move_date(effort, mode)
            if not move_date:
                continue

            date_text = self.format_move_date(move_date)
            bucket = "Withdrawn" if effort.withdrawn else "Active"
            grouped[date_text][bucket].append(effort)

        for date_text in grouped:
            grouped[date_text]["Active"].sort(key=lambda item: item.effort_id.upper())
            grouped[date_text]["Withdrawn"].sort(key=lambda item: item.effort_id.upper())

        return dict(grouped)

    def build_effort_label(self, effort: ReleaseEffort, has_inventory: bool) -> str:
        label = effort.effort_id

        if effort.no_inventory and has_inventory:
            return f"{label} (unexpected inv)"

        if effort.no_inventory:
            return f"{label} (no inv)"

        if not has_inventory:
            return f"{label} (missing)"

        return label

    def find_release_for_effort(self, effort_id: str) -> str | None:
        return self.db_service.find_release_for_effort(effort_id)

    def build_effort_release_lookup(self, effort_ids: set[str]) -> dict[str, str]:
        lookup: dict[str, str] = {}

        for effort_id in effort_ids:
            clean_effort_id = str(effort_id).strip()
            if not clean_effort_id:
                continue

            release = self.find_release_for_effort(clean_effort_id)

            if release:
                lookup[clean_effort_id] = release.strip()

        return lookup
