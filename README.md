# 🗂️ Smart File Organizer

A web app that automatically organizes files in a folder — detects file types, removes duplicates, and analyzes large files. Built with Python and Flask.

---

## What it does

- **Organizes files** into folders like Images, Documents, Videos, Music, Archives, Scripts, Others
- **Finds duplicates** using SHA-256 hashing and lets you move or delete them
- **Analyzes your directory** — shows file count, total size, category breakdown, and flags large files
- **Live terminal output** in the browser so you can see exactly what's happening

---

## Built with

- Python 3.10+
- Flask (web framework)
- hashlib (duplicate detection)
- pathlib (file handling)
- HTML / CSS / Vanilla JS (frontend)
- Gunicorn (production server)

---

## Run locally

**1. Clone the repo**
```bash
git clone https://github.com/yourusername/smart-file-organizer.git
cd smart-file-organizer
```

**2. Create a virtual environment**
```bash
python -m venv venv
source venv/bin/activate        # macOS / Linux
venv\Scripts\activate           # Windows
```

**3. Install dependencies**
```bash
pip install -r requirements.txt
```

**4. Start the app**
```bash
python app.py
```

Open `http://localhost:5000` in your browser.

---

## CLI usage (optional)

You can also run it directly from the terminal without the web UI:

```bash
# Organize files
python main.py --path /your/folder --organize

# Find duplicates
python main.py --path /your/folder --remove-duplicates --dup-action move

# Analyze
python main.py --path /your/folder --analyze --threshold 50

# Run everything
python main.py --path /your/folder --organize --remove-duplicates --analyze
```

---

## Project structure

```
smart-file-organizer/
├── main.py              # CLI entry point
├── app.py               # Flask web app
├── organizer.py         # File organization logic
├── duplicate_finder.py  # Duplicate detection
├── analyzer.py          # Directory analysis
├── config.py            # Settings and file type mappings
├── utils.py             # Shared helpers
├── templates/
│   └── index.html       # Web UI
├── requirements.txt
└── README.md
```

---

## Built by Udit Verma