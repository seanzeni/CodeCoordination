from __future__ import annotations

"""
Purpose:
    Package classification rules.
"""


def is_archive_package(package: object) -> bool:
    return "ARCH" in str(package or "").strip().upper()
