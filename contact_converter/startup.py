"""Startup helpers for the local web app and standalone .app builds."""

from __future__ import annotations

import platform
import subprocess
import sys
import traceback
from http.server import HTTPServer
from pathlib import Path
from socketserver import ThreadingMixIn

LOG_DIR = Path.home() / "Library" / "Application Support" / "Contact Converter"


class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    """Handle each request in its own thread so folder dialogs don't freeze the page."""

    daemon_threads = True


def create_server(
    handler_class: type,
    *,
    start_port: int = 8765,
    max_tries: int = 20,
) -> tuple[ThreadedHTTPServer, int]:
    """
    Bind the local web server, trying the next port if the default is busy.

    This prevents the standalone .app from silently quitting when python3 run.py
    is already using port 8765.
    """
    last_error: OSError | None = None
    for offset in range(max_tries):
        port = start_port + offset
        try:
            server = ThreadedHTTPServer(("127.0.0.1", port), handler_class)
            return server, port
        except OSError as exc:
            if exc.errno != 48:  # Address already in use
                raise
            last_error = exc
    raise OSError(
        f"Could not start server on ports {start_port}-{start_port + max_tries - 1}. "
        "Close other Contact Converter windows and try again."
    ) from last_error


def log_startup_error(message: str) -> Path:
    """Write startup errors to a log file users can inspect."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOG_DIR / "startup.log"
    log_path.write_text(message, encoding="utf-8")
    return log_path


def show_fatal_error(message: str) -> None:
    """
    Show a visible error when the standalone .app fails (no Terminal window).

    Also writes startup.log in Application Support.
    """
    log_path = log_startup_error(message)
    display = message.replace('"', '\\"').replace("\n", " ")[:500]

    if platform.system() == "Darwin":
        subprocess.run(
            [
                "osascript",
                "-e",
                f'display alert "Contact Converter could not start" message "{display}"',
            ],
            check=False,
        )
    elif not getattr(sys, "frozen", False):
        print(message, file=sys.stderr)
        print(f"Log: {log_path}", file=sys.stderr)


def handle_startup_exception(exc: BaseException) -> None:
    """Format an exception and show it to the user."""
    text = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
    show_fatal_error(text)
