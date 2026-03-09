"""
main.py
-------
CLI entry point for Smart File Organizer.

Examples
--------
  # Organize a folder:
  python main.py --path ~/Downloads --organize

  # Find & move duplicates:
  python main.py --path ~/Downloads --remove-duplicates --dup-action move

  # Analyze for large files (threshold 50 MB):
  python main.py --path ~/Downloads --analyze --threshold 50

  # Run everything at once (dry-run):
  python main.py --path ~/Downloads --organize --remove-duplicates --analyze --dry-run
"""

import argparse
import sys
from pathlib import Path

from analyzer import FileAnalyzer
from duplicate_finder import DuplicateFinder
from organizer import FileOrganizer
from utils import get_logger

logger = get_logger()


# ──────────────────────────────────────────────
# CLI argument parser
# ──────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="smart-file-organizer",
        description="🗂️  Smart File Organizer — sort, deduplicate, and analyse your files.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    parser.add_argument(
        "--path", "-p",
        required=True,
        metavar="DIRECTORY",
        help="Target directory to process.",
    )

    # ── actions ──────────────────────────────
    parser.add_argument(
        "--organize", "-o",
        action="store_true",
        help="Organize files into typed sub-folders.",
    )
    parser.add_argument(
        "--remove-duplicates", "--dupes", "-d",
        action="store_true",
        dest="remove_duplicates",
        help="Scan for duplicate files.",
    )
    parser.add_argument(
        "--analyze", "-a",
        action="store_true",
        help="Run the large-file / stats analyser.",
    )

    # ── options ───────────────────────────────
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would happen without moving any files.",
    )
    parser.add_argument(
        "--recursive", "-r",
        action="store_true",
        help="Scan sub-directories recursively.",
    )
    parser.add_argument(
        "--dup-action",
        choices=["report", "move", "delete"],
        default="move",
        metavar="{report,move,delete}",
        help="How to handle duplicates: report (default), move, delete.",
    )
    parser.add_argument(
        "--threshold",
        type=int,
        default=100,
        metavar="MB",
        help="Large-file threshold in MB (default: 100).",
    )

    return parser


# ──────────────────────────────────────────────
# Run helpers
# ──────────────────────────────────────────────

def run_organize(args: argparse.Namespace) -> None:
    logger.info("═" * 50)
    logger.info("  Starting FILE ORGANIZER")
    logger.info("═" * 50)
    organizer = FileOrganizer(
        directory=args.path,
        dry_run=args.dry_run,
        recursive=args.recursive,
        logger=logger,
    )
    organizer.organize()


def run_duplicate_finder(args: argparse.Namespace) -> None:
    logger.info("═" * 50)
    logger.info("  Starting DUPLICATE FINDER")
    logger.info("═" * 50)
    action = "report" if args.dry_run else args.dup_action
    finder = DuplicateFinder(
        directory=args.path,
        action=action,
        recursive=args.recursive,
        logger=logger,
    )
    finder.find()


def run_analyzer(args: argparse.Namespace) -> None:
    logger.info("═" * 50)
    logger.info("  Starting FILE ANALYZER")
    logger.info("═" * 50)
    analyzer = FileAnalyzer(
        directory=args.path,
        threshold_mb=args.threshold,
        recursive=args.recursive,
        logger=logger,
    )
    analyzer.analyze()


# ──────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────

def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    target = Path(args.path).expanduser().resolve()
    if not target.exists():
        logger.error("Directory does not exist: %s", target)
        return 1
    if not target.is_dir():
        logger.error("Path is not a directory: %s", target)
        return 1

    # At least one action must be requested
    if not any([args.organize, args.remove_duplicates, args.analyze]):
        logger.warning("No action specified. Use --organize, --remove-duplicates, or --analyze.")
        parser.print_help()
        return 1

    args.path = str(target)

    if args.dry_run:
        logger.info("DRY-RUN mode: no files will be moved or deleted.")

    try:
        if args.organize:
            run_organize(args)
        if args.remove_duplicates:
            run_duplicate_finder(args)
        if args.analyze:
            run_analyzer(args)
    except (FileNotFoundError, NotADirectoryError, PermissionError) as exc:
        logger.error("Fatal: %s", exc)
        return 1

    logger.info("Done. ✓")
    return 0


if __name__ == "__main__":
    sys.exit(main())
