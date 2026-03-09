"""
config.py
---------
Central configuration for Smart File Organizer.
All constants, file type mappings, and settings live here.
"""

from pathlib import Path

# ──────────────────────────────────────────────
# File Category → Extension Mappings
# ──────────────────────────────────────────────
FILE_CATEGORIES: dict[str, list[str]] = {
    "Images":     [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp", ".tiff", ".ico"],
    "Documents":  [".pdf", ".docx", ".doc", ".txt", ".xlsx", ".xls", ".pptx", ".ppt", ".odt", ".csv", ".md"],
    "Videos":     [".mp4", ".mkv", ".mov", ".avi", ".wmv", ".flv", ".webm", ".m4v"],
    "Music":      [".mp3", ".wav", ".aac", ".flac", ".ogg", ".m4a", ".wma"],
    "Archives":   [".zip", ".rar", ".tar", ".gz", ".bz2", ".7z", ".xz"],
    "Scripts":    [".py", ".js", ".ts", ".html", ".css", ".sh", ".bash", ".rb", ".go", ".rs", ".php"],
    "Others":     [],   # catch-all — populated at runtime
}

# ──────────────────────────────────────────────
# Large File Threshold
# ──────────────────────────────────────────────
LARGE_FILE_THRESHOLD_MB: int = 100          # files > this value are flagged
LARGE_FILE_THRESHOLD_BYTES: int = LARGE_FILE_THRESHOLD_MB * 1024 * 1024

# ──────────────────────────────────────────────
# Special folder names
# ──────────────────────────────────────────────
DUPLICATES_FOLDER: str = "Duplicates"
OTHERS_FOLDER: str = "Others"

# ──────────────────────────────────────────────
# Logging
# ──────────────────────────────────────────────
LOG_DIR: Path = Path(__file__).parent / "logs"
LOG_FILE: str = "organizer.log"
LOG_FORMAT: str = "%(asctime)s | %(levelname)-8s | %(message)s"
LOG_DATE_FORMAT: str = "%Y-%m-%d %H:%M:%S"

# ──────────────────────────────────────────────
# System / hidden files to ignore
# ──────────────────────────────────────────────
IGNORED_PREFIXES: tuple[str, ...] = (".", "~$", "desktop.ini", "thumbs.db")
IGNORED_NAMES: set[str] = {
    ".DS_Store", "Thumbs.db", "desktop.ini", ".gitkeep",
}

# ──────────────────────────────────────────────
# Flask / Web settings
# ──────────────────────────────────────────────
FLASK_HOST: str = "0.0.0.0"
FLASK_PORT: int = 5000
FLASK_DEBUG: bool = False
SECRET_KEY: str = "sfo-secret-key-change-in-prod"
