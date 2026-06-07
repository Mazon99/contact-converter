# Contact Converter — Features & Specifications

> **User guide:** see [README.md](README.md) for step-by-step instructions.  
> **This document:** technical specs, field mapping, architecture, and changelog.

---

## Overview

**Contact Converter** turns Windows **`.contact`** files into **vCard 3.0 (`.vcf`)** for **Apple Contacts** and **Google Contacts**.

| Property | Value |
|----------|--------|
| Default UI | Local web app at `http://127.0.0.1:8765` |
| Data flow | Native folder pickers → read disk → write `.vcf` to destination |
| Network | Localhost only — nothing sent to the internet |
| Python runtime | 3.10+ (stdlib only for running from source) |
| Current version | **0.5.0** |

---

## Supported input

| Format | Source | Detection |
|--------|--------|-----------|
| Windows `.contact` (XML) | Vista/7 Contacts | Microsoft schema `http://schemas.microsoft.com/Contact` |
| Truecaller JSON `.contact` | Mobile backup | Leading `{` or `[` in file |

### Input encoding (Unicode)

The parser auto-detects:

- UTF-8 (with or without BOM)
- UTF-16 LE / BE (common on Windows)
- cp949 (Korean Windows)
- XML `encoding="..."` declaration

Output is always **UTF-8 without BOM**.

---

## Supported output

| Mode | Filename pattern | Use case |
|------|------------------|----------|
| Individual | `Firstname_Lastname.vcf` | Selective import, one file per person |
| Consolidated | `all_contacts.vcf` | Single import; each contact still becomes a separate person |

User can enable **one or both** modes. Duplicate names get numeric suffixes (`John_Doe_2.vcf`).

---

## Web app features (default)

### Source

- **Browse** — native Finder folder picker (`folder_picker.py` + AppleScript on macOS)
- **Subfolder search** — optional recursive `**/*.contact` scan
- **Individual files** — native file picker, drag-and-drop, or click-to-browse
- Dropped files staged in `~/Library/Application Support/Contact Converter/staging/`
- Only `.contact` extensions processed; other files ignored

### Destination

- Native folder picker
- **Defaults to source folder** until user picks a custom destination (`destManuallySet` in UI)

### Conversion

- Writes `.vcf` files directly to destination folder on disk
- **Open folder** — reveals output in Finder (macOS)
- Threaded HTTP server — folder dialogs do not freeze the page
- Activity log with converted / skipped / error counts

### UI (v0.4+)

- Sticky header with logo and “100% Local” badge
- Numbered step cards (Source → Destination → Output → Convert)
- Toggle switch for subfolders
- Output option cards (individual / consolidated)
- Terminal-style activity log panel

---

## Standalone Mac app (v0.5+)

| Item | Detail |
|------|--------|
| Build | `./scripts/build_mac_app.sh` |
| Tool | PyInstaller (`contact-converter.spec`) |
| Output | `dist/Contact Converter.app`, `dist/Contact-Converter-mac.zip` |
| Paths | `paths.py` resolves `static/` inside bundle (`sys._MEIPASS`) |
| Staging | Application Support (writable; app bundle is read-only) |
| Recipient needs | macOS only; no Python install |

First launch may require **Right-click → Open** (unsigned app).

---

## Desktop GUI (`--gui`, optional)

Legacy Tkinter window with source/destination folder pickers. Can appear **blank** on some Mac Python installs — web app is recommended.

---

## CLI (`--cli`, optional)

```bash
python3 -m contact_converter --cli \
  -s /path/to/contacts \
  -d /path/to/output \
  --recursive \
  --combined
```

---

## Field mapping (Windows XML → vCard 3.0)

| Windows `.contact` | vCard 3.0 |
|--------------------|-----------|
| `NameCollection/Name/GivenName` | `N` (given), `FN` |
| `NameCollection/Name/FamilyName` | `N` (family) |
| `NameCollection/Name/FormattedName` | `FN` (preferred) |
| `PhoneNumberCollection` + labels | `TEL;TYPE=...` |
| `EmailAddressCollection` | `EMAIL;TYPE=...` |
| `PhysicalAddressCollection` | `ADR;TYPE=...` |
| `PositionCollection` | `ORG`, `TITLE` |
| `UrlCollection` | `URL` |
| `Notes` | `NOTE` |
| `PhotoCollection` | `PHOTO;ENCODING=b;TYPE=...` |
| `DateCollection` (Birthday) | `BDAY` |

### Label mapping

| Windows label | vCard TYPE |
|---------------|------------|
| Business | WORK |
| Personal | HOME |
| Mobile, Cellular, PCS | CELL |
| Fax | FAX |
| Voice | VOICE |
| Preferred | PREF |

### vCard export rules (Google/Apple compatibility)

- `N` and `ADR` use **structural semicolons** between components — semicolons inside name/address parts are escaped, delimiters are not
- Line folding uses **75 UTF-8 bytes** per line (important for CJK text)
- `PHOTO` lines are **not folded**; base64 whitespace stripped
- Photos skipped if base64 length > ~680 KB (~500 KB decoded)

---

## Module layout

```
contact_converter/
  __init__.py
  __main__.py       — Entry: web | --gui | --cli
  models.py         — Contact, Phone, Email, Address dataclasses
  parser.py         — parse_contact_file(), encoding detection
  vcf_exporter.py   — contact_to_vcard(), contacts_to_combined_vcard()
  converter.py      — convert_folder(), convert_paths(), scan_contact_files()
  web.py            — ThreadedHTTPServer, REST API, static UI
  folder_picker.py  — pick_folder(), pick_contact_files(), open_in_file_manager()
  paths.py          — static_dir(), staging_dir(), package_dir() for frozen builds
  gui.py            — Tkinter UI (optional)
  cli.py            — argparse CLI (optional)
  static/
    index.html      — Web UI
scripts/
  build_mac_app.sh  — PyInstaller build + zip for sharing
tests/
  test_parser.py
  test_converter.py
  test_vcf_exporter.py
  fixtures/
run.py
Launch.command
contact-converter.spec
pyproject.toml
```

---

## Known limitations

1. **Proprietary XML** — requires namespace-aware parsing
2. **Nil placeholders** — `xsi:nil="true"` nodes skipped
3. **FN + N required** — both exported for importer compatibility
4. **Large photos** — may cause importer rejection; size-capped
5. **Filename collisions** — numeric suffixes applied
6. **No native `.contact` on Mac** — why this tool exists
7. **Standalone build** — macOS-focused; Windows/Linux need separate PyInstaller builds
8. **Unsigned `.app`** — Gatekeeper prompt on first open

---

## Platform support

| Platform | Run from source | Standalone `.app` |
|----------|-----------------|-------------------|
| macOS | ✅ Primary | ✅ Built via `build_mac_app.sh` |
| Windows | ✅ Web/CLI/GUI | 🔲 Not packaged yet |
| Linux | ✅ Web/CLI/GUI | 🔲 Not packaged yet |

---

## References

- [Windows Contact Schema](https://learn.microsoft.com/en-us/previous-versions/ms735869(v=vs.85))
- [About Windows Contacts](https://learn.microsoft.com/en-us/previous-versions/windows/desktop/wincontacts/-wincontacts-about)
- [vCard 3.0 — RFC 2426](https://www.ietf.org/rfc/rfc2426.txt)
- [Apple Contacts import](https://support.apple.com/guide/contacts/if-an-app-cant-import-vcards-adrbk1526/mac)
- [Google Contacts import](https://support.google.com/contacts/answer/1069522)

---

## Changelog

### v0.5.0 (2026-06-07)

- Standalone **Contact Converter.app** via PyInstaller
- `paths.py` for bundle-safe static assets and writable staging
- `scripts/build_mac_app.sh` + `contact-converter.spec`
- Documentation refresh (README + FEATURES)

### v0.4.0 (2026-06-07)

- UI/UX refresh: step cards, toggles, option cards, terminal log

### v0.3.5 (2026-06-07)

- Destination defaults to source folder

### v0.3.4 (2026-06-07)

- Unicode input detection; UTF-8-safe line folding

### v0.3.3 (2026-06-07)

- Fix Google import: `N` / `ADR` semicolon delimiters; PHOTO handling

### v0.3.2 (2026-06-07)

- Selectable output: individual, consolidated, or both

### v0.3.1 (2026-06-07)

- Drag-and-drop for individual files

### v0.3.0 (2026-06-07)

- Native folder pickers; on-disk conversion (no browser upload)

### v0.2.x (2026-06-07)

- Web app as default; folder scan; browser upload (later replaced)

### v0.1.0 (2026-06-07)

- Initial release: parser, vCard export, GUI, CLI, tests
