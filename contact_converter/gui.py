"""Simple desktop GUI for converting .contact files to .vcf."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

from contact_converter.converter import convert_folder


class ContactConverterApp:
    """Main application window with folder pickers and conversion controls."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Contact Converter")
        self.root.minsize(520, 480)

        # StringVars hold the folder paths shown in the UI
        self.source_var = tk.StringVar()
        self.dest_var = tk.StringVar()
        self.combined_var = tk.BooleanVar(value=False)
        self.recursive_var = tk.BooleanVar(value=True)

        self._build_ui()

    def _build_ui(self) -> None:
        """Lay out all widgets: folder pickers, options, log, and convert button."""
        main = ttk.Frame(self.root, padding=16)
        main.pack(fill=tk.BOTH, expand=True)

        # --- Header ---
        ttk.Label(
            main,
            text="Convert Windows .contact → vCard (.vcf)",
            font=("", 14, "bold"),
        ).pack(anchor=tk.W)
        ttk.Label(
            main,
            text="Local, offline conversion for Apple Contacts & Google Contacts",
            foreground="gray",
        ).pack(anchor=tk.W, pady=(0, 12))

        # --- Source folder ---
        src_frame = ttk.LabelFrame(main, text="Source folder (.contact files)", padding=8)
        src_frame.pack(fill=tk.X, pady=4)
        ttk.Entry(src_frame, textvariable=self.source_var).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8)
        )
        ttk.Button(src_frame, text="Browse…", command=self._pick_source).pack(side=tk.RIGHT)

        # --- Destination folder ---
        dest_frame = ttk.LabelFrame(main, text="Destination folder (.vcf output)", padding=8)
        dest_frame.pack(fill=tk.X, pady=4)
        ttk.Entry(dest_frame, textvariable=self.dest_var).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8)
        )
        btn_row = ttk.Frame(dest_frame)
        btn_row.pack(side=tk.RIGHT)
        ttk.Button(btn_row, text="Browse…", command=self._pick_dest).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(btn_row, text="New folder", command=self._create_folder).pack(side=tk.LEFT)

        # --- Options ---
        opts = ttk.LabelFrame(main, text="Output options", padding=8)
        opts.pack(fill=tk.X, pady=4)
        ttk.Label(opts, text="Each contact → its own .vcf file (always on)").pack(anchor=tk.W)
        ttk.Checkbutton(
            opts,
            text="Search subfolders for .contact files",
            variable=self.recursive_var,
        ).pack(anchor=tk.W, pady=(4, 0))
        ttk.Checkbutton(
            opts,
            text="Also create combined all_contacts.vcf (all contacts in one file)",
            variable=self.combined_var,
        ).pack(anchor=tk.W, pady=(4, 0))

        # --- Convert button ---
        self.convert_btn = ttk.Button(
            main, text="Convert", command=self._run_conversion, style="Accent.TButton"
        )
        self.convert_btn.pack(pady=12)

        # --- Log output ---
        log_frame = ttk.LabelFrame(main, text="Log", padding=8)
        log_frame.pack(fill=tk.BOTH, expand=True)
        self.log = scrolledtext.ScrolledText(log_frame, height=12, state=tk.DISABLED, wrap=tk.WORD)
        self.log.pack(fill=tk.BOTH, expand=True)

    def _pick_source(self) -> None:
        """Open a folder picker for the source directory."""
        path = filedialog.askdirectory(title="Select folder with .contact files")
        if path:
            self.source_var.set(path)

    def _pick_dest(self) -> None:
        """Open a folder picker for the destination directory."""
        path = filedialog.askdirectory(title="Select destination folder for .vcf files")
        if path:
            self.dest_var.set(path)

    def _create_folder(self) -> None:
        """Let the user create a new subfolder inside the destination path."""
        parent = self.dest_var.get().strip()
        if not parent:
            messagebox.showwarning("No destination", "Choose a destination folder first.")
            return

        # Simple dialog to type a new folder name
        dialog = tk.Toplevel(self.root)
        dialog.title("Create new folder")
        dialog.transient(self.root)
        dialog.grab_set()

        ttk.Label(dialog, text="New folder name:", padding=8).pack()
        name_var = tk.StringVar()
        entry = ttk.Entry(dialog, textvariable=name_var, width=40)
        entry.pack(padx=16, pady=4)
        entry.focus()

        def confirm() -> None:
            name = name_var.get().strip()
            if not name:
                return
            new_path = Path(parent) / name
            try:
                new_path.mkdir(parents=True, exist_ok=True)
                self.dest_var.set(str(new_path))
                self._log(f"Created folder: {new_path}")
                dialog.destroy()
            except OSError as exc:
                messagebox.showerror("Error", f"Could not create folder:\n{exc}")

        btn_frame = ttk.Frame(dialog, padding=8)
        btn_frame.pack()
        ttk.Button(btn_frame, text="Create", command=confirm).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_frame, text="Cancel", command=dialog.destroy).pack(side=tk.LEFT)

        dialog.bind("<Return>", lambda _: confirm())

    def _run_conversion(self) -> None:
        """Validate inputs and run the batch converter."""
        source = self.source_var.get().strip()
        dest = self.dest_var.get().strip()

        if not source:
            messagebox.showwarning("Missing source", "Please select a source folder.")
            return
        if not dest:
            messagebox.showwarning("Missing destination", "Please select a destination folder.")
            return

        source_path = Path(source)
        dest_path = Path(dest)

        if not source_path.is_dir():
            messagebox.showerror("Invalid source", f"Source folder does not exist:\n{source}")
            return

        self.convert_btn.config(state=tk.DISABLED)
        self._log("—" * 40)
        self._log(f"Source: {source}")
        self._log(f"Destination: {dest}")

        try:
            result = convert_folder(
                source_path,
                dest_path,
                per_contact=True,
                combined=self.combined_var.get(),
                recursive=self.recursive_var.get(),
            )
            for msg in result.messages:
                self._log(msg)

            if result.errors == 0 and result.converted > 0:
                if messagebox.askyesno(
                    "Conversion complete",
                    f"Converted {result.converted} contact(s).\n\n"
                    f"Files saved to:\n{dest}\n\n"
                    "Open destination folder in Finder?",
                ):
                    self._open_in_finder(dest_path)
            elif result.converted == 0 and result.errors == 0:
                messagebox.showinfo("Nothing to convert", "No importable contacts were found.")
            else:
                messagebox.showwarning(
                    "Conversion finished with issues",
                    f"Converted: {result.converted}\nSkipped: {result.skipped}\nErrors: {result.errors}",
                )
        except Exception as exc:
            self._log(f"FATAL ERROR: {exc}")
            messagebox.showerror("Error", str(exc))
        finally:
            self.convert_btn.config(state=tk.NORMAL)

    def _open_in_finder(self, path: Path) -> None:
        """Reveal the destination folder in macOS Finder (no-op on other OS)."""
        import platform
        import subprocess

        if platform.system() == "Darwin":
            subprocess.run(["open", str(path)], check=False)
        elif platform.system() == "Windows":
            subprocess.run(["explorer", str(path)], check=False)

    def _log(self, message: str) -> None:
        """Append a line to the scrollable log area."""
        self.log.config(state=tk.NORMAL)
        self.log.insert(tk.END, message + "\n")
        self.log.see(tk.END)
        self.log.config(state=tk.DISABLED)


def run_gui() -> None:
    """Entry point for launching the desktop app."""
    root = tk.Tk()
    # Use native macOS/Windows styling where available
    try:
        root.tk.call("source", "azure.tcl")  # optional theme; ignore if missing
    except tk.TclError:
        pass
    ContactConverterApp(root)
    root.mainloop()
