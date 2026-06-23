from __future__ import annotations

"""
Purpose:
    Fixed-width mainframe export formatter.
"""

import math
from typing import Any


def clean(value: Any) -> str:
    if value is None:
        return ""

    if isinstance(value, float) and math.isnan(value):
        return ""

    return str(value)


def fixed(value: Any, length: int) -> str:
    return clean(value).ljust(length)[:length]


def build_record(source_row: dict[str, Any], mode: str) -> str:
    buffer = [" "] * 150

    def write(position: int, length: int, value: Any) -> None:
        text = fixed(value, length)
        for index in range(length):
            buffer[position + index] = text[index]

    write(0, 8, source_row.get("Element", ""))
    write(9, 8, source_row.get("Type", ""))
    write(18, 4, source_row.get("Project", ""))
    write(23, 20, source_row.get("Release", ""))
    write(46, 4, source_row.get("Subsys", ""))

    system_value = clean(source_row.get("System", ""))

    if mode.upper() == "PROD" and system_value.strip():
        system_value = system_value[:7] + "1"

    write(51, 8, system_value)

    env = "QUAL1"
    act_region = clean(source_row.get("Act Rgn", ""))

    if mode.upper() == "QUAL":
        if act_region.startswith("DV"):
            env = "DEVL1"
        elif act_region.startswith("LO"):
            env = "MAIN1"

    if mode.upper() == "PROD":
        env = "PROD1"

    write(60, 5, env)
    write(66, 8, source_row.get("Project", ""))

    application = clean(source_row.get("Application", ""))

    if mode.upper() == "PROD":
        application = application.replace("~", ".")

    application = application.replace(" ", ".") + ("." * 50)

    for index in range(75, 113):
        buffer[index] = application[index - 75]

    write(113, 2, "NN")

    return "".join(buffer)[:150]
