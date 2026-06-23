from __future__ import annotations

"""
Purpose:
    Top toolbar.
"""

from typing import Any, Callable
import tkinter as tk

import customtkinter as ctk

from app.core.validators import validate_thread_count


class Toolbar(ctk.CTkFrame):
    def __init__(
        self,
        parent: ctk.CTk,
        settings: dict[str, Any],
        releases: list[str],
        on_release_changed: Callable[[str], None],
        on_mode_changed: Callable[[str], None],
        on_thread_changed: Callable[[int], None],
        on_theme_changed: Callable[[str], None],
    ) -> None:
        super().__init__(parent, corner_radius=10)

        self.settings = settings
        self.on_release_changed = on_release_changed
        self.on_mode_changed = on_mode_changed
        self.on_thread_changed = on_thread_changed
        self.on_theme_changed = on_theme_changed

        ui = dict(settings.get("ui", {}))
        workload = dict(settings.get("workload", {}))

        self.min_threads = int(ui.get("min_threads", 1))
        self.max_threads = int(ui.get("max_threads", 20))

        self.mode_var = tk.StringVar(value=str(settings.get("runtime", {}).get("last_mode", "PROD")))
        self.release_var = tk.StringVar(value="")
        self.thread_var = tk.IntVar(value=int(settings.get("runtime", {}).get("last_thread_count", workload.get("default_thread_count", 1))))
        self.theme_var = tk.StringVar(value=str(settings.get("runtime", {}).get("last_theme", settings.get("theme", "dark"))))

        self._build_ui(releases)

    def _build_ui(self, releases: list[str]) -> None:
        self.grid_columnconfigure(3, weight=1)

        ctk.CTkLabel(
            self,
            text=str(self.settings.get("window_title", "Mainframe Export Tool")),
            font=ctk.CTkFont(size=22, weight="bold")
        ).grid(row=0, column=0, padx=12, pady=10, sticky="w")

        ctk.CTkRadioButton(self, text="PROD", variable=self.mode_var, value="PROD", command=self._mode_changed).grid(row=0, column=1, padx=6)
        ctk.CTkRadioButton(self, text="QUAL", variable=self.mode_var, value="QUAL", command=self._mode_changed).grid(row=0, column=2, padx=6)

        self.release_menu = ctk.CTkOptionMenu(
            self,
            values=releases or [""],
            variable=self.release_var,
            command=lambda value: self.on_release_changed(str(value))
        )
        self.release_menu.grid(row=0, column=3, padx=12, sticky="w")

        thread_frame = ctk.CTkFrame(self, fg_color="transparent")
        thread_frame.grid(row=0, column=4, padx=8)

        ctk.CTkLabel(thread_frame, text="Threads").pack(side="left", padx=(0, 5))
        ctk.CTkButton(thread_frame, text="-", width=32, command=self.decrease_thread).pack(side="left", padx=2)

        entry = ctk.CTkEntry(thread_frame, textvariable=self.thread_var, width=45, justify="center")
        entry.pack(side="left", padx=2)
        entry.bind("<Return>", lambda event: self._thread_changed())
        entry.bind("<FocusOut>", lambda event: self._thread_changed())

        ctk.CTkButton(thread_frame, text="+", width=32, command=self.increase_thread).pack(side="left", padx=2)

        ctk.CTkOptionMenu(
            self,
            values=["dark", "light"],
            variable=self.theme_var,
            command=self._theme_changed,
            width=100
        ).grid(row=0, column=5, padx=12)

    def get_mode(self) -> str:
        return self.mode_var.get()

    def get_thread_count(self) -> int:
        try:
            value = int(self.thread_var.get())
        except Exception:
            value = 1

        value = validate_thread_count(value, self.min_threads, self.max_threads)
        self.thread_var.set(value)
        return value

    def set_release_values(self, releases: list[str]) -> None:
        self.release_menu.configure(values=releases or [""])

    def decrease_thread(self) -> None:
        self.thread_var.set(self.get_thread_count() - 1)
        self._thread_changed()

    def increase_thread(self) -> None:
        self.thread_var.set(self.get_thread_count() + 1)
        self._thread_changed()

    def _thread_changed(self) -> None:
        self.on_thread_changed(self.get_thread_count())

    def _mode_changed(self) -> None:
        self.on_mode_changed(self.mode_var.get())

    def _theme_changed(self, value: str) -> None:
        ctk.set_appearance_mode(value)
        self.on_theme_changed(value)
