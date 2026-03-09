"""
app.py
------
Flask web interface for Smart File Organizer.

Run locally:
    python app.py

Deploy on Render:
    Start command: gunicorn app:app
"""

from __future__ import annotations

import io
import logging
import sys
from pathlib import Path

from flask import Flask, jsonify, render_template, request


from analyzer import FileAnalyzer
from config import FLASK_DEBUG, FLASK_HOST, FLASK_PORT, SECRET_KEY
from duplicate_finder import DuplicateFinder
from organizer import FileOrganizer
from utils import get_logger

# ──────────────────────────────────────────────
# App factory
# ──────────────────────────────────────────────

app = Flask(__name__)
app.secret_key = SECRET_KEY

logger = get_logger("web")


# ──────────────────────────────────────────────
# In-memory log capture for the web UI
# ──────────────────────────────────────────────

class ListHandler(logging.Handler):
    """Captures log records into an in-memory list for real-time display."""

    def __init__(self) -> None:
        super().__init__()
        self.records: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(self.format(record))

    def flush_records(self) -> list[str]:
        records, self.records = self.records, []
        return records


_list_handler = ListHandler()
_list_handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)-8s | %(message)s"))
logging.getLogger("smart_file_organizer").addHandler(_list_handler)
logging.getLogger("web").addHandler(_list_handler)


def make_web_logger() -> logging.Logger:
    """Return a logger that also feeds the in-memory handler."""
    return logging.getLogger("smart_file_organizer")


# ──────────────────────────────────────────────
# Routes
# ──────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/browse", methods=["GET"])
def api_browse():
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.wm_attributes("-topmost", True)
        folder = filedialog.askdirectory(title="Select a folder")
        root.destroy()
        if folder:
            return jsonify({"ok": True, "path": folder})
        return jsonify({"ok": False, "path": ""})
    except Exception:
        return jsonify({"ok": False, "error": "Browse is only available when running locally."})


@app.route("/api/organize", methods=["POST"])
def api_organize():
    data = request.get_json(force=True)
    path = data.get("path", "").strip()
    dry_run = bool(data.get("dry_run", False))
    recursive = bool(data.get("recursive", False))

    if not path:
        return jsonify({"ok": False, "error": "No path provided."}), 400

    target = Path(path).expanduser().resolve()
    if not target.exists() or not target.is_dir():
        return jsonify({"ok": False, "error": f"Invalid directory: {path}"}), 400

    _list_handler.records.clear()
    log = make_web_logger()

    try:
        organizer = FileOrganizer(target, dry_run=dry_run, recursive=recursive, logger=log)
        report = organizer.organize()
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500

    return jsonify({
        "ok": True,
        "moved": report.total_moved,
        "skipped": len(report.skipped),
        "errors": report.errors,
        "categories": report.category_counts,
        "logs": _list_handler.flush_records(),
    })


@app.route("/api/duplicates", methods=["POST"])
def api_duplicates():
    data = request.get_json(force=True)
    path = data.get("path", "").strip()
    action = data.get("action", "move")
    recursive = bool(data.get("recursive", True))

    if not path:
        return jsonify({"ok": False, "error": "No path provided."}), 400

    target = Path(path).expanduser().resolve()
    if not target.exists() or not target.is_dir():
        return jsonify({"ok": False, "error": f"Invalid directory: {path}"}), 400

    if action not in ("report", "move", "delete"):
        action = "move"

    _list_handler.records.clear()
    log = make_web_logger()

    try:
        finder = DuplicateFinder(target, action=action, recursive=recursive, logger=log)
        report = finder.find()
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500

    groups_serializable = [
        [str(p) for p in group] for group in report.groups
    ]

    return jsonify({
        "ok": True,
        "groups": groups_serializable,
        "total_duplicate_files": report.total_duplicate_files,
        "removed": len(report.removed),
        "moved": len(report.moved),
        "errors": report.errors,
        "logs": _list_handler.flush_records(),
    })


@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    data = request.get_json(force=True)
    path = data.get("path", "").strip()
    threshold_mb = int(data.get("threshold_mb", 100))
    recursive = bool(data.get("recursive", True))

    if not path:
        return jsonify({"ok": False, "error": "No path provided."}), 400

    target = Path(path).expanduser().resolve()
    if not target.exists() or not target.is_dir():
        return jsonify({"ok": False, "error": f"Invalid directory: {path}"}), 400

    _list_handler.records.clear()
    log = make_web_logger()

    try:
        analyzer = FileAnalyzer(target, threshold_mb=threshold_mb, recursive=recursive, logger=log)
        report = analyzer.analyze()
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500

    return jsonify({
        "ok": True,
        "total_files": report.total_files,
        "total_size_human": _fmt(report.total_size_bytes),
        "large_files": report.large_files,
        "extension_stats": report.extension_stats,
        "category_stats": {
            cat: {**v, "size_human": _fmt(v["size_bytes"])}
            for cat, v in report.category_stats.items()
        },
        "logs": _list_handler.flush_records(),
    })


# ──────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────

def _fmt(b: int) -> str:
    from utils import format_size
    return format_size(b)


# ──────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────

if __name__ == "__main__":
    app.run(host=FLASK_HOST, port=FLASK_PORT, debug=FLASK_DEBUG)
