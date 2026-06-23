from __future__ import annotations

"""
Purpose:
    Workload and dashboard statistics.
"""

from math import ceil
from typing import Any

from app.core.models import Element, Severity


class StatsService:
    def __init__(self, settings: dict[str, Any]) -> None:
        workload = dict(settings.get("workload", {}))
        self.default_thread_count = int(workload.get("default_thread_count", 1))
        self.type_categories: dict[str, list[str]] = dict(workload.get("type_categories", {}))
        self.types_per_hour: dict[str, Any] = dict(workload.get("types_per_hour", {}))

    @staticmethod
    def format_minutes(total_minutes: int) -> str:
        hours = int(total_minutes) // 60
        minutes = int(total_minutes) % 60
        return f"{hours:02d}:{minutes:02d}"

    def categorize_type(self, type_name: str) -> str:
        clean_type = str(type_name or "").strip().upper()

        for category, values in self.type_categories.items():
            if clean_type in {str(value).strip().upper() for value in values}:
                return str(category)

        return "JCL"

    def get_rate_per_hour(self, category: str, mode: str) -> float:
        mode_rates = dict(self.types_per_hour.get(mode.upper(), {}))
        rate = float(mode_rates.get(category, 0))
        return rate if rate > 0 else -1.0

    def get_category_counts(self, elements: list[Element]) -> dict[str, int]:
        counts = {str(category): 0 for category in self.type_categories}

        for element in elements:
            if not element.selected:
                continue

            category = self.categorize_type(element.type)
            counts[category] = counts.get(category, 0) + 1

        return counts

    def get_category_minutes(self, counts: dict[str, int], mode: str, thread_count: int) -> dict[str, int]:
        minutes_by_category: dict[str, int] = {}
        clean_threads = max(int(thread_count), 1)

        for category, count in counts.items():
            if count <= 0:
                minutes_by_category[category] = 0
                continue

            rate = self.get_rate_per_hour(category, mode)

            if rate <= 0:
                minutes = count
            else:
                minutes = ceil((count / rate) * 60)

            if minutes <= 0:
                minutes = 1

            minutes_by_category[category] = ceil(minutes / clean_threads)

        return minutes_by_category

    def build_estimate(self, elements: list[Element], mode: str, thread_count: int) -> dict[str, Any]:
        counts = self.get_category_counts(elements)
        minutes = self.get_category_minutes(counts, mode, thread_count)
        total_minutes = sum(minutes.values())

        selected_count = sum(1 for element in elements if element.selected)

        return {
            "selected_elements": selected_count,
            "category_counts": counts,
            "category_minutes": minutes,
            "total_minutes": total_minutes,
            "estimated_time": self.format_minutes(total_minutes),
            "thread_count": max(int(thread_count), 1),
        }

    def build_statistics(
        self,
        elements: list[Element],
        inventory_issues: list[Any],
        selected_effort_count: int,
        mode: str,
        thread_count: int
    ) -> dict[str, Any]:
        estimate = self.build_estimate(elements, mode, thread_count)

        issue_count = sum(
            1
            for element in elements
            if element.severity in {Severity.WARNING, Severity.ERROR}
        ) + len(inventory_issues)

        return {
            "efforts": selected_effort_count,
            "available_elements": len(elements),
            "selected_elements": estimate.get("selected_elements", 0),
            "issues": issue_count,
            "estimated_time": estimate.get("estimated_time", "00:00"),
            "category_counts": estimate.get("category_counts", {}),
            "category_minutes": estimate.get("category_minutes", {}),
        }
