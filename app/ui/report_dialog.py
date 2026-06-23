from __future__ import annotations

"""
Purpose:
    Report generation dialog.
"""

from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk

from app.core.app_context import AppContext
from app.core.app_state import AppState
from app.reports.report_utils import prepare_report_output_folder


class ReportDialog(ctk.CTkToplevel):
    def __init__(self, parent: ctk.CTk, context: AppContext, state: AppState) -> None:
        super().__init__(parent)

        self.context = context
        self.state = state

        self.title("Generate Reports")
        self.geometry("480x330")
        self.grab_set()

        self.report_var = tk.StringVar(value="")
        self.format_var = tk.StringVar(value="both")
        self.include_empty_var = tk.BooleanVar(
            value=bool(context.settings.get("reports", {}).get("include_empty_reports_default", False))
        )

        self._build_ui()

    def _build_ui(self) -> None:
        report_names = self.context.report_registry.get_report_names(self.context)

        if report_names:
            self.report_var.set(report_names[0])

        ctk.CTkLabel(self, text="Generate Reports", font=ctk.CTkFont(size=20, weight="bold")).pack(anchor="w", padx=20, pady=(20, 8))
        ctk.CTkLabel(self, text="Report").pack(anchor="w", padx=20)

        ctk.CTkOptionMenu(self, values=report_names, variable=self.report_var).pack(fill="x", padx=20, pady=(4, 12))

        ctk.CTkLabel(self, text="Format").pack(anchor="w", padx=20)
        ctk.CTkSegmentedButton(self, values=["csv", "pdf", "both"], variable=self.format_var).pack(fill="x", padx=20, pady=(4, 12))

        ctk.CTkCheckBox(self, text="Include empty reports", variable=self.include_empty_var).pack(anchor="w", padx=20, pady=(0, 12))

        ctk.CTkButton(self, text="Generate Selected Report", command=self.generate_selected).pack(fill="x", padx=20, pady=5)
        ctk.CTkButton(self, text="Generate All Reports", command=self.generate_all).pack(fill="x", padx=20, pady=5)
        ctk.CTkButton(self, text="Close", command=self.destroy).pack(fill="x", padx=20, pady=(12, 0))

    def _formats(self) -> list[str]:
        selected = self.format_var.get().lower()
        return ["csv", "pdf"] if selected == "both" else [selected]

    def _prepare_output_folder(self, generated_at: datetime) -> Path:
        return prepare_report_output_folder(
            base_dir=self.context.base_dir,
            release=self.state.release,
            generated_at=generated_at
        )

    def generate_selected(self) -> None:
        self._generate([self.report_var.get()])

    def generate_all(self) -> None:
        self._generate(self.context.report_registry.get_report_names(self.context))

    def _generate(self, report_names: list[str]) -> None:
        try:
            generated_at = datetime.now()
            output_folder = self._prepare_output_folder(generated_at)
            generated_paths: list[Path] = []

            for report_name in report_names:
                for output_format in self._formats():
                    result = self.context.report_registry.generate_report(
                        context=self.context,
                        state=self.state,
                        report_name=report_name,
                        output_format=output_format,
                        output_folder=output_folder,
                        include_empty=self.include_empty_var.get(),
                        generated_at=generated_at
                    )

                    if result is not None:
                        generated_paths.append(result)

            messagebox.showinfo("Reports Generated", f"Generated {len(generated_paths)} report file(s).")
            self.destroy()

        except Exception as exc:
            messagebox.showerror("Report Error", str(exc))
