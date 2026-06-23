from __future__ import annotations

"""
Purpose:
    Statistics cards.
"""

from typing import Any

import customtkinter as ctk

from app.ui.theme_manager import ThemeManager


class StatsPanel(ctk.CTkFrame):
    CARD_NAMES = ["Efforts", "Available Elements", "Selected Elements", "Issues", "Estimated Time"]

    def __init__(self, parent: ctk.CTk, theme_manager: ThemeManager, theme: str) -> None:
        super().__init__(parent, corner_radius=10)
        self.theme_manager = theme_manager
        self.theme = theme
        self.value_labels: dict[str, ctk.CTkLabel] = {}
        self.cards: list[ctk.CTkFrame] = []
        self.settings = getattr(getattr(parent, "context", None), "settings", {})
        self._build_ui()

    def _build_ui(self) -> None:
        for index, name in enumerate(self.CARD_NAMES):
            self.grid_columnconfigure(index, weight=1)
            card = ctk.CTkFrame(
                self,
                corner_radius=8,
                fg_color=self.theme_manager.get_card_color(self.settings, self.theme),
                border_color=self.theme_manager.get_card_border_color(self.settings, self.theme),
                border_width=self.theme_manager.get_card_border_width(self.settings),
            )
            self.cards.append(card)
            card.grid(row=0, column=index, padx=6, pady=8, sticky="ew")

            ctk.CTkLabel(card, text=name, font=ctk.CTkFont(size=11)).pack(pady=(8, 0))

            label = ctk.CTkLabel(card, text="0", font=ctk.CTkFont(size=18, weight="bold"))
            label.pack(pady=(2, 8))
            self.value_labels[name] = label

    def set_theme(self, theme: str) -> None:
        self.theme = theme
        for card in self.cards:
            card.configure(
                fg_color=self.theme_manager.get_card_color(self.settings, self.theme),
                border_color=self.theme_manager.get_card_border_color(self.settings, self.theme),
                border_width=self.theme_manager.get_card_border_width(self.settings),
            )

    def update_statistics(self, statistics: dict[str, Any]) -> None:
        self.value_labels["Efforts"].configure(text=str(statistics.get("efforts", 0)))
        self.value_labels["Available Elements"].configure(text=str(statistics.get("available_elements", 0)))
        self.value_labels["Selected Elements"].configure(text=str(statistics.get("selected_elements", 0)))
        self.value_labels["Estimated Time"].configure(text=str(statistics.get("estimated_time", "00:00")))

        issues = int(statistics.get("issues", 0))
        color_key = "success" if issues == 0 else "warning" if issues <= 10 else "error"

        self.value_labels["Issues"].configure(
            text=str(issues),
            text_color=self.theme_manager.get_text_color(color_key, self.theme)
        )
