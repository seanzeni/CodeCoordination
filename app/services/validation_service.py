from __future__ import annotations

"""
Purpose:
    Apply validation statuses and selection rules.
"""

from collections import defaultdict
from typing import Any

from app.core.models import (
    ArchiveStatus,
    Element,
    FixStatus,
    InventoryIssue,
    InventoryStatus,
    LocationStatus,
    MovementStatus,
    ReleaseEffort,
    ScheduleStatus,
)
from app.core.status_messages import ReasonBuilder
from app.services.mainframe_location_service import MainframeLocationService
from app.services.status_marker_service import StatusMarkerService


class ValidationService:
    def __init__(self, settings: dict[str, Any]) -> None:
        self.settings = settings
        self.selection_rules = dict(settings.get("selection_rules", {}))
        self.status_marker_service = StatusMarkerService(settings)

    def validate_elements(
        self,
        elements: list[Element],
        all_release_elements: list[Element],
        release_efforts: list[ReleaseEffort],
        effort_release_lookup: dict[str, str],
        location_service: MainframeLocationService | None,
        mode: str,
        release: str,
        selected_effort_ids: set[str] | None = None,
    ) -> tuple[list[Element], list[InventoryIssue]]:
        selected_effort_ids = selected_effort_ids or {element.project for element in elements if element.project}
        selected_release_efforts = [
            effort for effort in release_efforts if effort.effort_id.strip() in selected_effort_ids
        ]

        self.apply_movement_status(elements, location_service, mode)
        self.apply_overlap_duplicate_status(elements)
        self.apply_schedule_status(elements, selected_release_efforts, effort_release_lookup, release)
        self.apply_location_status(elements, location_service, mode)
        self.apply_archive_status(elements, location_service, mode)
        self.apply_fixp1_status(elements, location_service, mode)
        self.apply_selection_rules(elements)

        issues = self.build_inventory_issues(release, all_release_elements, selected_release_efforts)
        return elements, issues

    def add_reason(self, element: Element, reason: str) -> None:
        if reason and reason not in element.reasons:
            element.reasons.append(reason)

    def apply_overlap_duplicate_status(self, elements: list[Element]) -> None:
        grouped: dict[tuple[str, str], list[Element]] = defaultdict(list)
        for element in elements:
            if element.movement_status != MovementStatus.DO_NOT_MOVE:
                grouped[element.key].append(element)

        for group in grouped.values():
            projects = {element.project for element in group}
            if len(projects) > 1:
                for element in group:
                    element.inventory_status = InventoryStatus.OVERLAP
                    self.add_reason(
                        element,
                        ReasonBuilder.overlap(
                            element.element,
                            element.type,
                            element.project,
                            sorted(project for project in projects if project != element.project),
                        ),
                    )
                continue

            if len(group) > 1:
                for element in group:
                    element.inventory_status = InventoryStatus.DUPLICATE
                    self.add_reason(element, ReasonBuilder.duplicate(element.element, element.type, element.project))

    def apply_schedule_status(
        self,
        elements: list[Element],
        release_efforts: list[ReleaseEffort],
        effort_release_lookup: dict[str, str],
        release: str,
    ) -> None:
        release_effort_ids = {effort.effort_id.strip() for effort in release_efforts if effort.effort_id.strip()}
        no_inventory_effort_ids = {
            effort.effort_id.strip()
            for effort in release_efforts
            if effort.no_inventory and effort.effort_id.strip()
        }

        for element in elements:
            if element.movement_status == MovementStatus.DO_NOT_MOVE:
                continue

            effort_id = element.project.strip()
            sql_release = effort_release_lookup.get(effort_id)

            if sql_release and sql_release.upper() != element.release.upper():
                element.schedule_status = ScheduleStatus.EFFORT_RELEASE_MISMATCH
                self.add_reason(element, ReasonBuilder.effort_release_mismatch(element.project, element.release, sql_release))
                continue

            if effort_id in no_inventory_effort_ids:
                element.schedule_status = ScheduleStatus.INVENTORY_WHEN_SQL_NO_INVENTORY
                self.add_reason(element, ReasonBuilder.inventory_when_sql_no_inventory(element.project, release))
                continue

            if effort_id not in release_effort_ids:
                element.schedule_status = ScheduleStatus.INVENTORY_NOT_IN_RELEASE
                self.add_reason(element, ReasonBuilder.inventory_not_in_release(element.project, release))

    def apply_location_status(
        self,
        elements: list[Element],
        location_service: MainframeLocationService | None,
        mode: str,
    ) -> None:
        if location_service is None:
            return

        for element in elements:
            if element.movement_status == MovementStatus.DO_NOT_MOVE:
                continue

            expected_env = self.get_source_env_for_move(mode, element)
            expected_system = self.get_expected_system_for_move(mode, element)
            expected_subsystem = str(element.source_row.get("Subsys", "")).strip().upper()

            if location_service.exists_in_location(
                element=element.element,
                type_=element.type,
                env=expected_env,
                system=expected_system,
                subsystem=expected_subsystem,
            ):
                element.location_status = LocationStatus.FOUND
                continue

            expected_level = self.get_env_level(expected_env)
            found_records = [
                record
                for record in location_service.find(element.element, element.type)
                if self.get_env_level(record.env) < expected_level
            ]
            found_locations = [f"{record.env} / {record.system} / {record.subsystem}" for record in found_records]

            element.location_status = LocationStatus.NOT_FOUND
            self.add_reason(
                element,
                ReasonBuilder.missing_ndvr(
                    element=element.element,
                    type_=element.type,
                    expected_env=expected_env,
                    expected_system=expected_system,
                    expected_subsystem=expected_subsystem,
                    found_locations=found_locations,
                ),
            )

    def apply_archive_status(
        self,
        elements: list[Element],
        location_service: MainframeLocationService | None,
        mode: str,
    ) -> None:
        if mode.upper() != "PROD" or location_service is None:
            return

        archive_pairs: list[list[str]] = list(self.settings.get("type_archive_pairs", []))
        inventory_lookup = {element.key for element in elements}

        for element in elements:
            if element.movement_status == MovementStatus.DO_NOT_MOVE:
                continue

            element_name = element.element.strip().upper()
            element_type = element.type.strip().upper()
            opposite_type = self.get_opposite_type(element_type, archive_pairs)
            program_type = self.get_program_type_for_archive(element_type, archive_pairs)

            # Moving a program while opposite/archive version already exists in PROD.
            if opposite_type and location_service.exists_in_env(element_name, opposite_type, "PROD1"):
                if (element_name, opposite_type) not in inventory_lookup:
                    element.archive_status = ArchiveStatus.POTENTIAL_MISSING_ARCHIVE
                    self.add_reason(
                        element,
                        ReasonBuilder.potential_missing_archive(
                            element=element.element,
                            moving_type=element.type,
                            opposite_type=opposite_type,
                            env="PROD1",
                        ),
                    )

            # Moving an archive requires a selected replacement program.
            # No selected replacement = potential warning.
            # Replacement found in QUAL1 but not selected = highly likely error.
            if program_type is not None and (element_name, program_type) not in inventory_lookup:
                if location_service.exists_in_env(element_name, program_type, "QUAL1"):
                    element.archive_status = ArchiveStatus.HIGHLY_LIKELY_MISSING_PROGRAM_MOVE
                    self.add_reason(
                        element,
                        ReasonBuilder.highly_likely_missing_program_move(
                            element=element.element,
                            archive_type=element.type,
                            replacement_type=program_type,
                            env="QUAL1",
                        ),
                    )
                else:
                    element.archive_status = ArchiveStatus.POTENTIAL_ARCHIVE_WITHOUT_REPLACEMENT
                    self.add_reason(
                        element,
                        ReasonBuilder.archive_without_replacement(
                            element=element.element,
                            archive_type=element.type,
                            replacement_type=program_type,
                        ),
                    )

    def apply_fixp1_status(
        self,
        elements: list[Element],
        location_service: MainframeLocationService | None,
        mode: str,
    ) -> None:
        if mode.upper() != "PROD" or location_service is None:
            return

        for element in elements:
            if element.movement_status == MovementStatus.DO_NOT_MOVE:
                continue
            if location_service.exists_in_fixp1(element.element, element.type):
                element.fix_status = FixStatus.EXISTS_IN_FIXP1
                self.add_reason(element, ReasonBuilder.exists_in_fixp1(element.element, element.type))

    def apply_movement_status(
        self,
        elements: list[Element],
        location_service: MainframeLocationService | None,
        mode: str,
    ) -> None:
        target_env = "PROD1" if mode.upper() == "PROD" else "QUAL1"

        for element in elements:
            do_not_move_marker = self.status_marker_service.get_do_not_move_marker(element)
            if do_not_move_marker:
                element.movement_status = MovementStatus.DO_NOT_MOVE
                element.reasons.clear()
                self.add_reason(element, ReasonBuilder.do_not_move(element.element, element.type, do_not_move_marker))
                continue

            target_marker = self.status_marker_service.get_already_in_target_marker(element, mode)
            if not target_marker:
                continue

            exists_in_target = False
            if location_service is not None:
                exists_in_target = location_service.exists_in_env(element.element, element.type, target_env)

            if exists_in_target:
                element.movement_status = MovementStatus.ALREADY_IN_TARGET_ENV
                self.add_reason(element, ReasonBuilder.already_in_target_env(element.element, element.type, target_env, target_marker))
            else:
                element.movement_status = MovementStatus.MARKED_ALREADY_THERE_BUT_MISSING
                self.add_reason(element, ReasonBuilder.marked_already_there_but_missing(element.element, element.type, target_env, target_marker))

    def build_inventory_issues(
        self,
        release: str,
        all_release_elements: list[Element],
        release_efforts: list[ReleaseEffort],
    ) -> list[InventoryIssue]:
        inventory_effort_ids = {element.project.strip() for element in all_release_elements if element.project.strip()}
        issues: list[InventoryIssue] = []
        for effort in release_efforts:
            effort_id = effort.effort_id.strip()
            if not effort_id or effort.no_inventory:
                continue
            if effort_id not in inventory_effort_ids:
                issues.append(
                    InventoryIssue(
                        release=release,
                        effort_id=effort_id,
                        issue_type=ScheduleStatus.SQL_EXPECTED_INVENTORY_MISSING,
                        reason=ReasonBuilder.sql_expected_inventory_missing(effort_id, release),
                        expected_release=release,
                        inventory_release="",
                    )
                )
        return issues

    def apply_selection_rules(self, elements: list[Element]) -> None:
        for element in elements:
            element.selected = True
            element.selectable = True

            if element.inventory_status == InventoryStatus.OVERLAP:
                element.selected = False
                element.selectable = bool(self.selection_rules.get("overlap_selectable", False))
            if element.inventory_status == InventoryStatus.DUPLICATE:
                element.selected = False
                element.selectable = bool(self.selection_rules.get("duplicate_selectable", False))
            if element.location_status == LocationStatus.NOT_FOUND:
                element.selected = False
                element.selectable = bool(self.selection_rules.get("missing_ndvr_selectable", False))
            if element.schedule_status == ScheduleStatus.INVENTORY_NOT_IN_RELEASE:
                element.selected = False
                element.selectable = bool(self.selection_rules.get("inventory_not_in_release_selectable", True))
            if element.schedule_status == ScheduleStatus.INVENTORY_WHEN_SQL_NO_INVENTORY:
                element.selected = False
                element.selectable = bool(self.selection_rules.get("inventory_when_sql_no_inventory_selectable", True))
            if element.schedule_status == ScheduleStatus.EFFORT_RELEASE_MISMATCH:
                element.selected = False
                element.selectable = bool(self.selection_rules.get("effort_release_mismatch_selectable", True))
            if element.archive_status == ArchiveStatus.POTENTIAL_MISSING_ARCHIVE:
                element.selected = False
                element.selectable = bool(self.selection_rules.get("potential_missing_archive_selectable", False))
            if element.archive_status == ArchiveStatus.POTENTIAL_MISSING_PROGRAM_MOVE:
                element.selected = False
                element.selectable = bool(self.selection_rules.get("potential_missing_program_move_selectable", True))
            if element.archive_status == ArchiveStatus.POTENTIAL_ARCHIVE_WITHOUT_REPLACEMENT:
                element.selected = False
                element.selectable = bool(self.selection_rules.get("potential_archive_without_replacement_selectable", True))
            if element.archive_status == ArchiveStatus.HIGHLY_LIKELY_MISSING_PROGRAM_MOVE:
                element.selected = False
                element.selectable = bool(self.selection_rules.get("highly_likely_missing_program_move_selectable", False))
            if element.movement_status == MovementStatus.DO_NOT_MOVE:
                element.selected = False
                element.selectable = bool(self.selection_rules.get("do_not_move_selectable", False))
            if element.movement_status == MovementStatus.ALREADY_IN_TARGET_ENV:
                element.selected = False
                element.selectable = bool(self.selection_rules.get("already_in_environment_selectable", False))
            if element.movement_status == MovementStatus.MARKED_ALREADY_THERE_BUT_MISSING:
                element.selected = False
                element.selectable = bool(self.selection_rules.get("marked_already_there_missing_selectable", True))

    def get_env_level(self, env: str) -> int:
        return {"MAIN1": 1, "DEVL1": 1, "QUAL1": 2, "PROD1": 3, "FIXP1": 4}.get(str(env).strip().upper(), 0)

    def get_source_env_for_move(self, mode: str, element: Element) -> str:
        if mode.upper() == "PROD":
            if self.get_program_type_for_archive(element.type, self.settings.get("type_archive_pairs", [])) is not None:
                return "PROD1"
            return "QUAL1"

        act_region = str(element.source_row.get("Act Rgn", "")).strip().upper()
        if act_region.startswith("DV"):
            return "DEVL1"
        if act_region.startswith("LO"):
            return "MAIN1"
        return "QUAL1"

    def get_expected_system_for_move(self, mode: str, element: Element) -> str:
        system_value = str(element.source_row.get("System", "")).strip().upper()
        if mode.upper() == "PROD" and system_value:
            return system_value[:7] + "1"
        return system_value

    def get_opposite_type(self, element_type: str, archive_pairs: list[list[str]]) -> str | None:
        clean_type = element_type.strip().upper()
        for pair in archive_pairs:
            if len(pair) != 2:
                continue
            left_type = str(pair[0]).strip().upper()
            right_type = str(pair[1]).strip().upper()
            if clean_type == left_type:
                return right_type
            if clean_type == right_type:
                return left_type
        return None

    def get_program_type_for_archive(self, archive_type: str, archive_pairs: list[list[str]]) -> str | None:
        clean_type = archive_type.strip().upper()
        for pair in archive_pairs:
            if len(pair) != 2:
                continue
            archive_side = str(pair[0]).strip().upper()
            program_side = str(pair[1]).strip().upper()
            if clean_type == archive_side:
                return program_side
        return None
