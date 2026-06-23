from __future__ import annotations

"""
Purpose:
    Input validation helpers.
"""


class ValidationError(Exception):
    pass


class ExcelValidationError(ValidationError):
    pass


class SettingsValidationError(ValidationError):
    pass


def validate_required_columns(
    actual_columns: list[str],
    required_columns: list[str]
) -> None:
    actual = {str(column).strip() for column in actual_columns}
    required = {str(column).strip() for column in required_columns}
    missing = sorted(required - actual)

    if missing:
        raise ExcelValidationError(
            "Missing required Excel columns: " + ", ".join(missing)
        )


def validate_required_settings(
    settings: dict[str, object],
    required_sections: set[str]
) -> None:
    missing = [
        section
        for section in required_sections
        if section not in settings
    ]

    if missing:
        raise SettingsValidationError(
            "Missing settings section(s): " + ", ".join(sorted(missing))
        )


def validate_thread_count(
    thread_count: int,
    min_threads: int,
    max_threads: int
) -> int:
    if thread_count < min_threads:
        return min_threads

    if thread_count > max_threads:
        return max_threads

    return thread_count
