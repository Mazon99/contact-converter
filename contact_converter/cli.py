"""Command-line interface for headless batch conversion."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from contact_converter.converter import convert_folder


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser for CLI usage."""
    parser = argparse.ArgumentParser(
        prog="contact-converter",
        description="Convert Windows .contact files to vCard (.vcf) locally.",
    )
    parser.add_argument(
        "--source", "-s",
        required=True,
        help="Folder containing .contact files",
    )
    parser.add_argument(
        "--dest", "-d",
        required=True,
        help="Folder where .vcf files are written",
    )
    parser.add_argument(
        "--recursive", "-r",
        action="store_true",
        help="Search subfolders for .contact files",
    )
    parser.add_argument(
        "--combined",
        action="store_true",
        help="Also write all_contacts.vcf with every contact in one file",
    )
    return parser


def run_cli(argv: list[str] | None = None) -> int:
    """
    Run conversion from the command line.

    Returns 0 on success, 1 if errors occurred, 2 for bad arguments.
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    source = Path(args.source)
    dest = Path(args.dest)

    if not source.is_dir():
        print(f"Error: source folder not found: {source}", file=sys.stderr)
        return 2

    result = convert_folder(
        source,
        dest,
        per_contact=True,
        combined=args.combined,
        recursive=args.recursive,
    )

    for msg in result.messages:
        print(msg)

    if result.errors > 0:
        return 1
    if result.converted == 0:
        return 1
    return 0
