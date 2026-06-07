"""Native folder and file pickers — opens system dialogs on your computer (no browser upload)."""

from __future__ import annotations

import platform
import subprocess


def pick_folder(prompt: str = "Choose a folder") -> str | None:
    """
    Open the operating system's folder picker and return an absolute path.

    Returns None if the user cancels.
    """
    system = platform.system()

    if system == "Darwin":
        return _pick_folder_mac(prompt)
    if system == "Windows":
        return _pick_folder_tk(prompt)
    return _pick_folder_linux(prompt) or _pick_folder_tk(prompt)


def pick_contact_files(prompt: str = "Select .contact files") -> list[str]:
    """
    Open a file picker filtered to .contact files (multiple selection allowed).

    Returns an empty list if the user cancels.
    """
    system = platform.system()

    if system == "Darwin":
        return _pick_files_mac(prompt)
    if system == "Windows":
        return _pick_files_tk(prompt)
    picked = _pick_files_linux(prompt)
    return picked if picked else _pick_files_tk(prompt)


def open_in_file_manager(path: str) -> None:
    """Reveal a folder in Finder (Mac), Explorer (Windows), or xdg-open (Linux)."""
    system = platform.system()
    if system == "Darwin":
        subprocess.run(["open", path], check=False)
    elif system == "Windows":
        subprocess.run(["explorer", path], check=False)
    else:
        subprocess.run(["xdg-open", path], check=False)


def _pick_folder_mac(prompt: str) -> str | None:
    """macOS Finder folder dialog via AppleScript."""
    safe_prompt = prompt.replace('"', '\\"')
    script = f'return POSIX path of (choose folder with prompt "{safe_prompt}")'
    result = subprocess.run(
        ["osascript", "-e", script],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return None
    path = result.stdout.strip()
    return path or None


def _pick_files_mac(prompt: str) -> list[str]:
    """macOS file dialog — multiple .contact files."""
    safe_prompt = prompt.replace('"', '\\"')
    script = f'''
set chosen to choose file with prompt "{safe_prompt}" with multiple selections allowed
set output to ""
repeat with f in chosen
    set output to output & (POSIX path of f) & linefeed
end repeat
return output'''
    result = subprocess.run(
        ["osascript", "-e", script],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return []
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def _pick_folder_linux(prompt: str) -> str | None:
    """Linux folder dialog via zenity or kdialog if installed."""
    for cmd in (
        ["zenity", "--file-selection", "--directory", f"--title={prompt}"],
        ["kdialog", "--getexistingdirectory", ".", "--title", prompt],
    ):
        try:
            result = subprocess.run(cmd, capture_output=True, text=True)
        except FileNotFoundError:
            continue
        if result.returncode == 0:
            path = result.stdout.strip()
            return path or None
    return None


def _pick_files_linux(prompt: str) -> list[str]:
    """Linux multi-file dialog via zenity."""
    try:
        result = subprocess.run(
            [
                "zenity",
                "--file-selection",
                "--multiple",
                "--separator=|",
                f"--title={prompt}",
                "--file-filter=Contact files | *.contact",
            ],
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        return []
    if result.returncode != 0:
        return []
    return [p for p in result.stdout.strip().split("|") if p.endswith(".contact")]


def _pick_folder_tk(prompt: str) -> str | None:
    """Fallback folder picker using Tkinter (Windows/Linux)."""
    try:
        import tkinter as tk
        from tkinter import filedialog
    except ImportError:
        return None

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    path = filedialog.askdirectory(title=prompt)
    root.destroy()
    return path or None


def _pick_files_tk(prompt: str) -> list[str]:
    """Fallback file picker — only .contact files."""
    try:
        import tkinter as tk
        from tkinter import filedialog
    except ImportError:
        return []

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    paths = filedialog.askopenfilenames(
        title=prompt,
        filetypes=[("Contact files", "*.contact"), ("All files", "*.*")],
    )
    root.destroy()
    return list(paths)
