from __future__ import annotations

"""
Purpose:
    Central theme color helpers.
"""


class ThemeManager:
    STATUS_TEXT_COLORS: dict[str, dict[str, str]] = {
        "dark": {
            "success": "#4ADE80",
            "warning": "#FACC15",
            "error": "#F87171",
            "normal": "#FFFFFF"
        },
        "light": {
            "success": "#15803D",
            "warning": "#B45309",
            "error": "#B91C1C",
            "normal": "#111827"
        }
    }

    def normalize_theme(self, theme: str) -> str:
        theme = str(theme).lower()
        return "light" if theme == "light" else "dark"

    def get_text_color(self, color_key: str, theme: str) -> str:
        normalized = self.normalize_theme(theme)
        return self.STATUS_TEXT_COLORS[normalized].get(color_key, self.STATUS_TEXT_COLORS[normalized]["normal"])


def get_card_color(self, settings: dict, theme: str) -> str:
    ui = dict(settings.get("ui", {}))
    normalized = self.normalize_theme(theme)
    if normalized == "dark":
        return str(ui.get("card_color_dark", "#2B2B2B"))
    return str(ui.get("card_color_light", "#F2F2F2"))

def get_card_border_color(self, settings: dict, theme: str) -> str:
    ui = dict(settings.get("ui", {}))
    normalized = self.normalize_theme(theme)
    if normalized == "dark":
        return str(ui.get("card_border_dark", "#555555"))
    return str(ui.get("card_border_light", "#D0D0D0"))

def get_card_border_width(self, settings: dict) -> int:
    return int(dict(settings.get("ui", {})).get("card_border_width", 1))
