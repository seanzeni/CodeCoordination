from __future__ import annotations

"""
Purpose:
    Left-side effort tree.
"""

from typing import Callable

import customtkinter as ctk
from tkinter import ttk

from app.core.models import ReleaseEffort
from app.services.effort_service import EffortService


class EffortsPanel(ctk.CTkFrame):
    def __init__(
        self,
        parent: ctk.CTkFrame,
        effort_service: EffortService,
        on_selection_changed: Callable[[set[str]], None],
    ) -> None:
        super().__init__(parent, corner_radius=8)
        self.effort_service = effort_service
        self.on_selection_changed = on_selection_changed
        self._build_ui()

    def _build_ui(self) -> None:
        ctk.CTkLabel(self, text="Efforts", font=ctk.CTkFont(size=15, weight="bold")).pack(anchor="w", padx=8, pady=(8, 4))

        self.tree = ttk.Treeview(self, selectmode="extended")
        self.tree.pack(fill="both", expand=True, padx=8, pady=8)

        self.tree.tag_configure("missing_inventory", background="#665533", foreground="#ffffff")
        self.tree.tag_configure("unexpected_inventory", background="#665533", foreground="#ffffff")
        self.tree.tag_configure("no_inventory", foreground="#888888")
        self.tree.tag_configure("inventory_not_in_sql", background="#665533", foreground="#ffffff")

        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)

    def clear(self) -> None:
        self.tree.delete(*self.tree.get_children())

    def load_efforts(
        self,
        efforts: list[ReleaseEffort],
        mode: str,
        inventory_effort_ids: set[str],
        inventory_not_in_sql_ids: set[str]
    ) -> None:
        self.clear()
        grouped = self.effort_service.group_efforts_for_tree(efforts, mode)

        for date_text in sorted(grouped.keys()):
            date_node = self.tree.insert("", "end", text=date_text, open=True, tags=("date",))
            active_node = self.tree.insert(date_node, "end", text="Active", open=True, tags=("group", "active"))
            withdrawn_node = self.tree.insert(date_node, "end", text="Withdrawn", open=False, tags=("group", "withdrawn"))

            for effort in grouped.get(date_text, {}).get("Active", []):
                self._insert_effort(active_node, effort, inventory_effort_ids)

            for effort in grouped.get(date_text, {}).get("Withdrawn", []):
                self._insert_effort(withdrawn_node, effort, inventory_effort_ids)

        if inventory_not_in_sql_ids:
            extra_node = self.tree.insert("", "end", text="Inventory Not In SQL", open=True, tags=("inventory_not_in_sql_group",))
            for effort_id in sorted(inventory_not_in_sql_ids):
                self.tree.insert(extra_node, "end", text=effort_id, tags=("effort", effort_id, "inventory_not_in_sql"))

    def _insert_effort(self, parent: str, effort: ReleaseEffort, inventory_effort_ids: set[str]) -> None:
        effort_id = effort.effort_id.strip()

        if not effort_id:
            return

        has_inventory = effort_id in inventory_effort_ids
        label = self.effort_service.build_effort_label(effort, has_inventory)

        tags: tuple[str, ...] = ("effort", effort_id)

        if effort.no_inventory and not has_inventory:
            tags = ("effort", effort_id, "no_inventory", "not_filterable")
        elif effort.no_inventory and has_inventory:
            tags = ("effort", effort_id, "unexpected_inventory")
        elif not has_inventory:
            tags = ("effort", effort_id, "missing_inventory")

        self.tree.insert(parent, "end", text=label, tags=tags)

    def get_selected_effort_ids(self) -> set[str]:
        effort_ids: set[str] = set()

        for item in self.tree.selection():
            effort_ids.update(self._collect_effort_ids(item))

        return effort_ids

    def _collect_effort_ids(self, item: str) -> set[str]:
        tags = self.tree.item(item, "tags")

        if "not_filterable" in tags:
            return set()

        if "effort" in tags:
            ignored = {"effort", "missing_inventory", "unexpected_inventory", "no_inventory", "not_filterable", "inventory_not_in_sql"}
            return {tag for tag in tags if tag not in ignored}

        collected: set[str] = set()

        for child in self.tree.get_children(item):
            collected.update(self._collect_effort_ids(child))

        return collected

    def _on_tree_select(self, event: object | None = None) -> None:
        self.on_selection_changed(self.get_selected_effort_ids())
