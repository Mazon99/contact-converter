"""Local web app for converting .contact files — runs in your browser."""

from __future__ import annotations

import base64
import json
import mimetypes
import threading
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from contact_converter.converter import convert_paths, scan_contact_files
from contact_converter.folder_picker import open_in_file_manager, pick_contact_files, pick_folder
from contact_converter.paths import staging_dir, static_dir

STATIC_DIR = static_dir()
DEFAULT_PORT = 8765
STAGING_DIR = staging_dir()


def _open_browser(url: str) -> None:
    """Open the default browser after a short delay so the server is ready."""
    import time

    time.sleep(0.6)
    webbrowser.open(url)


def _resolve_dir(path_str: str) -> Path:
    """Turn a user-chosen path into a real folder on disk."""
    path = Path(path_str).expanduser().resolve()
    if not path.is_dir():
        raise ValueError(f"Folder does not exist: {path}")
    return path


def _stage_dropped_files(files: list[dict[str, str]]) -> list[dict[str, str]]:
    """
    Save drag-and-dropped .contact files to a local staging folder.

    Browsers cannot share full file paths for dropped files, so we copy them
    to a temp folder on disk before conversion.
    """
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    staged: list[dict[str, str]] = []

    for item in files:
        name = Path(str(item.get("name", "")).strip()).name
        content_b64 = item.get("content", "")
        if not name.lower().endswith(".contact") or not content_b64:
            continue

        try:
            raw = base64.b64decode(content_b64)
        except Exception as exc:
            raise ValueError(f"Could not read dropped file: {name}") from exc

        dest = STAGING_DIR / f"{uuid.uuid4().hex[:8]}_{name}"
        dest.write_bytes(raw)
        staged.append({"path": str(dest.resolve()), "name": name})

    return staged


def _resolve_contact_paths(paths: list[str]) -> list[Path]:
    """Keep only real .contact files from a list of absolute paths."""
    resolved: list[Path] = []
    for raw in paths:
        path = Path(raw).expanduser().resolve()
        if path.suffix.lower() == ".contact" and path.is_file():
            resolved.append(path)
    return resolved


class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    """Handle each browser request in its own thread so folder dialogs don't freeze the page."""

    daemon_threads = True


class ContactConverterHandler(BaseHTTPRequestHandler):
    """Serves the web UI and handles local convert requests."""

    def log_message(self, format: str, *args: Any) -> None:
        if args and (str(args[1]).startswith("4") or str(args[1]).startswith("5")):
            super().log_message(format, *args)

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length) if length else b"{}"
        try:
            return json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError("Invalid JSON body") from exc

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_bytes(
        self,
        status: int,
        data: bytes,
        *,
        content_type: str,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        path = urlparse(self.path).path

        if path in ("/", "/index.html"):
            self._serve_static("index.html", "text/html; charset=utf-8")
            return

        if path.startswith("/static/"):
            self._serve_static(path.removeprefix("/static/"))
            return

        self.send_error(404, "Not found")

    def _serve_static(self, rel_path: str, content_type: str | None = None) -> None:
        file_path = (STATIC_DIR / rel_path).resolve()
        if not str(file_path).startswith(str(STATIC_DIR.resolve())):
            self.send_error(403, "Forbidden")
            return
        if not file_path.is_file():
            self.send_error(404, "Not found")
            return

        data = file_path.read_bytes()
        mime = content_type or mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
        self._send_bytes(200, data, content_type=mime)

    def do_POST(self) -> None:
        path = urlparse(self.path).path

        try:
            if path == "/api/pick-folder":
                self._handle_pick_folder()
            elif path == "/api/pick-files":
                self._handle_pick_files()
            elif path == "/api/scan":
                self._handle_scan()
            elif path == "/api/stage-files":
                self._handle_stage_files()
            elif path == "/api/convert":
                self._handle_convert()
            elif path == "/api/open-folder":
                self._handle_open_folder()
            else:
                self.send_error(404, "Not found")
        except ValueError as exc:
            self._send_json(400, {"error": str(exc)})

    def _handle_pick_folder(self) -> None:
        """Open a native folder dialog on the user's computer."""
        body = self._read_json_body()
        prompt = str(body.get("prompt", "Choose a folder"))
        chosen = pick_folder(prompt)
        if not chosen:
            self._send_json(200, {"cancelled": True})
            return
        self._send_json(200, {"path": str(Path(chosen).resolve())})

    def _handle_pick_files(self) -> None:
        """Open a native file dialog — .contact files only."""
        body = self._read_json_body()
        prompt = str(body.get("prompt", "Select .contact files"))
        paths = pick_contact_files(prompt)
        self._send_json(200, {"paths": [str(Path(p).resolve()) for p in paths]})

    def _handle_scan(self) -> None:
        """Scan a folder on disk and return only .contact files."""
        body = self._read_json_body()
        source = _resolve_dir(str(body.get("source", "")))
        recursive = bool(body.get("recursive", True))
        files = scan_contact_files(source, recursive=recursive)
        self._send_json(
            200,
            {
                "source": str(source),
                "count": len(files),
                "files": files,
            },
        )

    def _handle_stage_files(self) -> None:
        """Accept drag-and-dropped .contact files and save them locally for conversion."""
        body = self._read_json_body()
        staged = _stage_dropped_files(body.get("files", []))
        if not staged:
            self._send_json(400, {"error": "Drop .contact files only."})
            return
        self._send_json(200, {"files": staged})

    def _handle_convert(self) -> None:
        """
        Read .contact files from disk and write .vcf files to the destination folder.

        Nothing is uploaded to the internet — the Python app on your Mac does the work.
        """
        body = self._read_json_body()
        dest = _resolve_dir(str(body.get("dest", "")))
        per_contact = bool(body.get("per_contact", True))
        combined = bool(body.get("combined", False))
        contact_paths = _resolve_contact_paths(body.get("contact_paths", []))

        if not per_contact and not combined:
            self._send_json(400, {"error": "Select at least one output option."})
            return
        if not contact_paths:
            self._send_json(400, {"error": "No .contact files selected."})
            return

        result = convert_paths(
            contact_paths, dest, per_contact=per_contact, combined=combined
        )
        self._send_json(
            200,
            {
                "converted": result.converted,
                "skipped": result.skipped,
                "errors": result.errors,
                "messages": result.messages,
                "dest": str(dest),
                "output_files": [str(p) for p in result.output_files],
            },
        )

    def _handle_open_folder(self) -> None:
        """Open the destination folder in Finder / Explorer."""
        body = self._read_json_body()
        folder = _resolve_dir(str(body.get("path", "")))
        open_in_file_manager(str(folder))
        self._send_json(200, {"ok": True})


def run_web(*, port: int = DEFAULT_PORT, open_browser: bool = True) -> None:
    """
    Start the local web server and optionally open the browser.

    The browser is only the control panel — files are read and written on your disk.
    """
    url = f"http://127.0.0.1:{port}"
    server = ThreadedHTTPServer(("127.0.0.1", port), ContactConverterHandler)

    print(f"Contact Converter running at {url}")
    print("Press Ctrl+C to stop.")

    if open_browser:
        threading.Thread(target=_open_browser, args=(url,), daemon=True).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
