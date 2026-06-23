from __future__ import annotations

"""
Purpose:
    Right-side element table.
"""

from typing import Callable
import tkinter as tk
from tkinter import ttk

import customtkinter as ctk

from app.core.models import Element


class ElementsPanel(ctk.CTkFrame):
    def __init__(self, parent: ctk.CTkFrame, on_selection_changed: Callable[[], None]) -> None:
        super().__init__(parent, corner_radius=8)
        self.on_selection_changed = on_selection_changed
        self.available_elements: list[Element] = []
        self.displayed_elements: list[Element] = []
        self.search_var = tk.StringVar(value="")
        self.sort_column: str | None = None
        self.sort_descending = False
        self._build_ui()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        ctk.CTkLabel(self, text="Elements", font=ctk.CTkFont(size=15, weight="bold")).grid(row=0, column=0, sticky="w", padx=8, pady=(8, 4))

        search_frame = ctk.CTkFrame(self, fg_color="transparent")
        search_frame.grid(row=1, column=0, sticky="ew", padx=8, pady=4)
        search_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(search_frame, text="Search").grid(row=0, column=0, padx=(0, 6))
        ctk.CTkEntry(search_frame, textvariable=self.search_var).grid(row=0, column=1, sticky="ew")
        ctk.CTkButton(search_frame, text="Clear", width=70, command=self.clear_search).grid(row=0, column=2, padx=(6, 0))

        self.search_var.trace_add("write", lambda *_: self.refresh_table())

        self.count_label = ctk.CTkLabel(self, text="Displaying 0 of 0 available elements")
        self.count_label.grid(row=2, column=0, sticky="w", padx=8, pady=(0, 4))

        frame = ctk.CTkFrame(self)
        frame.grid(row=3, column=0, sticky="nsew", padx=8, pady=8)
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(0, weight=1)

        scrollbar = ttk.Scrollbar(frame)
        scrollbar.grid(row=0, column=1, sticky="ns")

        self.tree = ttk.Treeview(
            frame,
            columns=("selected", "element", "type", "effort", "severity", "reason"),
            show="headings",
            yscrollcommand=scrollbar.set
        )
        scrollbar.configure(command=self.tree.yview)

        headings = {
            "selected": "Selected",
            "element": "Element",
            "type": "Type",
            "effort": "Effort",
            "severity": "Severity",
            "reason": "Reason",
        }

        for column, heading in headings.items():
            self.tree.heading(column, text=heading, command=lambda col=column: self.set_sort_column(col))

        self.tree.column("selected", width=80, anchor="center")
        self.tree.column("element", width=140)
        self.tree.column("type", width=100)
        self.tree.column("effort", width=100)
        self.tree.column("severity", width=100)
        self.tree.column("reason", width=650)
        self.tree.grid(row=0, column=0, sticky="nsew")

        self.tree.tag_configure("error", background="#663333", foreground="#ffffff")
        self.tree.tag_configure("warning", background="#665533", foreground="#ffffff")
        self.tree.tag_configure("info", background="#334466", foreground="#ffffff")
        self.tree.bind("<Button-1>", self._on_click)

    def load_elements(self, elements: list[Element]) -> None:
        self.available_elements = list(elements)
        self.refresh_table()

    def clear_search(self) -> None:
        self.search_var.set("")

    def apply_search_filter(self, elements: list[Element]) -> list[Element]:
        text = self.search_var.get().strip().upper()

        if not text:
            return list(elements)

        return [
            element
            for element in elements
            if text in element.element.upper()
            or text in element.type.upper()
            or text in element.project.upper()
        ]

    def set_sort_column(self, column_name: str) -> None:
        if self.sort_column == column_name:
            self.sort_descending = not self.sort_descending
        else:
            self.sort_column = column_name
            self.sort_descending = False

        self.refresh_table()

    def get_sort_value(self, element: Element, column_name: str) -> str:
        return {
            "selected": "1" if element.selected else "0",
            "element": element.element.upper(),
            "type": element.type.upper(),
            "effort": element.project.upper(),
            "severity": element.severity.value,
            "reason": element.display_reason.upper(),
        }.get(column_name, "")

    def sort_for_display(self, elements: list[Element]) -> list[Element]:
        if self.sort_column is None:
            return list(elements)

        return sorted(
            elements,
            key=lambda element: self.get_sort_value(element, self.sort_column or ""),
            reverse=self.sort_descending
        )

    def refresh_table(self) -> None:
        self.tree.delete(*self.tree.get_children())

        filtered = self.apply_search_filter(self.available_elements)
        self.displayed_elements = self.sort_for_display(filtered)

        for index, element in enumerate(self.displayed_elements):
            tag = element.color
            self.tree.insert(
                "",
                "end",
                iid=str(index),
                values=(
                    "☑" if element.selected else "☐",
                    element.element,
                    element.type,
                    element.project,
                    element.severity.value,
                    element.display_reason,
                ),
                tags=(tag,) if tag else ()
            )

        self.count_label.configure(
            text=f"Displaying {len(self.displayed_elements)} of {len(self.available_elements)} available elements"
        )

    def _on_click(self, event: object) -> None:
        row_id = self.tree.identify_row(event.y)
        column_id = self.tree.identify_column(event.x)

        if not row_id or column_id != "#1":
            return

        element = self.displayed_elements[int(row_id)]

        if not element.selectable:
            return

        element.selected = not element.selected
        self.refresh_table()
        self.on_selection_changed()

    def select_all(self) -> None:
        for element in self.available_elements:
            if element.selectable:
                element.selected = True

        self.refresh_table()
        self.on_selection_changed()

    def clear_all(self) -> None:
        for element in self.available_elements:
            element.selected = False

        self.refresh_table()
        self.on_selection_changed()
