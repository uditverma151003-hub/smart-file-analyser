"""
organizer.py
------------
Core file-organization logic.

Usage (programmatic):
    from organizer import FileOrganizer
    org = FileOrganizer("/path/to/folder")
    report = org.organize()
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

from utils import collect_files, get_category, get_logger, safe_move


# ──────────────────────────────────────────────
# Result dataclass
# ──────────────────────────────────────────────

@dataclass
class OrganizeReport:
    """Holds a summary of every action taken during an organize run."""

    moved: list[dict] = field(default_factory=list)        # {"src", "dst", "category"}
    skipped: list[Path] = field(default_factory=list)      # files left in place
    errors: list[str] = field(default_factory=list)        # error messages
    category_counts: dict[str, int] = field(default_factory=dict)

    def add_moved(self, src: Path, dst: Path, category: str) -> None:
        self.moved.append({"src": str(src), "dst": str(dst), "category": category})
        self.category_counts[category] = self.category_counts.get(category, 0) + 1

    @property
    def total_moved(self) -> int:
        return len(self.moved)

    def summary(self) -> str:
        lines = [
            "─" * 50,
            f"  Organize Summary",
            "─" * 50,
            f"  Files moved   : {self.total_moved}",
            f"  Files skipped : {len(self.skipped)}",
            f"  Errors        : {len(self.errors)}",
            "",
            "  By category:",
        ]
        for cat, count in sorted(self.category_counts.items()):
            lines.append(f"    {cat:<15} {count} file(s)")
        lines.append("─" * 50)
        return "\n".join(lines)


# ──────────────────────────────────────────────
# Main class
# ──────────────────────────────────────────────

class FileOrganizer:
    """
    Scans a target directory and moves each file into a typed sub-folder.

    Parameters
    ----------
    directory : str | Path
        The folder to organize.
    dry_run : bool
        If True, log what *would* happen but don't move any files.
    recursive : bool
        Descend into sub-directories when scanning.
    """

    def __init__(
        self,
        directory: str | Path,
        dry_run: bool = False,
        recursive: bool = False,
        logger: logging.Logger | None = None,
    ) -> None:
        self.directory = Path(directory).expanduser().resolve()
        self.dry_run = dry_run
        self.recursive = recursive
        self.logger = logger or get_logger()

    # ── public ──────────────────────────────

    def organize(self) -> OrganizeReport:
        """
        Entry point: scan, categorize, move.
        Returns an OrganizeReport with full details.
        """
        report = OrganizeReport()
        self._validate_directory()

        files = collect_files(self.directory, recursive=self.recursive)
        self.logger.info("Found %d file(s) in %s", len(files), self.directory)

        for file_path in files:
            self._process_file(file_path, report)

        self.logger.info(report.summary())
        return report

    # ── private ─────────────────────────────

    def _validate_directory(self) -> None:
        if not self.directory.exists():
            raise FileNotFoundError(f"Directory not found: {self.directory}")
        if not self.directory.is_dir():
            raise NotADirectoryError(f"Path is not a directory: {self.directory}")

    def _process_file(self, file_path: Path, report: OrganizeReport) -> None:
        """Determine a file's category and move it to the correct sub-folder."""
        # Skip files already inside a category sub-folder
        if file_path.parent != self.directory:
            report.skipped.append(file_path)
            return

        category = get_category(file_path)
        target_dir = self.directory / category

        if self.dry_run:
            self.logger.info(
                "DRY-RUN  %s  →  %s/%s", file_path.name, category, file_path.name
            )
            report.add_moved(file_path, target_dir / file_path.name, category)
            return

        destination = safe_move(file_path, target_dir, self.logger)
        if destination:
            report.add_moved(file_path, destination, category)
        else:
            report.errors.append(f"Failed to move: {file_path}")
