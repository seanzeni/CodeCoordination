from __future__ import annotations

"""
Purpose:
    Load and query current mainframe/NDVR location records.
"""

from collections import defaultdict
from pathlib import Path

from app.core.models import MainframeLocationRecord


class MainframeLocationService:
    FIELD_WIDTHS: list[tuple[str, int]] = [
        ("element", 8),
        ("type", 8),
        ("subsystem", 8),
        ("system", 4),
        ("env", 5),
        ("date_generated", 10),
        ("time_generated", 11),
        ("version", 5),
        ("user", 8),
        ("ccid", 7),
        ("comments", 40),
    ]

    ENV_LEVELS: dict[str, int] = {
        "MAIN1": 1,
        "DEVL1": 1,
        "QUAL1": 2,
        "PROD1": 3,
        "FIXP1": 4,
    }

    FIX_ENV = "FIXP1"

    def __init__(self) -> None:
        self.records: list[MainframeLocationRecord] = []
        self.by_element_type: dict[tuple[str, str], list[MainframeLocationRecord]] = defaultdict(list)
        self.by_element: dict[str, list[MainframeLocationRecord]] = defaultdict(list)

    def load_file(self, file_path: str | Path) -> MainframeLocationService:
        path = Path(file_path)

        self.records.clear()
        self.by_element_type.clear()
        self.by_element.clear()

        with path.open("r", encoding="cp1252", errors="replace") as file:
            for line_number, line in enumerate(file, start=1):
                if not line.strip():
                    continue

                record = self._parse_line(line.rstrip("\n"), line_number)
                self.records.append(record)
                self.by_element_type[record.key].append(record)
                self.by_element[record.element_key].append(record)

        return self

    def _parse_line(self, line: str, line_number: int) -> MainframeLocationRecord:
        values: dict[str, str] = {}
        position = 0

        for field_name, width in self.FIELD_WIDTHS:
            values[field_name] = line[position:position + width].strip()
            position += width + 1

        major_version, level = self._parse_version(values.get("version", ""), line_number)

        return MainframeLocationRecord(
            element=values.get("element", ""),
            type=values.get("type", ""),
            subsystem=values.get("subsystem", ""),
            system=values.get("system", ""),
            env=values.get("env", ""),
            date_generated=values.get("date_generated", ""),
            time_generated=values.get("time_generated", ""),
            version=values.get("version", ""),
            major_version=major_version,
            level=level,
            user=values.get("user", ""),
            ccid=values.get("ccid", ""),
            comments=values.get("comments", ""),
        )

    def _parse_version(self, value: str, line_number: int) -> tuple[int, int]:
        clean_value = value.strip()

        if "." not in clean_value:
            raise ValueError(f"Invalid version on line {line_number}: {clean_value!r}")

        major, level = clean_value.split(".", maxsplit=1)

        if not major.isdigit() or not level.isdigit():
            raise ValueError(f"Invalid version on line {line_number}: {clean_value!r}")

        return int(major), int(level)

    def find(self, element: str, type_: str) -> list[MainframeLocationRecord]:
        return self.by_element_type.get((str(element).upper(), str(type_).upper()), [])

    def find_by_element(self, element: str) -> list[MainframeLocationRecord]:
        return self.by_element.get(str(element).upper(), [])

    def exists_in_env(self, element: str, type_: str, env: str) -> bool:
        wanted_env = str(env).strip().upper()
        return any(record.env.upper() == wanted_env for record in self.find(element, type_))

    def exists_in_fixp1(self, element: str, type_: str) -> bool:
        return self.exists_in_env(element, type_, self.FIX_ENV)
