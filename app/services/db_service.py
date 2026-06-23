from __future__ import annotations

"""
Purpose:
    SQL Server access layer.
"""

from typing import Any

import pyodbc

from app.core.models import ReleaseEffort


class DBService:
    def __init__(self, db_settings: dict[str, Any]) -> None:
        self.db_settings = db_settings
        self.conn_str = self._build_connection_string()

    def _build_connection_string(self) -> str:
        driver = str(self.db_settings.get("driver", "ODBC Driver 17 for SQL Server"))
        server = str(self.db_settings.get("server", ""))
        database = str(self.db_settings.get("database", ""))
        trusted = bool(self.db_settings.get("trusted_connection", True))

        parts = [
            f"DRIVER={{{driver}}}",
            f"SERVER={server}",
            f"DATABASE={database}",
        ]

        if trusted:
            parts.append("Trusted_Connection=yes")
        else:
            parts.append(f"UID={self.db_settings.get('username', '')}")
            parts.append(f"PWD={self.db_settings.get('password', '')}")

        return ";".join(parts) + ";"

    def get_connection(self) -> pyodbc.Connection:
        return pyodbc.connect(self.conn_str)

    def get_sequence_for_release(self, release: str) -> str | None:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT Sequence
                FROM Bundles
                WHERE LOWER(LTRIM(RTRIM(Id))) = LOWER(?)
                """,
                str(release).strip()
            )
            row = cursor.fetchone()

            if row and getattr(row, "Sequence", None):
                return str(getattr(row, "Sequence", "")).strip()

        return None

    def get_efforts(self, sequence: str) -> list[ReleaseEffort]:
        if not sequence:
            return []

        efforts: list[ReleaseEffort] = []

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT Id,
                       BundleQualMoveDate,
                       BundleProdMoveDate,
                       BundleExitDate,
                       NoInventory
                FROM Efforts
                WHERE CAST(BundleSequence AS VARCHAR(50)) = ?
                """,
                str(sequence)
            )

            for row in cursor.fetchall():
                efforts.append(
                    ReleaseEffort(
                        effort_id=str(getattr(row, "Id", "")).strip(),
                        qual_date=getattr(row, "BundleQualMoveDate", None),
                        prod_date=getattr(row, "BundleProdMoveDate", None),
                        exit_date=getattr(row, "BundleExitDate", None),
                        no_inventory=bool(getattr(row, "NoInventory", False)),
                    )
                )

        return efforts

    def find_release_for_effort(self, effort_id: str) -> str | None:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT TOP 1 b.Id AS ReleaseId
                FROM Efforts e
                INNER JOIN Bundles b
                    ON CAST(e.BundleSequence AS VARCHAR(50)) = CAST(b.Sequence AS VARCHAR(50))
                WHERE LOWER(LTRIM(RTRIM(e.Id))) = LOWER(?)
                """,
                str(effort_id).strip()
            )
            row = cursor.fetchone()

            if not row:
                return None

            release_id = str(getattr(row, "ReleaseId", "")).strip()
            return release_id or None
