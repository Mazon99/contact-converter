"""Entry point: python -m contact_converter [--cli | --gui ...]"""

from __future__ import annotations

import sys


def main() -> None:
    """Launch the web app by default; --gui or --cli for other modes."""
    if "--cli" in sys.argv:
        # Lazy import: CLI must not require Tkinter or a browser
        sys.argv = [a for a in sys.argv if a != "--cli"]
        from contact_converter.cli import run_cli

        raise SystemExit(run_cli())

    if "--gui" in sys.argv:
        # Optional desktop window (Tkinter — can be blank on some Mac setups)
        sys.argv = [a for a in sys.argv if a != "--gui"]
        from contact_converter.gui import run_gui

        run_gui()
        return

    # Default: local web app in your browser (most reliable on macOS)
    try:
        from contact_converter.web import run_web

        run_web()
    except Exception as exc:
        from contact_converter.startup import handle_startup_exception

        handle_startup_exception(exc)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
