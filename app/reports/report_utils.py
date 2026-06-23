from __future__ import annotations

"""
Purpose:
    Shared report file/folder helpers.
"""

from datetime import datetime
from pathlib import Path
import re
import shutil


def safe_name(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", str(value or "").strip())
    cleaned = re.sub(r"_+", "_", cleaned)
    return cleaned.strip("_") or "UNKNOWN"


def build_report_filename(
    release: str,
    report_name: str,
    extension: str,
    generated_at: datetime | None = None
) -> str:
    generated_at = generated_at or datetime.now()
    timestamp = generated_at.strftime("%Y%m%d-%H%M%S")
    return f"{safe_name(release)}-{safe_name(report_name)}-{timestamp}.{extension.lstrip('.')}"


def build_release_report_folder(
    base_dir: str | Path,
    release: str,
    generated_at: datetime | None = None
) -> Path:
    generated_at = generated_at or datetime.now()
    folder = Path(base_dir) / safe_name(release) / generated_at.strftime("%Y-%m-%d")
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def move_existing_reports_to_history(report_folder: str | Path) -> Path:
    folder = Path(report_folder)
    history = folder / "History"
    history.mkdir(parents=True, exist_ok=True)

    for item in folder.iterdir():
        if item.name == "History" or not item.is_file():
            continue

        target = history / item.name

        if target.exists():
            target = history / f"{item.stem}_{datetime.now().strftime('%H%M%S')}{item.suffix}"

        try:
            shutil.move(str(item), str(target))
        except PermissionError:
            continue

    return history


def prepare_report_output_folder(
    base_dir: str | Path,
    release: str,
    generated_at: datetime | None = None
) -> Path:
    folder = build_release_report_folder(base_dir, release, generated_at)
    move_existing_reports_to_history(folder)
    return folder


def build_report_output_path(
    report_folder: str | Path,
    release: str,
    report_name: str,
    extension: str,
    generated_at: datetime | None = None
) -> Path:
    return Path(report_folder) / build_report_filename(release, report_name, extension, generated_at)
