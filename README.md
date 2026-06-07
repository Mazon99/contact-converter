# Contact Converter

Convert Windows **`.contact`** files to **vCard 3.0 (`.vcf`)** for import into **Apple Contacts** and **Google Contacts**.

Everything runs **on your computer** — no cloud, no account, no upload.

---

## Who this is for

You have **Windows Contacts** files (from Vista/7 or a backup) on a Mac and need **`.vcf`** files that Apple or Google can import. macOS cannot open `.contact` files natively — this tool fixes that.

---

## Three ways to run it

| Method | Best for | Python needed? |
|--------|----------|----------------|
| **[Quick start](#quick-start-developers)** | You are comfortable with Terminal | Yes (3.10+) |
| **`Launch.command`** | Double-click in Finder | Yes (3.10+) |
| **[Standalone `.app`](#share-a-standalone-mac-app-no-python-needed)** | Sharing with family / friends | **No** |

---

## Quick start (developers)

```bash
cd ~/Documents/Projects/contact-converter
python3 run.py
```

Your browser opens at **http://127.0.0.1:8765**.

**Requirements:** Python 3.10+ only — stdlib, no `pip install` for normal use.

**macOS shortcut:** double-click **`Launch.command`** in Finder.

---

## User guide (step by step)

The app opens in your **web browser**, but all work happens **on your Mac** (folder dialogs, file reads, `.vcf` writes).

### 1 — Source

- Click **Browse** under **Source** and pick the folder with your `.contact` files.
- Turn **Search subfolders** on if contacts live in nested folders.
- Only **`.contact`** files are listed — other files are ignored.

**Or add individual files:**

- Drag `.contact` files onto the drop zone, or click **Choose files…**
- Uses your Mac’s file picker or a local staging folder (not the internet).

### 2 — Destination

- Pick where **`.vcf`** files should be saved.
- **Defaults to the same folder as Source** — change it if you want output elsewhere.

### 3 — Output format

Choose **one or both**:

| Option | What you get |
|--------|----------------|
| **Individual files** | One `.vcf` per person (e.g. `Jane_Doe.vcf`) |
| **Consolidated file** | `all_contacts.vcf` — everyone in one file; import once, still creates separate people in Contacts |

> **Tip:** Don’t import both individual files **and** `all_contacts.vcf` unless you want duplicates.

### 4 — Convert

- Click **Convert to .vcf**
- Check the **Activity log** for details
- Click **Open folder** to see results in Finder

### 5 — Import contacts

**Apple Contacts (Mac)**

1. Open **Contacts**
2. **File → Import** → select your `.vcf` file(s)

**Google Contacts**

1. Go to [contacts.google.com](https://contacts.google.com)
2. **Import** → select your `.vcf` file

---

## Share a standalone Mac app (no Python needed)

Build a **Contact Converter.app** others can double-click without installing Python.

### Build (on your Mac)

```bash
cd ~/Documents/Projects/contact-converter
./scripts/build_mac_app.sh
```

Outputs:

- `dist/Contact Converter.app`
- `dist/Contact-Converter-mac.zip` ← send this file

### What recipients do

1. Unzip **`Contact-Converter-mac.zip`**
2. Double-click **`Contact Converter.app`**
3. **First launch:** if macOS blocks it → **Right-click → Open → Open**
4. Browser opens — same tool, fully local

**Note:** ~50–80 MB (includes embedded Python). **macOS only** for this build.

### Troubleshooting the `.app`

| Problem | Fix |
|---------|-----|
| **Nothing happens** when you double-click | Quit any running copy first (`python3 run.py` or an older app). Rebuild with `./scripts/build_mac_app.sh`. The app now tries the next free port if 8765 is busy. |
| **“Unidentified developer”** warning | **Right-click → Open → Open** the first time only. |
| Still failing | Open `~/Library/Application Support/Contact Converter/startup.log` for the error message. |

---

## What it converts

| Input | Notes |
|-------|--------|
| Windows `.contact` (XML) | Vista/7 Contacts — primary format |
| Truecaller JSON `.contact` | Auto-detected |
| **Korean / Unicode** | Preserved (UTF-8 output; UTF-8/UTF-16/cp949 input) |

**Fields:** names, phones, emails, addresses, organization, title, URLs, notes, birthdays, photos (large photos may be skipped).

Full mapping and technical details: **[FEATURES.md](FEATURES.md)**

---

## Privacy

- Files are read and written **only on your machine**
- The browser is a **control panel** — not a cloud upload
- No accounts, analytics, or external servers (local mode)
- Standalone `.app` behaves the same way

---

## Optional: command line

```bash
python3 -m contact_converter --cli \
  --source /path/to/contacts \
  --dest /path/to/output \
  --recursive \
  --combined
```

## Optional: old desktop window

```bash
python3 run.py --gui
```

Tkinter can show a blank window on some Macs — the browser UI is recommended.

---

## Developers

### Project layout

```
contact_converter/
  __main__.py      — Entry: web (default), --gui, --cli
  web.py           — Local HTTP server + API
  folder_picker.py — Native macOS folder/file dialogs
  paths.py         — Paths for dev vs PyInstaller .app bundle
  converter.py     — Batch conversion orchestration
  parser.py        — .contact XML/JSON → Contact
  vcf_exporter.py  — Contact → vCard 3.0
  models.py        — Shared data structures
  gui.py           — Optional Tkinter UI
  cli.py           — Command-line interface
  static/          — Web UI (HTML/CSS/JS)
scripts/
  build_mac_app.sh — Build standalone Contact Converter.app
tests/             — Unit tests
run.py             — Quick launcher
Launch.command     — macOS double-click launcher
contact-converter.spec — PyInstaller config
```

### Run tests

```bash
python3 -m unittest discover -s tests -v
```

### Local API endpoints (for reference)

| Endpoint | Purpose |
|----------|---------|
| `GET /` | Web UI |
| `POST /api/pick-folder` | Native folder dialog |
| `POST /api/pick-files` | Native `.contact` file picker |
| `POST /api/scan` | Find `.contact` files in a folder |
| `POST /api/stage-files` | Stage drag-and-dropped files locally |
| `POST /api/convert` | Convert paths → `.vcf` on disk |
| `POST /api/open-folder` | Reveal folder in Finder |

---

## License

Personal / project use. See repository for terms.

## Changelog

See **[FEATURES.md](FEATURES.md)** for version history and specifications.
