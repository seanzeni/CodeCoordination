from __future__ import annotations

"""
Purpose:
    Load, validate, and save settings.json.
"""

import json
from pathlib import Path
from typing import Any

from app.core.validators import validate_required_settings


class SettingsLoader:
    REQUIRED_SECTIONS = (
        "database",
        "required_columns",
        "selection_rules",
        "status_markers",
        "type_archive_pairs",
        "ui",
        "workload",
    )

    def __init__(self, settings_path: str | Path) -> None:
        self.settings_path = Path(settings_path)

    def load(self) -> dict[str, Any]:
        if not self.settings_path.exists():
            raise FileNotFoundError(f"Settings file not found: {self.settings_path}")

        with self.settings_path.open("r", encoding="utf-8") as file:
            settings: dict[str, Any] = json.load(file)

        validate_required_settings(settings, self.REQUIRED_SECTIONS, "settings")

        settings.setdefault("files", {})
        settings.setdefault("runtime", {})
        settings["runtime"].setdefault("save_on_exit", True)
        settings["runtime"].setdefault("last_release", "")
        settings["runtime"].setdefault("last_mode", "PROD")
        settings["runtime"].setdefault("last_theme", settings.get("theme", "dark"))
        settings["runtime"].setdefault(
            "last_thread_count",
            settings.get("workload", {}).get("default_thread_count", 1),
        )
        settings["runtime"].setdefault("last_output_folder", "")

        settings["ui"].setdefault("allowed_themes", ["dark", "light"])
        settings["ui"].setdefault("card_border_width", 1)
        settings["ui"].setdefault("card_border_dark", "#555555")
        settings["ui"].setdefault("card_border_light", "#D0D0D0")

        return settings

    @staticmethod
    def save(settings_path: str | Path, settings: dict[str, Any]) -> None:
        path = Path(settings_path)
        with path.open("w", encoding="utf-8") as file:
            json.dump(settings, file, indent=2, sort_keys=False)
