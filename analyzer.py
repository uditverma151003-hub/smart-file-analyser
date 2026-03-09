"""
analyzer.py
-----------
Analyzes a directory and generates reports on:
  • Large files (above a configurable size threshold)
  • Extension breakdown / statistics
  • Overall directory summary
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

from config import LARGE_FILE_THRESHOLD_BYTES, LARGE_FILE_THRESHOLD_MB
from utils import collect_files, format_size, get_category, get_logger


# ──────────────────────────────────────────────
# Result dataclass
# ──────────────────────────────────────────────

@dataclass
class AnalysisReport:
    """Output produced by FileAnalyzer.analyze()."""

    directory: Path = field(default=Path("."))
    total_files: int = 0
    total_size_bytes: int = 0
    large_files: list[dict] = field(default_factory=list)    # {"path", "size_bytes", "size_human"}
    extension_stats: dict[str, int] = field(default_factory=dict)  # ext → count
    category_stats: dict[str, dict] = field(default_factory=dict)  # cat → {"count", "size"}
    threshold_mb: int = LARGE_FILE_THRESHOLD_MB

    def summary(self) -> str:
        lines = [
            "─" * 56,
            "  Directory Analysis Report",
            "─" * 56,
            f"  Directory     : {self.directory}",
            f"  Total files   : {self.total_files}",
            f"  Total size    : {format_size(self.total_size_bytes)}",
            f"  Large files   : {len(self.large_files)}  (> {self.threshold_mb} MB)",
            "",
            "  Category breakdown:",
        ]

        for cat, stats in sorted(self.category_stats.items()):
            lines.append(
                f"    {cat:<15} {stats['count']:>4} file(s)   "
                f"{format_size(stats['size_bytes'])}"
            )

        if self.large_files:
            lines += ["", "  Large files:"]
            for lf in self.large_files:
                lines.append(f"    {lf['size_human']:>10}  {lf['path']}")

        lines.append("─" * 56)
        return "\n".join(lines)


# ──────────────────────────────────────────────
# Main class
# ──────────────────────────────────────────────

class FileAnalyzer:
    """
    Scans *directory* and produces an AnalysisReport.

    Parameters
    ----------
    directory : str | Path
        Root folder to analyze.
    threshold_mb : int
        Files larger than this (in MB) are listed as "large".
    recursive : bool
        Descend into sub-directories.
    """

    def __init__(
        self,
        directory: str | Path,
        threshold_mb: int = LARGE_FILE_THRESHOLD_MB,
        recursive: bool = True,
        logger: logging.Logger | None = None,
    ) -> None:
        self.directory = Path(directory).expanduser().resolve()
        self.threshold_bytes = threshold_mb * 1024 * 1024
        self.threshold_mb = threshold_mb
        self.recursive = recursive
        self.logger = logger or get_logger()

    # ── public ──────────────────────────────

    def analyze(self) -> AnalysisReport:
        """Run all analysis passes and return a populated AnalysisReport."""
        report = AnalysisReport(
            directory=self.directory,
            threshold_mb=self.threshold_mb,
        )

        files = collect_files(self.directory, recursive=self.recursive)
        report.total_files = len(files)
        self.logger.info("Analyzing %d file(s) in %s …", len(files), self.directory)

        for fp in files:
            try:
                size = fp.stat().st_size
            except OSError:
                continue

            report.total_size_bytes += size

            # Extension stats
            ext = fp.suffix.lower() or "(no ext)"
            report.extension_stats[ext] = report.extension_stats.get(ext, 0) + 1

            # Category stats
            cat = get_category(fp)
            if cat not in report.category_stats:
                report.category_stats[cat] = {"count": 0, "size_bytes": 0}
            report.category_stats[cat]["count"] += 1
            report.category_stats[cat]["size_bytes"] += size

            # Large file check
            if size > self.threshold_bytes:
                report.large_files.append(
                    {
                        "path": str(fp),
                        "size_bytes": size,
                        "size_human": format_size(size),
                        "name": fp.name,
                    }
                )
                self.logger.warning(
                    "LARGE FILE: %s  (%s)", fp.name, format_size(size)
                )

        # Sort large files by size descending
        report.large_files.sort(key=lambda x: x["size_bytes"], reverse=True)

        self.logger.info(report.summary())
        return report
