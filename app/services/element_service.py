from __future__ import annotations

"""
Purpose:
    Convert loaded inventory rows into Element objects.
"""

from typing import Any

import pandas as pd

from app.core.models import Element
from app.services.data_loader import DataLoader


class ElementService:
    def __init__(self, loader: DataLoader) -> None:
        self.loader = loader

    def build_elements_for_efforts(self, release: str, effort_ids: set[str]) -> list[Element]:
        df = self.loader.filter_release_projects(release, effort_ids)
        return self.build_elements_from_dataframe(df)

    def build_all_elements_for_release(self, release: str) -> list[Element]:
        df = self.loader.filter_release(release)
        return self.build_elements_from_dataframe(df)

    def build_elements_from_dataframe(self, df: pd.DataFrame) -> list[Element]:
        elements: list[Element] = []

        for _, row in df.iterrows():
            source_row: dict[str, Any] = row.to_dict()

            elements.append(
                Element(
                    release=str(source_row.get("Release", "")).strip(),
                    project=str(source_row.get("Project", "")).strip(),
                    element=str(source_row.get("Element", "")).strip(),
                    type=str(source_row.get("Type", "")).strip(),
                    expected_subsystem=str(source_row.get("Subsys", "")).strip(),
                    expected_system=str(source_row.get("System", "")).strip(),
                    expected_region=str(source_row.get("Act Rgn", "")).strip(),
                    source_row=source_row,
                )
            )

        return elements

    def get_visible_elements(self, elements: list[Element]) -> list[Element]:
        return sorted(
            [
                element
                for element in elements
                if element.color != "hidden"
            ],
            key=lambda element: element.display_sort_key
        )
