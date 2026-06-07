"""Batch conversion: scan a source folder and write .vcf files to a destination."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from contact_converter.parser import parse_contact_bytes, parse_contact_file
from contact_converter.vcf_exporter import contact_to_vcard, contacts_to_combined_vcard, safe_filename


@dataclass
class ConversionResult:
    """Summary of a batch conversion run."""

    converted: int = 0
    skipped: int = 0
    errors: int = 0
    messages: list[str] = field(default_factory=list)
    output_files: list[Path] = field(default_factory=list)


def find_contact_files(source_dir: Path, *, recursive: bool = False) -> list[Path]:
    """Collect .contact files from a folder, optionally including subfolders."""
    pattern = "**/*.contact" if recursive else "*.contact"
    return sorted(source_dir.glob(pattern))


def scan_contact_files(source_dir: Path, *, recursive: bool = False) -> list[dict[str, str]]:
    """
    Find .contact files on disk for the web UI preview.

    Only returns .contact files — other file types in the folder are ignored.
    """
    files = find_contact_files(source_dir, recursive=recursive)
    return [
        {
            "path": str(path),
            "name": path.name,
            "relative": str(path.relative_to(source_dir)),
        }
        for path in files
    ]


def convert_folder(
    source_dir: Path,
    dest_dir: Path,
    *,
    per_contact: bool = True,
    combined: bool = False,
    combined_filename: str = "all_contacts.vcf",
    recursive: bool = False,
) -> ConversionResult:
    """
    Convert all .contact files in source_dir to .vcf in dest_dir.

    Args:
        source_dir: Folder containing .contact files.
        dest_dir: Folder where .vcf output is written (created if missing).
        per_contact: Write one .vcf file per contact.
        combined: Also write a single file with all contacts.
        combined_filename: Name for the combined output file.
        recursive: When True, search subfolders for .contact files.
    """
    result = ConversionResult()
    dest_dir.mkdir(parents=True, exist_ok=True)

    contact_files = find_contact_files(source_dir, recursive=recursive)
    if not contact_files:
        result.messages.append(f"No .contact files found in {source_dir}")
        return result

    result.messages.append(f"Found {len(contact_files)} .contact file(s)")
    all_contacts = []
    used_names: dict[str, int] = {}

    for contact_path in contact_files:
        try:
            contact = parse_contact_file(contact_path)

            if not contact.has_importable_data():
                result.skipped += 1
                result.messages.append(f"SKIP (no data): {contact_path.name}")
                continue

            all_contacts.append(contact)

            if per_contact:
                base_name = safe_filename(contact.display_name())
                # Handle duplicate names by appending a number
                count = used_names.get(base_name, 0)
                used_names[base_name] = count + 1
                filename = f"{base_name}.vcf" if count == 0 else f"{base_name}_{count + 1}.vcf"

                out_path = dest_dir / filename
                vcard_text = contact_to_vcard(contact)
                out_path.write_text(vcard_text, encoding="utf-8")
                result.output_files.append(out_path)
                result.converted += 1
                result.messages.append(f"OK: {contact_path.name} → {filename}")

        except Exception as exc:
            result.errors += 1
            result.messages.append(f"ERROR: {contact_path.name} — {exc}")

    if combined and all_contacts:
        combined_path = dest_dir / combined_filename
        combined_text = contacts_to_combined_vcard(all_contacts)
        combined_path.write_text(combined_text, encoding="utf-8")
        result.output_files.append(combined_path)
        result.messages.append(
            f"Combined: {len(all_contacts)} contact(s) → {combined_filename}"
        )

    result.messages.append(
        f"Done — converted: {result.converted}, skipped: {result.skipped}, errors: {result.errors}"
    )
    return result


def convert_uploaded_files(
    files: list[tuple[str, bytes]],
    *,
    combined: bool = False,
    combined_filename: str = "all_contacts.vcf",
) -> tuple[ConversionResult, bytes | None]:
    """
    Convert uploaded .contact files in memory and bundle .vcf output into a ZIP.

    Used by the web app — no folders needed; users pick or drop files in the browser.

    Returns:
        (ConversionResult, zip_bytes) — zip_bytes is None when nothing was converted.
    """
    import io
    import zipfile

    result = ConversionResult()
    if not files:
        result.messages.append("No files uploaded.")
        return result, None

    result.messages.append(f"Received {len(files)} file(s)")
    all_contacts = []
    used_names: dict[str, int] = {}
    zip_buffer = io.BytesIO()

    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for filename, data in files:
            try:
                contact = parse_contact_bytes(filename, data)

                if not contact.has_importable_data():
                    result.skipped += 1
                    result.messages.append(f"SKIP (no data): {filename}")
                    continue

                all_contacts.append(contact)

                base_name = safe_filename(contact.display_name())
                count = used_names.get(base_name, 0)
                used_names[base_name] = count + 1
                vcf_name = f"{base_name}.vcf" if count == 0 else f"{base_name}_{count + 1}.vcf"

                vcard_text = contact_to_vcard(contact)
                archive.writestr(vcf_name, vcard_text.encode("utf-8"))
                result.converted += 1
                result.messages.append(f"OK: {filename} → {vcf_name}")

            except Exception as exc:
                result.errors += 1
                result.messages.append(f"ERROR: {filename} — {exc}")

        if combined and all_contacts:
            combined_text = contacts_to_combined_vcard(all_contacts)
            archive.writestr(combined_filename, combined_text.encode("utf-8"))
            result.messages.append(
                f"Combined: {len(all_contacts)} contact(s) → {combined_filename}"
            )

    result.messages.append(
        f"Done — converted: {result.converted}, skipped: {result.skipped}, errors: {result.errors}"
    )

    if result.converted == 0 and not (combined and all_contacts):
        return result, None

    zip_buffer.seek(0)
    return result, zip_buffer.read()


def convert_paths(
    contact_paths: list[Path],
    dest_dir: Path,
    *,
    per_contact: bool = True,
    combined: bool = False,
    combined_filename: str = "all_contacts.vcf",
) -> ConversionResult:
    """
    Convert specific .contact files on disk and write .vcf files to dest_dir.

    Used by the local web app — files are read and written on your machine only.

    Output modes (pick one or both):
        per_contact: One .vcf file per person (e.g. Jane_Doe.vcf).
        combined: Single all_contacts.vcf with every contact inside.
    """
    result = ConversionResult()
    dest_dir.mkdir(parents=True, exist_ok=True)

    if not per_contact and not combined:
        result.messages.append("Select at least one output option.")
        return result

    contact_files = [p for p in contact_paths if p.suffix.lower() == ".contact" and p.is_file()]
    if not contact_files:
        result.messages.append("No .contact files to convert.")
        return result

    result.messages.append(f"Converting {len(contact_files)} .contact file(s)")
    all_contacts = []
    used_names: dict[str, int] = {}

    for contact_path in sorted(contact_files):
        try:
            contact = parse_contact_file(contact_path)

            if not contact.has_importable_data():
                result.skipped += 1
                result.messages.append(f"SKIP (no data): {contact_path.name}")
                continue

            all_contacts.append(contact)
            result.converted += 1

            if per_contact:
                base_name = safe_filename(contact.display_name())
                count = used_names.get(base_name, 0)
                used_names[base_name] = count + 1
                filename = f"{base_name}.vcf" if count == 0 else f"{base_name}_{count + 1}.vcf"

                out_path = dest_dir / filename
                vcard_text = contact_to_vcard(contact)
                out_path.write_text(vcard_text, encoding="utf-8")
                result.output_files.append(out_path)
                result.messages.append(f"OK: {contact_path.name} → {filename}")

        except Exception as exc:
            result.errors += 1
            result.messages.append(f"ERROR: {contact_path.name} — {exc}")

    if combined and all_contacts:
        combined_path = dest_dir / combined_filename
        combined_text = contacts_to_combined_vcard(all_contacts)
        combined_path.write_text(combined_text, encoding="utf-8")
        result.output_files.append(combined_path)
        result.messages.append(
            f"Combined: {len(all_contacts)} contact(s) → {combined_filename}"
        )

    result.messages.append(
        f"Done — converted: {result.converted}, skipped: {result.skipped}, errors: {result.errors}"
    )
    result.messages.append(f"Output folder: {dest_dir}")
    return result
