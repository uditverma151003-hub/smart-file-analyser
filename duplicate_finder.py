"""
duplicate_finder.py
-------------------
Detects duplicate files using SHA-256 content hashing and
optionally removes or quarantines them.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from config import DUPLICATES_FOLDER
from utils import collect_files, compute_file_hash, format_size, get_logger, safe_move


# ──────────────────────────────────────────────
# Result dataclass
# ──────────────────────────────────────────────

@dataclass
class DuplicateReport:
    """Summary produced by DuplicateFinder.find()."""

    groups: list[list[Path]] = field(default_factory=list)   # each inner list = one duplicate group
    removed: list[Path] = field(default_factory=list)
    moved: list[Path] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def total_duplicate_files(self) -> int:
        """Number of redundant copies (i.e. all group members minus originals)."""
        return sum(len(g) - 1 for g in self.groups)

    def summary(self) -> str:
        lines = [
            "─" * 50,
            "  Duplicate-Finder Summary",
            "─" * 50,
            f"  Duplicate groups : {len(self.groups)}",
            f"  Redundant files  : {self.total_duplicate_files}",
            f"  Removed          : {len(self.removed)}",
            f"  Moved to folder  : {len(self.moved)}",
            f"  Errors           : {len(self.errors)}",
            "─" * 50,
        ]
        return "\n".join(lines)


# ──────────────────────────────────────────────
# Main class
# ──────────────────────────────────────────────

class DuplicateFinder:
    """
    Scans *directory* for duplicate files and optionally handles them.

    Parameters
    ----------
    directory : str | Path
        Root folder to scan.
    action : "report" | "move" | "delete"
        What to do with duplicates once found.
    recursive : bool
        Descend into sub-directories.
    """

    VALID_ACTIONS = ("report", "move", "delete")

    def __init__(
        self,
        directory: str | Path,
        action: str = "report",
        recursive: bool = True,
        logger: logging.Logger | None = None,
    ) -> None:
        self.directory = Path(directory).expanduser().resolve()
        if action not in self.VALID_ACTIONS:
            raise ValueError(f"action must be one of {self.VALID_ACTIONS}")
        self.action = action
        self.recursive = recursive
        self.logger = logger or get_logger()

    # ── public ──────────────────────────────

    def find(self) -> DuplicateReport:
        """
        Hash all files, group by identical hash, then apply the chosen action.
        """
        report = DuplicateReport()
        files = collect_files(self.directory, recursive=self.recursive)
        self.logger.info("Hashing %d file(s) …", len(files))

        hash_map: dict[str, list[Path]] = defaultdict(list)
        for fp in files:
            try:
                h = compute_file_hash(fp)
                hash_map[h].append(fp)
            except RuntimeError as exc:
                self.logger.warning(str(exc))
                report.errors.append(str(exc))

        # Collect groups that have more than one file
        for file_hash, paths in hash_map.items():
            if len(paths) > 1:
                report.groups.append(paths)
                self.logger.info(
                    "Duplicate group (%d files): %s",
                    len(paths),
                    ", ".join(p.name for p in paths),
                )

        self.logger.info(
            "Found %d duplicate group(s) (%d redundant file(s)).",
            len(report.groups),
            report.total_duplicate_files,
        )

        self._handle_duplicates(report)
        self.logger.info(report.summary())
        return report

    # ── private ─────────────────────────────

    def _handle_duplicates(self, report: DuplicateReport) -> None:
        """Apply the chosen action to each duplicate group."""
        if self.action == "report":
            return  # nothing to do — caller reads the report

        for group in report.groups:
            # Keep the first file (oldest insertion order), act on the rest
            originals, copies = group[:1], group[1:]
            for dup in copies:
                if self.action == "delete":
                    self._delete(dup, report)
                elif self.action == "move":
                    self._move_to_duplicates(dup, report)

    def _delete(self, path: Path, report: DuplicateReport) -> None:
        try:
            path.unlink()
            report.removed.append(path)
            self.logger.info("DELETED duplicate: %s", path)
        except OSError as exc:
            msg = f"Cannot delete {path}: {exc}"
            self.logger.error(msg)
            report.errors.append(msg)

    def _move_to_duplicates(self, path: Path, report: DuplicateReport) -> None:
        dup_dir = self.directory / DUPLICATES_FOLDER
        destination = safe_move(path, dup_dir, self.logger)
        if destination:
            report.moved.append(destination)
        else:
            report.errors.append(f"Cannot move {path}")
