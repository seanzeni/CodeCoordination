from __future__ import annotations

"""
Purpose:
    Application entry point.
"""

import sys
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from app.config.settings_loader import SettingsLoader
from app.core.app_context import AppContext
from app.core.app_state import AppState
from app.reports.report_registry import ReportRegistry
from app.services.data_loader import DataLoader
from app.services.db_service import DBService
from app.services.effort_service import EffortService
from app.services.element_service import ElementService
from app.services.exporter import Exporter
from app.services.mainframe_location_service import MainframeLocationService
from app.services.stats_service import StatsService
from app.services.validation_service import ValidationService
from app.ui.main_window import MainWindow
from app.ui.theme_manager import ThemeManager


def get_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent

    return Path(__file__).parent


def choose_input_file(
    settings: dict,
    base_dir: Path
) -> Path | None:
    default_input_file = str(settings.get("default_input_file", ""))
    default_input_folder = Path(str(settings.get("default_input_folder", ".")))

    candidates = [
        Path(default_input_file),
        base_dir / default_input_file,
        default_input_folder / default_input_file,
    ]

    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            return candidate

    initial_dir = default_input_folder if default_input_folder.exists() else base_dir

    selected = filedialog.askopenfilename(
        title="Select Inventory Excel File",
        initialdir=str(initial_dir),
        filetypes=[("Excel Files", "*.xlsx *.xls"), ("All Files", "*.*")]
    )

    if not selected:
        return None

    return Path(selected)


def build_context(
    settings: dict,
    base_dir: Path,
    input_file: Path
) -> AppContext:
    data_loader = DataLoader(
        file_path=input_file,
        required_columns=list(settings.get("required_columns", []))
    )
    data_loader.load()

    db_service = DBService(dict(settings.get("database", {})))
    effort_service = EffortService(db_service)
    element_service = ElementService(data_loader)
    validation_service = ValidationService(settings)
    stats_service = StatsService(settings)
    exporter = Exporter(settings, base_dir)
    report_registry = ReportRegistry()
    theme_manager = ThemeManager()

    return AppContext(
        base_dir=base_dir,
        settings=settings,
        data_loader=data_loader,
        db_service=db_service,
        effort_service=effort_service,
        element_service=element_service,
        validation_service=validation_service,
        stats_service=stats_service,
        exporter=exporter,
        report_registry=report_registry,
        theme_manager=theme_manager,
        location_service=None
    )


def main() -> None:
    base_dir = get_base_dir()
    settings_path = base_dir / "settings.json"

    try:
        settings = SettingsLoader(settings_path).load()
    except Exception as exc:
        messagebox.showerror("Settings Error", str(exc))
        return

    ctk.set_appearance_mode(str(settings.get("runtime", {}).get("last_theme", settings.get("theme", "dark"))))
    ctk.set_default_color_theme(str(settings.get("color_theme", "blue")))

    input_file = choose_input_file(settings, base_dir)
    if input_file is None:
        return

    if settings.get("files", {}).get("remember_last_used_files", False):
        settings["default_input_file"] = str(input_file)
        settings.setdefault("files", {})["default_input_file"] = str(input_file)
        try:
            SettingsLoader(settings_path).save(settings_path, settings)
        except Exception:
            pass

    try:
        context = build_context(settings, base_dir, input_file)
    except Exception as exc:
        messagebox.showerror("Startup Error", str(exc))
        return

    runtime = settings.get("runtime", {})
    state = AppState(
        current_xls_path=input_file,
        release=str(runtime.get("last_release", "")),
        mode=str(runtime.get("last_mode", "PROD")),
        thread_count=int(runtime.get("last_thread_count", context.stats_service.default_thread_count))
    )

    app = MainWindow(context=context, state=state)
    app.mainloop()


if __name__ == "__main__":
    main()
