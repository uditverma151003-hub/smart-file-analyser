"""
utils.py
--------
Shared utility helpers used across the project.
"""

import hashlib
import logging
import sys
from pathlib import Path

from config import (
    FILE_CATEGORIES,
    IGNORED_NAMES,
    IGNORED_PREFIXES,
    LOG_DATE_FORMAT,
    LOG_DIR,
    LOG_FILE,
    LOG_FORMAT,
    OTHERS_FOLDER,
)


# ──────────────────────────────────────────────
# Logging setup
# ──────────────────────────────────────────────

def get_logger(name: str = "smart_file_organizer") -> logging.Logger:
    """
    Build and return a named logger that writes to both a rotating
    log file and the console.
    """
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(name)
    if logger.handlers:          # avoid duplicate handlers on re-import
        return logger

    logger.setLevel(logging.DEBUG)

    formatter = logging.Formatter(fmt=LOG_FORMAT, datefmt=LOG_DATE_FORMAT)

    # ── file handler ──
    fh = logging.FileHandler(LOG_DIR / LOG_FILE, encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(formatter)

    # ── console handler ──
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.INFO)
    ch.setFormatter(formatter)

    logger.addHandler(fh)
    logger.addHandler(ch)
    return logger


# ──────────────────────────────────────────────
# File helpers
# ──────────────────────────────────────────────

def is_hidden_or_system(path: Path) -> bool:
    """Return True if the file should be ignored (hidden / system file)."""
    name = path.name
    if name in IGNORED_NAMES:
        return True
    for prefix in IGNORED_PREFIXES:
        if name.startswith(prefix):
            return True
    return False


def get_category(file_path: Path) -> str:
    """
    Return the category name for a given file based on its extension.
    Falls back to OTHERS_FOLDER if no mapping is found.
    """
    ext = file_path.suffix.lower()
    for category, extensions in FILE_CATEGORIES.items():
        if ext in extensions:
            return category
    return OTHERS_FOLDER


def compute_file_hash(file_path: Path, chunk_size: int = 65_536) -> str:
    """
    Compute the SHA-256 hash of a file, reading in chunks to avoid
    loading large files into memory all at once.
    """
    sha256 = hashlib.sha256()
    try:
        with open(file_path, "rb") as f:
            while chunk := f.read(chunk_size):
                sha256.update(chunk)
    except (OSError, PermissionError) as exc:
        raise RuntimeError(f"Cannot hash {file_path}: {exc}") from exc
    return sha256.hexdigest()


def format_size(size_bytes: int) -> str:
    """Human-readable file size (B → KB → MB → GB)."""
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} PB"


def safe_move(src: Path, dst_dir: Path, logger: logging.Logger) -> Path | None:
    """
    Move *src* into *dst_dir*, renaming automatically if a file with the
    same name already exists (adds _1, _2, … suffix).

    Returns the final destination path, or None on failure.
    """
    import shutil

    dst_dir.mkdir(parents=True, exist_ok=True)
    destination = dst_dir / src.name

    # Handle name collision
    counter = 1
    while destination.exists():
        stem = src.stem
        suffix = src.suffix
        destination = dst_dir / f"{stem}_{counter}{suffix}"
        counter += 1

    try:
        shutil.move(str(src), str(destination))
        logger.info("MOVED   %s  →  %s", src.name, dst_dir)
        return destination
    except (OSError, PermissionError) as exc:
        logger.error("FAILED to move %s: %s", src, exc)
        return None


def collect_files(directory: Path, recursive: bool = False) -> list[Path]:
    """
    Yield all non-hidden, non-system files in *directory*.
    If recursive=True, descend into sub-directories.
    """
    pattern = "**/*" if recursive else "*"
    files: list[Path] = []
    for item in directory.glob(pattern):
        if item.is_file() and not is_hidden_or_system(item):
            files.append(item)
    return files
