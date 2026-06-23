from __future__ import annotations

"""
Purpose:
    Main application coordinator.
"""

import threading
from pathlib import Path
from tkinter import messagebox
from typing import Any

import customtkinter as ctk

from app.core.app_context import AppContext
from app.core.app_state import AppState
from app.core.models import Element, ReleaseEffort
from app.ui.action_bar import ActionBar
from app.ui.efforts_panel import EffortsPanel
from app.ui.elements_panel import ElementsPanel
from app.ui.report_dialog import ReportDialog
from app.ui.stats_panel import StatsPanel
from app.ui.toolbar import Toolbar


class MainWindow(ctk.CTk):
    def __init__(self, context: AppContext, state: AppState) -> None:
        super().__init__()

        self.context = context
        self.app_state = state
        self.current_theme = str(context.settings.get("runtime", {}).get("last_theme", context.settings.get("theme", "dark")))
        if self.current_theme.lower() not in {"dark", "light"}:
            self.current_theme = "dark"

        self.title(str(context.settings.get("window_title", "Mainframe Export Tool")))
        self.geometry(str(context.settings.get("window_size", "1500x900")))
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        self._build_ui()
        self.refresh_statistics()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self.toolbar = Toolbar(
            parent=self,
            settings=self.context.settings,
            releases=self.context.data_loader.get_releases(),
            on_release_changed=self.on_release_changed,
            on_mode_changed=self.on_mode_changed,
            on_thread_changed=self.on_thread_changed,
            on_theme_changed=self.on_theme_changed,
        )
        self.toolbar.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 6))

        self.stats_panel = StatsPanel(self, self.context.theme_manager, self.current_theme)
        self.stats_panel.grid(row=1, column=0, sticky="ew", padx=12, pady=6)

        body = ctk.CTkFrame(self, corner_radius=10)
        body.grid(row=2, column=0, sticky="nsew", padx=12, pady=6)
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)

        self.efforts_panel = EffortsPanel(
            parent=body,
            effort_service=self.context.effort_service,
            on_selection_changed=self.on_efforts_selected
        )
        self.efforts_panel.grid(row=0, column=0, sticky="ns", padx=(8, 4), pady=8)

        self.elements_panel = ElementsPanel(
            parent=body,
            on_selection_changed=self.on_element_selection_changed
        )
        self.elements_panel.grid(row=0, column=1, sticky="nsew", padx=(4, 8), pady=8)

        self.action_bar = ActionBar(
            parent=self,
            on_generate=self.on_generate,
            on_select_all=self.on_select_all,
            on_clear_all=self.on_clear_all,
            on_refresh=self.on_refresh,
            on_reports=self.on_reports,
            on_exit=self.on_close
        )
        self.action_bar.grid(row=3, column=0, sticky="ew", padx=12, pady=(6, 12))

    def on_release_changed(self, release: str) -> None:
        self.app_state.release = release
        self.app_state.mode = self.toolbar.get_mode()
        self.app_state.reset_release_data()

        thread = threading.Thread(target=self._load_release_worker, daemon=True)
        thread.start()

    def _load_release_worker(self) -> None:
        try:
            release_efforts = self.context.effort_service.get_efforts_for_release(self.app_state.release)
            all_release_elements = self.context.element_service.build_all_elements_for_release(self.app_state.release)

            inventory_effort_ids = {element.project for element in all_release_elements if element.project}
            sql_effort_ids = self.context.effort_service.get_effort_ids(release_efforts)
            inventory_not_in_sql_ids = inventory_effort_ids - sql_effort_ids
            effort_release_lookup = self.context.effort_service.build_effort_release_lookup(inventory_effort_ids)

            self.after(
                0,
                lambda: self._load_release_success(
                    release_efforts,
                    all_release_elements,
                    inventory_effort_ids,
                    inventory_not_in_sql_ids,
                    effort_release_lookup
                )
            )

        except Exception as exc:
            message = str(exc)
            self.after(0, lambda: messagebox.showerror("Release Load Error", message))

    def _load_release_success(
        self,
        release_efforts: list[ReleaseEffort],
        all_release_elements: list[Element],
        inventory_effort_ids: set[str],
        inventory_not_in_sql_ids: set[str],
        effort_release_lookup: dict[str, str]
    ) -> None:
        self.app_state.release_efforts = release_efforts
        self.app_state.inventory_effort_ids = inventory_effort_ids
        self.app_state.all_release_elements = all_release_elements
        self.app_state.effort_dates = self.context.effort_service.build_effort_date_lookup(
            release_efforts,
            self.app_state.mode
        )
        self.app_state.effort_release_lookup = effort_release_lookup

        self.efforts_panel.load_efforts(
            efforts=release_efforts,
            mode=self.app_state.mode,
            inventory_effort_ids=inventory_effort_ids,
            inventory_not_in_sql_ids=inventory_not_in_sql_ids
        )

        self.refresh_statistics()

    def on_mode_changed(self, mode: str) -> None:
        self.app_state.mode = mode

        if self.app_state.release:
            self.on_release_changed(self.app_state.release)

    def on_thread_changed(self, thread_count: int) -> None:
        self.app_state.thread_count = thread_count
        self.refresh_statistics()

    def on_theme_changed(self, theme: str) -> None:
        self.current_theme = theme
        self.stats_panel.set_theme(theme)
        self.refresh_statistics()

    def on_efforts_selected(self, effort_ids: set[str]) -> None:
        self.app_state.selected_effort_ids = effort_ids

        elements = self.context.element_service.build_elements_for_efforts(
            release=self.app_state.release,
            effort_ids=effort_ids
        )

        elements, inventory_issues = self.context.validation_service.validate_elements(
            elements=elements,
            all_release_elements=self.app_state.all_release_elements,
            release_efforts=self.app_state.release_efforts,
            selected_effort_ids=self.app_state.selected_effort_ids,
            effort_release_lookup=self.app_state.effort_release_lookup,
            location_service=self.context.location_service,
            mode=self.app_state.mode,
            release=self.app_state.release
        )

        self.app_state.loaded_elements = self.context.element_service.get_visible_elements(elements)
        self.app_state.inventory_issues = inventory_issues

        self.elements_panel.load_elements(self.app_state.loaded_elements)
        self.refresh_statistics()

    def on_element_selection_changed(self) -> None:
        self.refresh_statistics()

    def on_select_all(self) -> None:
        self.elements_panel.select_all()
        self.refresh_statistics()

    def on_clear_all(self) -> None:
        self.elements_panel.clear_all()
        self.refresh_statistics()

    def on_generate(self) -> None:
        try:
            path = self.context.exporter.export(
                elements=self.app_state.loaded_elements,
                mode=self.app_state.mode,
                release=self.app_state.release
            )
            messagebox.showinfo("Export Complete", f"Export created:\n{path}")
        except Exception as exc:
            messagebox.showerror("Export Error", str(exc))

    def on_reports(self) -> None:
        ReportDialog(self, self.context, self.app_state)

    def on_refresh(self) -> None:
        dialog = ctk.CTkInputDialog(
            text="Refresh what? Enter SQL, Excel, or Both:",
            title="Refresh"
        )
        choice = str(dialog.get_input() or "").strip().upper()

        if choice not in {"SQL", "EXCEL", "BOTH"}:
            return

        try:
            if choice in {"EXCEL", "BOTH"}:
                self.context.data_loader.reload()
                self.toolbar.set_release_values(self.context.data_loader.get_releases())

            if choice in {"SQL", "BOTH"} and self.app_state.release:
                self.on_release_changed(self.app_state.release)
                return

            if self.app_state.selected_effort_ids:
                self.on_efforts_selected(self.app_state.selected_effort_ids)

            self.refresh_statistics()

        except Exception as exc:
            messagebox.showerror("Refresh Error", str(exc))

    def refresh_statistics(self) -> None:
        selected_effort_count = len(self.app_state.selected_effort_ids & self.app_state.inventory_effort_ids)

        stats = self.context.stats_service.build_statistics(
            elements=self.app_state.loaded_elements,
            inventory_issues=self.app_state.inventory_issues,
            selected_effort_count=selected_effort_count,
            mode=self.app_state.mode,
            thread_count=self.app_state.thread_count
        )

        self.stats_panel.update_statistics(stats)


def on_close(self) -> None:
    runtime = self.context.settings.setdefault("runtime", {})
    if runtime.get("save_on_exit", True):
        runtime["last_release"] = self.app_state.release
        runtime["last_mode"] = self.app_state.mode
        runtime["last_theme"] = self.current_theme
        runtime["last_thread_count"] = self.app_state.thread_count
        try:
            from app.config.settings_loader import SettingsLoader
            SettingsLoader.save(self.context.base_dir / "settings.json", self.context.settings)
        except Exception:
            pass
    self.destroy()
