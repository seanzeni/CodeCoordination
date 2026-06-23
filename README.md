# Mainframe Export Tool - V2 Final Bundle

This bundle is intended to be loaded into GitHub as the current reference version.

## Included updates

- Light/Dark only; System theme removed.
- Runtime save-on-exit for latest release, mode, theme, and thread count.
- File paths save only when `files.remember_last_used_files` is enabled.
- Dark-mode stats cards have visible borders/outlines.
- `DO_NOT_MOVE` is informational and skipped by duplicate/location/archive validations.
- Location validation checks source environment, system, and subsystem.
- PROD non-archive source checks `QUAL1`.
- PROD archive source checks `PROD1`.
- PROD system final character is changed to `1`.
- Missing NDVR messages include expected location and only lower-environment found locations.
- Inventory issue calculations are scoped to selected efforts.
- Archive validation now distinguishes:
  - `POTENTIAL_ARCHIVE_WITHOUT_REPLACEMENT` = warning when archive selected but replacement not selected.
  - `HIGHLY_LIKELY_MISSING_PROGRAM_MOVE` = error when archive selected, replacement not selected, and replacement is found in QUAL1.

## CLI next iteration

Planned command shape:

```bash
python -m app.cli export   --settings settings.json   --release REL123   --mode PROD   --release-date 2026-06-23   --exclude-efforts ABC123,DEF456   --generate-export   --generate-reports all
```

## Run

```bash
pip install -r requirements.txt
python main.py
```

## Test

```bash
pytest
```

---

## Previous README

